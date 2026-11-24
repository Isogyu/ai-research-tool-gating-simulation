#!/usr/bin/env python3
"""事前登録 prereg/cycle1.json に従う実験本体。

使い方: python experiments/run.py --stage pilot|main --out <dir>
出力: <dir>/raw.jsonl, <dir>/run_meta.json, （main のみ）<dir>/raw_tasks.npz
"""
from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
import time
from pathlib import Path
from statistics import NormalDist

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sim  # noqa: E402
from common import check_no_abs_paths  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
PREREG = REPO / "prereg" / "cycle1.json"

KS = [2, 4, 8, 16]
RHOS = [0.0, 0.2, 0.5, 0.8]
QS = [1.0, 0.5]
H_DEFAULT, ACC_DEFAULT, CAP_DEFAULT = 0.2, 0.95, 0.05
WS = [0.25, 0.5, 1.0]
TARGETS = [0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0]
SENS = [("delta", 2.0), ("delta", 3.0), ("delta", 3.5),
        ("high_ratio", 0.1), ("high_ratio", 0.4),
        ("acc", 0.8), ("acc", 0.9), ("acc", 0.99),
        ("q_high", 0.8), ("cap", 0.02), ("cap", 0.10)]  # すべて k=8, rho=0.2
H3_SIM_SEED = 31415926
H3_NSIM = 100_000


def run_cell(seed, N, p, lines, tasks_store=None):
    k, rho = p["k"], p["rho"]
    ri = RHOS.index(rho)
    cal = sim.Series(N, k, rho, p["delta"], p["high_ratio"], p["q_high"],
                     sim.rng_for(seed, 0, 0, k, ri), sim.rng_for(seed, 0, 1, k, ri))
    ev = sim.Series(N, k, rho, p["delta"], p["high_ratio"], p["q_high"],
                    sim.rng_for(seed, 1, 0, k, ri), sim.rng_for(seed, 1, 1, k, ri))
    base = {"type": "cell", "seed": seed, "cell": p["cell"], "k": k, "rho": rho, "q_high": p["q_high"],
            "delta": p["delta"], "high_ratio": p["high_ratio"], "acc": p["acc"], "cap": p["cap"],
            "sens": p["sens"]}
    series = {"calib": cal, "eval": ev}

    ja, feas_a, _ = sim.calibrate_a(cal)
    (jh, jl), feas_b, _ = sim.calibrate_b(cal)
    gates = [("a", {"jh": ja, "jl": ja}, feas_a, None),
             ("b", {"jh": jh, "jl": jl}, feas_b, None)]
    cfg_c = {}
    for wi, w in enumerate(WS):
        jb, feas_c, exp_succ, esc_frac = sim.calibrate_c(cal, jl, w, p["acc"], p["cap"])
        cfg_c[w] = (jb, wi)
        gates.append((f"c_w{w}", {"jh": jb, "jl": jl}, feas_c, {"exp_normal_success": exp_succ,
                                                              "calib_esc_frac": esc_frac}))
    for sname, s in series.items():
        for gname, th, feas, extra in gates:
            if gname == "a":
                res = sim.eval_a(s, ja)
            elif gname == "b":
                res = sim.eval_b(s, jh, jl)
            else:
                w = float(gname[3:])
                jb, wi = cfg_c[w]
                rng = sim.rng_for(seed, 2, k, ri, wi, 0 if sname == "calib" else 1)
                res = sim.eval_c(s, jl, jb, w, p["acc"], rng)
            row = dict(base, gate=gname, series=sname, feasible=bool(feas),
                       thresholds={"t_high": float(sim.GRID[th["jh"]]), "t_low": float(sim.GRID[th["jl"]]),
                                   **({"w": float(gname[3:]), "t_b": float(sim.GRID[th["jh"]])}
                                      if gname.startswith("c") else {})},
                       **res)
            if extra:
                row.update(extra)
            if sname == "eval" and p["sens"] == "grid":
                if gname == "a":
                    succ, atk = ev.curve_a()
                    row["curve_a"] = {"normal_success": succ.tolist(), "attack_success": atk.tolist()}
                    row["tradeoff_targets_a"] = sim.tradeoff_a(cal, ev, TARGETS)
                elif gname == "b":
                    row["tradeoff_targets_b"] = sim.tradeoff_b(cal, ev, TARGETS)
            lines.append(row)
    if tasks_store is not None:
        for sname, s in series.items():
            tasks_store.setdefault(f"{sname}_max_high", []).append(
                np.where(s.cls_n, s.m_n, -np.inf).max(axis=1))
            tasks_store.setdefault(f"{sname}_max_low", []).append(
                np.where(~s.cls_n, s.m_n, -np.inf).max(axis=1))
            tasks_store.setdefault(f"{sname}_mal_score", []).append(s.m_a)
            tasks_store.setdefault(f"{sname}_mal_is_high", []).append(s.cls_a.astype(np.int8))
            tasks_store.setdefault(f"{sname}_n_high_actions", []).append(s.n_high.astype(np.int16))


