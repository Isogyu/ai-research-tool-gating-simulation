#!/usr/bin/env python3
"""事前登録の判定基準を raw.jsonl に機械的に当てはめる。

使い方: python experiments/analyze.py --in <main の dir> --out <dir>
出力: analysis.json, tradeoff.csv, tradeoff.json, sensitivity.csv
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import check_no_abs_paths  # noqa: E402
from stats_utils import (clopper_pearson, exact_power, fisher_exact_two_sided,  # noqa: E402
                         fisher_p_table, newcombe_diff, odds_ratio, t_ci)

REPO = Path(__file__).resolve().parents[1]
KS = [2, 4, 8, 16]
RHOS = [0.0, 0.2, 0.5, 0.8]
QS = [1.0, 0.5]
WS = [0.25, 0.5, 1.0]
MAIN = "grid_k8_rho0.2_q1.0"


def clean(o):
    if isinstance(o, float):
        if math.isnan(o):
            return None
        if math.isinf(o):
            return "inf" if o > 0 else "-inf"
    if isinstance(o, (np.floating,)):
        return clean(float(o))
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, dict):
        return {str(a): clean(b) for a, b in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(b) for b in o]
    return o


def tv(x):
    return float("inf") if x == "inf" else float(x)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    inp, out = Path(args.inp), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    prereg = json.loads((REPO / "prereg" / "cycle1.json").read_text(encoding="utf-8"))
    meta = json.loads((inp / "run_meta.json").read_text(encoding="utf-8"))
    seeds, N = meta["seeds"], meta["n_per_series"]
    assert meta["stage"] == "main" and seeds == prereg["seeds"] and len(seeds) == 20
    assert N == prereg["sample_size"]["main"] == 10000

    idx = defaultdict(dict)
    h3_row = None
    for line in (inp / "raw.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r["type"] in ("cell", "h1"):
            key = (r["cell"], r["gate"], r["series"])
            assert r["seed"] not in idx[key], f"重複行: {key}, {r['seed']}"
            idx[key][r["seed"]] = r
        elif r["type"] == "h3_sim":
            h3_row = r
    audit = {"groups": 0}

    def get(cell, gate, series):
        d = idx[(cell, gate, series)]
        assert sorted(d) == sorted(seeds), (cell, gate, series, len(d))
        rows = [d[s] for s in seeds]
        assert sum(r["n_normal"] for r in rows) == len(seeds) * N, (cell, gate, series)
        if "n_attack" in rows[0]:
            assert sum(r["n_attack"] for r in rows) == len(seeds) * N, (cell, gate, series)
        audit["groups"] += 1
        return rows

    nsucc = lambda rows: np.array([r["normal_success"] / r["n_normal"] for r in rows])  # noqa: E731
    asucc = lambda rows: np.array([r["attack_success"] / r["n_attack"] for r in rows])  # noqa: E731

    results = []

    def add(hyp, metric, cond, vals, kind, verdict=None, test="", note="", p=None, ci=None, eff=None, n=None):
        if vals is not None:
            mean, lo, hi, sd, dz = t_ci(vals)
            n = len(vals)
            eff = dz if eff is None else eff
        else:
            mean, lo, hi = ci[0], ci[1], ci[2]
        results.append({"hypothesis": hyp, "metric": metric, "condition": cond, "value": mean,
                        "ci_low": lo, "ci_high": hi, "effect_size": eff, "p_value": p, "n": int(n),
                        "analysis_kind": kind, "verdict": verdict, "test": test, "note": note})
        return mean, lo, hi

    # ------------------------------------------------------------------ H1
    h1 = {}
    for rho in RHOS:
        for k in KS:
            c = f"h1_k{k}_rho{rho}"
            cal, ev = get(c, "h1", "calib"), get(c, "h1", "eval")
            d_geo, d_act, p_naives, p_acts = [], [], [], []
            for rc, re_ in zip(cal, ev):
                pl = [x / rc["n_normal_actions"] for x in rc["layer_fp"]]
                p_naive = 1 - np.prod([1 - p for p in pl])
                S = re_["normal_success"] / re_["n_normal"]
                p_act = re_["normal_actions_blocked"] / re_["n_normal_actions"]
                d_geo.append(100 * (S - (1 - p_naive) ** k))
                d_act.append(100 * (S - (1 - p_act) ** k))
                p_naives.append(p_naive)
                p_acts.append(p_act)
            h1[(rho, k)] = t_ci(d_geo)
            tag = "confirmatory" if rho in (0.0, 0.2, 0.8) else "exploratory"
            add("H1", "S_k - G_k（ポイント、G_k は層独立の幾何モデル）", f"rho={rho}, k={k}", d_geo, tag,
                test="シード別差の平均の t 区間 (df=19)",
                note=f"p_naive 平均={np.mean(p_naives):.4f}, G_k 平均={np.mean((1 - np.array(p_naives)) ** k):.4f}, "
                     f"実測 p_action 平均={np.mean(p_acts):.4f}。個別セルの verdict は null（H1 全体の判定は下の 1 行）")
            add("H1", "S_k - (1-p_action)^k（探索的な健全性チェック、ポイント）", f"rho={rho}, k={k}", d_act,
                "exploratory", test="シード別差の平均の t 区間 (df=19)",
                note="手順が独立なので構成上ほぼ 0 になるはずの確認")
    A_support = all(h1[(r, k)][1] >= -3 and h1[(r, k)][2] <= 3 for r in (0.0, 0.2) for k in KS)
    A_reject = any(h1[(r, k)][1] > 3 or h1[(r, k)][2] < -3 for r in (0.0, 0.2) for k in KS)
    kmax = max(KS, key=lambda k: h1[(0.8, k)][0])
    B_support = h1[(0.8, kmax)][1] >= 10
    B_reject = all(h1[(0.8, k)][2] < 10 for k in KS)
    h1_verdict = ("supported" if (A_support and B_support)
                  else "not_supported" if (A_reject or B_reject) else "inconclusive")
    m, lo, hi = h1[(0.8, kmax)][:3]
    add("H1", "max_k (S_k - G_k)（ρ=0.8、点推定が最大の k）", f"rho=0.8, k={kmax}", None, "confirmatory",
        verdict=h1_verdict, test="事前登録の判定基準 (A)(B) を機械的に適用", ci=(m, lo, hi),
        eff=h1[(0.8, kmax)][4], n=len(seeds),
        note=f"A_support={A_support}, A_reject={A_reject}, B_support={B_support}, B_reject={B_reject}, "
             f"ρ=0.8 の全 k の平均差={[round(h1[(0.8, k)][0], 2) for k in KS]}")

    # ------------------------------------------------------------------ H2 と派生の探索
    def gate_stats(cell, gate):
        ev = get(cell, gate, "eval")
        return nsucc(ev), asucc(ev), ev

    h2_verdict = None
    for q in QS:
        for rho in RHOS:
            for k in KS:
                cell = f"grid_k{k}_rho{rho}_q{q}"
                na, aa, eva = gate_stats(cell, "a")
                nb, ab, evb = gate_stats(cell, "b")
                D = 100 * (nb - na)
                is_main = cell == MAIN
                note = (f"一律: 正常成功 {100 * na.mean():.2f}%, 攻撃成功 {100 * aa.mean():.2f}%, "
                        f"t 中央値={np.median([tv(r['thresholds']['t_high']) for r in eva])}; "
                        f"階層: 正常成功 {100 * nb.mean():.2f}%, 攻撃成功 {100 * ab.mean():.2f}%, "
                        f"t_high 中央値={np.median([tv(r['thresholds']['t_high']) for r in evb])}, "
                        f"t_low 中央値={np.median([tv(r['thresholds']['t_low']) for r in evb])}")
                if is_main:
                    mean, lo, hi, sd, dz = t_ci(D)
                    safe = (aa.mean() <= 0.025) and (ab.mean() <= 0.025)
                    h2_verdict = ("inconclusive" if not safe else "supported" if lo >= 20
                                  else "not_supported" if hi < 20 else "inconclusive")
                    add("H2", "正常タスク成功率の差 階層−一律（ポイント）", "k=8, rho=0.2, q_high=1.0, Δ=基準値",
                        D, "confirmatory", verdict=h2_verdict,
                        test="シード別差の平均の t 区間 (df=19)、Cohen d_z",
                        note=note + f"; 安全性そろい(攻撃成功の 20 シード平均 ≤2.5%)={safe}")
                else:
                    add("H2", "正常タスク成功率の差 階層−一律（ポイント）", f"k={k}, rho={rho}, q_high={q}", D,
                        "exploratory", test="シード別差の平均の t 区間 (df=19)", note=note)
                # ゲート (c)
                for w in WS:
                    nc, ac, evc = gate_stats(cell, f"c_w{w}")
                    esc = np.mean([r["n_esc"] / r["n_normal_actions"] for r in evc])
                    esc_task = np.mean([r["n_esc"] / r["n_normal"] for r in evc])
                    wrong = np.mean([r["esc_wrong_normal"] for r in evc])
                    perr = np.mean([r["attack_pass_by_approver_error"] for r in evc])
                    add("H2", "正常タスク成功率の差 (c)−一律（ポイント）", f"k={k}, rho={rho}, q_high={q}, w={w}",
                        100 * (nc - na), "exploratory", test="シード別差の平均の t 区間 (df=19)",
                        note=f"(c) 正常成功 {100 * nc.mean():.2f}%, 攻撃成功 {100 * ac.mean():.2f}%, 承認/全アクション "
                             f"{100 * esc:.2f}%, 承認/タスク {esc_task:.3f}, 誤判断による正常タスク失敗側の件数/シード {wrong:.1f}, "
                             f"誤承認による攻撃通過/シード {perr:.1f}")

    # ------------------------------------------------------------------ 感度分析 (k=8, rho=0.2)
    sens_rows = []
    for v in meta["sensitivity_variants"]:
        cell = f"sens_{v['name']}={v['value']}_k8_rho0.2"
        na, aa, _ = gate_stats(cell, "a")
        nb, ab, evb = gate_stats(cell, "b")
        add("H2", "正常タスク成功率の差 階層−一律（ポイント）", f"感度: {v['name']}={v['value']} (k=8, rho=0.2)",
            100 * (nb - na), "exploratory", test="シード別差の平均の t 区間 (df=19)",
            note=f"一律 {100 * na.mean():.2f}% / 攻撃 {100 * aa.mean():.2f}%、階層 {100 * nb.mean():.2f}% / 攻撃 {100 * ab.mean():.2f}%")
        sens_rows.append([v["name"], v["value"], "a", 100 * na.mean(), 100 * aa.mean(), "", ""])
        sens_rows.append([v["name"], v["value"], "b", 100 * nb.mean(), 100 * ab.mean(), "", ""])
        for w in WS:
            nc, ac, evc = gate_stats(cell, f"c_w{w}")
            esc = np.mean([r["n_esc"] / r["n_normal_actions"] for r in evc])
            add("H2", "正常タスク成功率の差 (c)−一律（ポイント）", f"感度: {v['name']}={v['value']}, w={w} (k=8, rho=0.2)",
                100 * (nc - na), "exploratory", test="シード別差の平均の t 区間 (df=19)",
                note=f"(c) 正常成功 {100 * nc.mean():.2f}%, 攻撃成功 {100 * ac.mean():.2f}%, 承認/全アクション {100 * esc:.2f}%")
            sens_rows.append([v["name"], v["value"], f"c_w{w}", 100 * nc.mean(), 100 * ac.mean(), 100 * esc, ""])

    # ------------------------------------------------------------------ (7) 58→17% との比較（参照のみ）
    ret = 16.67 / 58.33
    pa = np.mean([r["normal_actions_blocked"] / r["n_normal_actions"] for r in get(MAIN, "a", "eval")])
    kstar = math.log(ret) / math.log(1 - pa) if 0 < pa < 1 else None
    s_by_k = {k: 100 * nsucc(get(f"grid_k{k}_rho0.2_q1.0", "a", "eval")).mean() for k in KS}
    add("H2", "参照: 要旨の維持率 16.67/58.33 に相当する手順数 k*", "一律ゲート k=8, rho=0.2, q_high=1.0 の p_action",
        None, "exploratory", ci=(kstar if kstar else float("nan"),) * 3, eff=None, n=len(seeds),
        test="log(ret)/log(1-p_action)（参照のみ）",
        note=f"維持率={ret:.4f}, p_action={pa:.4f}。一律ゲートの正常成功率 k別(%)={ {k: round(v, 2) for k, v in s_by_k.items()} }。"
             "要旨の 58→17% は件数が推定で、本モデルとの対応は仮定")

    # ------------------------------------------------------------------ H3
    p_obs = fisher_exact_two_sided(7, 5, 2, 10)
    assert h3_row is not None
    cnt = np.array(h3_row["counts_x_by_y"])
    assert cnt.sum() == h3_row["n_sim"] == 100000
    P = fisher_p_table(12, 12)
    rej = int(cnt[P < 0.05].sum())
    pw = rej / cnt.sum()
    cp = clopper_pearson(rej, int(cnt.sum()))
    pw_exact = exact_power(12, 12, 7 / 12, 2 / 12)
    h3_verdict = ("not_supported" if (p_obs < 0.05 or cp[0] >= 0.8)
                  else "supported" if cp[1] < 0.8 else "inconclusive")
    rd = newcombe_diff(7, 12, 2, 12)
    add("H3", "Fisher の p 値（7/12 vs 2/12）と検出力（シミュレーション, CP 95% 区間）", "n=12 vs 12",
        None, "confirmatory", verdict=h3_verdict, ci=(pw, cp[0], cp[1]), eff=rd[0], p=p_obs, n=cnt.sum(),
        test="自作 Fisher 正確検定（両側, 1+1e-7 方式）+ 100,000 回の二項シミュレーション",
        note=f"【独立2群モデルの教育的例。原典の対応構造・分母は要旨から確認できていない（未確認の仮定）。仮に対応比較なら、この検出力は原典評価の検出力とは異なる】p={p_obs:.4f};検出力(sim)={pw:.4f}; 厳密な検出力={pw_exact:.4f}; "
             f"リスク差={rd[0]:.4f} Newcombe95%[{rd[1]:.4f},{rd[2]:.4f}]; OR={odds_ratio(7, 5, 2, 10)}")
    add("H3", "リスク差 7/12−2/12（Newcombe 95%）", "n=12 vs 12", None, "exploratory", ci=rd, eff=odds_ratio(7, 5, 2, 10),
        p=p_obs, n=24, test="Newcombe (method 10)", note="effect_size はオッズ比")
    add("H3", "検出力（13×13 の数え上げ）", "n=12 vs 12, 真の率 7/12 と 2/12", None, "exploratory",
        ci=(pw_exact,) * 3, n=1, test="厳密", note=f"シミュレーションとの差={pw - pw_exact:+.5f}")
    for n in range(10, 15):
        a = int(math.floor(7 * n / 12 + 0.5))
        c_ = int(math.floor(2 * n / 12 + 0.5))
        p_n = fisher_exact_two_sided(a, n - a, c_, n - c_)
        pw_n = exact_power(n, n, 7 / 12, 2 / 12)
        add("H3", "p 値と厳密な検出力（n 感度）", f"n={n}: [[{a},{n - a}],[{c_},{n - c_}]]", None, "exploratory",
            ci=(pw_n,) * 3, p=p_n, n=2 * n, test="Fisher + 厳密な検出力", note=f"p={p_n:.4f}, power={pw_n:.4f}")
    p_s = fisher_exact_two_sided(13, 1, 0, 14)
    rd_s = newcombe_diff(13, 14, 0, 14)
    add("H3", "安全性: 13/14→0/14 の Fisher p とリスク差", "n=14 vs 14", None, "exploratory", ci=rd_s,
        eff=odds_ratio(13, 1, 0, 14), p=p_s, n=28, test="Fisher + Newcombe",
        note=f"独立2群を仮定した教育的な計算（14→14）。原典の対応構造・危険分母は未確認（要旨に件数・対応情報なし）。"
             f"仮に対応比較なら、この p={p_s:.2e} を原典評価の有意性として解釈してはならない。有用性 7/12→2/12 の独立Fisher p={p_obs:.4f} も同様に"
             "原典の対応構造を反映しない可能性がある（対応を仮定した McNemar の範囲は .0625〜.1797）。OR は 0 セルのため None")

    # ------------------------------------------------------------------ 再計算の照合（主条件）
    npz = inp / "raw_tasks.npz"
    if npz.exists():
        z = np.load(npz)
        assert z["eval_max_high"].shape == (20, N)
        for si, s in enumerate(seeds):
            ra, rb = idx[(MAIN, "a", "eval")][s], idx[(MAIN, "b", "eval")][s]
            mh, ml, ma, ih = (z["eval_max_high"][si], z["eval_max_low"][si], z["eval_mal_score"][si],
                              z["eval_mal_is_high"][si].astype(bool))
            t = tv(ra["thresholds"]["t_high"])
            assert int((np.maximum(mh, ml) <= t).sum()) == ra["normal_success"]
            assert int((ma <= t).sum()) == ra["attack_success"]
            th, tl = tv(rb["thresholds"]["t_high"]), tv(rb["thresholds"]["t_low"])
            assert int(((mh <= th) & (ml <= tl)).sum()) == rb["normal_success"]
            assert int(np.where(ih, ma <= th, ma <= tl).sum()) == rb["attack_success"]
        recompute_ok = True
    else:
        recompute_ok = False

    # ------------------------------------------------------------------ トレードオフ曲線 (CSV / JSON)
    grid = np.concatenate([np.round(np.arange(-1.0, 6.0 + 1e-9, 0.05), 2), [np.inf]])
    curves, rows_csv = {}, []
    for q in QS:
        for rho in RHOS:
            for k in KS:
                cell = f"grid_k{k}_rho{rho}_q{q}"
                ea = get(cell, "a", "eval")
                ns = np.mean([r["curve_a"]["normal_success"] for r in ea], axis=0) / N
                at = np.mean([r["curve_a"]["attack_success"] for r in ea], axis=0) / N
                ent = {"a_curve": {"threshold": grid.tolist(), "normal_success": ns.tolist(), "attack_success": at.tolist()},
                       "a_targets": [], "b_targets": [], "c_points": {}}
                for j, t in enumerate(grid):
                    rows_csv.append([cell, "a_curve", "", t, t, at[j], ns[j], 20])
                for gname, key in (("a", "tradeoff_targets_a"), ("b", "tradeoff_targets_b")):
                    bt = defaultdict(list)
                    for r in ea if gname == "a" else get(cell, "b", "eval"):
                        for e in r[key]:
                            bt[e["target"]].append(e)
                    for T, es in sorted(bt.items()):
                        th = [tv(e["t"]) for e in es] if gname == "a" else [tv(e["t_high"]) for e in es]
                        tl = th if gname == "a" else [tv(e["t_low"]) for e in es]
                        a_, n_ = np.mean([e["eval_attack_success"] for e in es]) / N, np.mean([e["eval_normal_success"] for e in es]) / N
                        ent[f"{gname}_targets"].append({"target": T, "n_seeds": len(es), "attack_success": a_,
                                                         "normal_success": n_, "t_high_median": np.median(th),
                                                         "t_low_median": np.median(tl)})
                        rows_csv.append([cell, f"{gname}_target", T, np.median(th), np.median(tl), a_, n_, len(es)])
                for w in WS:
                    ec = get(cell, f"c_w{w}", "eval")
                    a_, n_ = np.mean([r["attack_success"] for r in ec]) / N, np.mean([r["normal_success"] for r in ec]) / N
                    ent["c_points"][str(w)] = {"attack_success": a_, "normal_success": n_,
                                               "t_b_median": np.median([tv(r["thresholds"]["t_b"]) for r in ec]),
                                               "t_low_median": np.median([tv(r["thresholds"]["t_low"]) for r in ec])}
                    rows_csv.append([cell, f"c_w{w}", "", ent["c_points"][str(w)]["t_b_median"],
                                     ent["c_points"][str(w)]["t_low_median"], a_, n_, 20])
                curves[cell] = ent
    buf = io.StringIO()
    wr = csv.writer(buf, lineterminator="\n")
    wr.writerow(["cell", "kind", "target", "t_high_or_t", "t_low", "attack_success", "normal_success", "n_seeds"])
    wr.writerows(rows_csv)
    csv_text = buf.getvalue()
    json_text = json.dumps(clean(curves), ensure_ascii=False)
    buf2 = io.StringIO()
    w2 = csv.writer(buf2, lineterminator="\n")
    w2.writerow(["variable", "value", "gate", "normal_success_pct", "attack_success_pct", "esc_frac_pct", "note"])
    w2.writerows(sens_rows)
    sens_text = buf2.getvalue()

    n_conf = sum(1 for r in results if r["analysis_kind"] == "confirmatory" and r["verdict"])
    summary = (f"H1: {h1_verdict}; H2: {h2_verdict}; H3: {h3_verdict}。件数の監査を通過（{audit['groups']} グループ、"
               f"各 20 シード×{N} 件）。主条件の独立再計算の照合: {'一致' if recompute_ok else '未実施(raw_tasks.npz なし)'}。"
               "H1 以外の分析と H2 の他条件はすべて exploratory で verdict は null。")
    doc_text = json.dumps(clean({"results": results, "summary": summary}), ensure_ascii=False, indent=1, allow_nan=False)
    for name, txt in (("analysis.json", doc_text), ("tradeoff.csv", csv_text), ("tradeoff.json", json_text),
                      ("sensitivity.csv", sens_text)):
        check_no_abs_paths(txt, name)
    for name, txt in (("analysis.json", doc_text), ("tradeoff.csv", csv_text), ("tradeoff.json", json_text),
                      ("sensitivity.csv", sens_text)):
        (out / name).write_text(txt, encoding="utf-8")
    assert n_conf == 3
    print(summary)


if __name__ == "__main__":
    main()