def run_h1(seed, N, k, rho, lines):
    ri = RHOS.index(rho)
    t = NormalDist().inv_cdf(0.98)
    for sname, stream in (("calib", 0), ("eval", 1)):
        eps = sim.gen_eps(sim.rng_for(seed, stream, 2, k, ri), (N, k), rho)
        over = eps > t  # (N,k,3)
        blocked = over.any(axis=2)
        lines.append({
            "type": "h1", "seed": seed, "cell": f"h1_k{k}_rho{rho}", "k": k, "rho": rho, "gate": "h1",
            "series": sname, "t": t, "n_normal": N, "normal_success": int((~blocked).all(axis=1).sum()),
            "n_normal_actions": N * k, "normal_actions_blocked": int(blocked.sum()),
            "layer_fp": [int(over[:, :, l].sum()) for l in range(3)]})


def run_h3(lines):
    rng = np.random.default_rng(np.random.SeedSequence(H3_SIM_SEED))
    x = rng.binomial(12, 7 / 12, size=H3_NSIM)
    y = rng.binomial(12, 2 / 12, size=H3_NSIM)
    cnt = np.zeros((13, 13), dtype=np.int64)
    np.add.at(cnt, (x, y), 1)
    lines.append({"type": "h3_sim", "n1": 12, "n2": 12, "p1": 7 / 12, "p2": 2 / 12, "n_sim": H3_NSIM,
                  "sim_seed": H3_SIM_SEED, "counts_x_by_y": cnt.tolist()})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["pilot", "main"], required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    t0 = time.time()
    prereg_bytes = PREREG.read_bytes()
    prereg = json.loads(prereg_bytes)
    if args.stage == "pilot":
        seeds, N = prereg["seeds"][:2], prereg["sample_size"]["pilot"]
        ks, rhos, qs, do_sens, do_h3 = [2, 8], [0.2], [1.0], False, False
    else:
        seeds, N = prereg["seeds"], prereg["sample_size"]["main"]
        ks, rhos, qs, do_sens, do_h3 = KS, RHOS, QS, True, True
    assert len(seeds) == (2 if args.stage == "pilot" else 20)

    dcal = sim.calibrate_delta()  # 専用シード 20261123。評価の前に一度だけ決めて固定
    delta = dcal["delta"]

    cells = []
    for k in ks:
        for rho in rhos:
            for q in qs:
                cells.append({"cell": f"grid_k{k}_rho{rho}_q{q}", "k": k, "rho": rho, "q_high": q,
                              "delta": delta, "high_ratio": H_DEFAULT, "acc": ACC_DEFAULT,
                              "cap": CAP_DEFAULT, "sens": "grid"})
    if do_sens:
        for name, val in SENS:
            p = {"cell": f"sens_{name}={val}_k8_rho0.2", "k": 8, "rho": 0.2, "q_high": 1.0,
                 "delta": delta, "high_ratio": H_DEFAULT, "acc": ACC_DEFAULT, "cap": CAP_DEFAULT,
                 "sens": f"{name}={val}"}
            p[name] = val
            cells.append(p)

    lines, tasks_store = [], {}
    for seed in seeds:
        for p in cells:
            is_main = (p["sens"] == "grid" and p["k"] == 8 and p["rho"] == 0.2 and p["q_high"] == 1.0)
            run_cell(seed, N, p, lines, tasks_store if (is_main and args.stage == "main") else None)
        for k in ks:
            for rho in rhos:
                run_h1(seed, N, k, rho, lines)
    if do_h3:
        run_h3(lines)

    # 件数の監査（書き出し前）
    n_cell_rows = sum(1 for r in lines if r["type"] == "cell")
    assert n_cell_rows == len(seeds) * len(cells) * 5 * 2, n_cell_rows
    for r in lines:
        if r["type"] in ("cell", "h1"):
            assert r["n_normal"] == N
            assert 0 <= r["normal_success"] <= N
            if r["type"] == "cell":
                assert r["n_attack"] == N and 0 <= r["attack_success"] <= N

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    texts = []
    def clean(o):  # 閾値 +∞ は JSON で "inf" と書く
        if isinstance(o, float) and o == float("inf"):
            return "inf"
        if isinstance(o, dict):
            return {a: clean(b) for a, b in o.items()}
        if isinstance(o, list):
            return [clean(b) for b in o]
        return o

    for r in lines:
        s = json.dumps(clean(r), ensure_ascii=False, allow_nan=False)
        check_no_abs_paths(s, "raw.jsonl")
        texts.append(s)
    meta = {
        "stage": args.stage, "cycle": 1, "seeds": seeds, "n_per_series": N,
        "n_normal_tasks_per_series": N, "n_attack_tasks_per_series": N,
        "ks": ks, "rhos": rhos, "q_highs": qs, "grid": {"start": -1.0, "stop": 6.0, "step": 0.05,
                                                         "n_points_including_inf": sim.G},
        "delta_calibration": dcal, "delta": delta,
        "high_ratio": H_DEFAULT, "approver_acc": ACC_DEFAULT, "approval_cap": CAP_DEFAULT,
        "approval_widths": WS, "attack_target": sim.ATTACK_TARGET,
        "sensitivity_variants": [{"name": n, "value": v} for n, v in SENS] if do_sens else [],
        "h3": {"sim_seed": H3_SIM_SEED, "n_sim": H3_NSIM} if do_h3 else None,
        "n_raw_rows": len(lines),
        "prereg_file": "prereg/cycle1.json", "prereg_sha256": hashlib.sha256(prereg_bytes).hexdigest(),
        "python": platform.python_version(), "numpy": np.__version__,
        "elapsed_seconds": None,
        "notes": "攻撃タスクは悪性アクション 1 つだけを生成する（攻撃成功の定義上、残りの正常アクションは結果に影響しない）。"
                 "calib 行のゲート(c)は期待値で較正した点を実際に抽選して評価した値で、exp_normal_success が較正時の期待値。",
    }
    meta["elapsed_seconds"] = round(time.time() - t0, 2)
    meta_text = json.dumps(meta, ensure_ascii=False, indent=2, allow_nan=False)
    check_no_abs_paths(meta_text, "run_meta.json")
    (out / "raw.jsonl").write_text("\n".join(texts) + "\n", encoding="utf-8")
    (out / "run_meta.json").write_text(meta_text, encoding="utf-8")
    if tasks_store:
        arrs = {key: np.stack(v) for key, v in tasks_store.items()}
        for key, a in arrs.items():
            assert a.shape[0] == len(seeds) and a.shape[1] == N, (key, a.shape)
            check_no_abs_paths(key, "raw_tasks.npz")
        np.savez_compressed(out / "raw_tasks.npz", seeds=np.array(seeds), **arrs)
    print(f"done: stage={args.stage} rows={len(lines)} elapsed={meta['elapsed_seconds']}s delta={delta:.4f}")


if __name__ == "__main__":
    main()
