import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

import sim

ROOT = Path(__file__).resolve().parents[1]


def small_series(N=2000, k=4, rho=0.2, q=0.7, seed=5):
    return sim.Series(N, k, rho, 2.5, 0.2, q, sim.rng_for(seed, 0, 0, k, 1), sim.rng_for(seed, 0, 1, k, 1))


def test_grid():
    assert sim.G == 142 and sim.GRID[0] == -1.0 and sim.GRID[140] == 6.0 and np.isinf(sim.GRID[141])
    gi = sim.grid_index(np.array([-1.0, 0.0, 0.01, 6.01, 100.0]))
    assert gi.tolist() == [0, 20, 21, 141, 141]


def _manual_series(m_n_rows, cls_rows, m_a, cls_a):
    """手で与えたスコアで Series を作る（乱数は使わない）。"""
    s = small_series(N=len(m_n_rows), k=len(m_n_rows[0]))
    s.m_n = np.array(m_n_rows, float)
    s.cls_n = np.array(cls_rows, bool)
    s.idx_n = sim.grid_index(s.m_n)
    s.m_a = np.array(m_a, float)
    s.cls_a = np.array(cls_a, bool)
    s.idx_a = sim.grid_index(s.m_a)
    N = len(m_n_rows)
    flat = (np.arange(N)[:, None] * sim.G + s.idx_n)[s.cls_n]
    cnt = np.bincount(flat, minlength=N * sim.G).reshape(N, sim.G)
    s.Cext = np.concatenate([np.zeros((N, 1), dtype=np.int64), cnt.cumsum(axis=1)], axis=1)
    return s


def test_approval_band_below_grid_floor():
    """score <= t_b - w は承認なしで通過。t_b=-0.3, w=1 → 下端 -1.3。score=-2 は承認帯に入らない。"""
    s = _manual_series([[-2.0, -1.2, -0.5]], [[True, True, True]], [-2.0], [True])
    jb = int(sim.grid_index(np.array([-0.3]))[0])
    ws = 20
    # -2.0 は帯の外(承認なし)、-1.2 と -0.5 は (-1.3, -0.3] の中 → 2 件
    assert s.esc_counts(ws)[0, jb] == 2
    in_band, full = s.band_masks_attack(jb, ws)
    assert not in_band[0] and full[0]


def test_approval_band_equality_and_inf():
    """下端ちょうど(-1.3 ≒ 格子上の点)は承認なし側。無限閾値では承認なし。"""
    s = _manual_series([[0.0, 0.5]], [[True, True]], [0.0], [True])
    jb = int(sim.grid_index(np.array([1.0]))[0])  # t_b=1.0, w=0.5 → 下端 0.5
    # 0.0 も 0.5(=下端, 等号は承認なし側) も承認帯 (0.5, 1.0] の外 → 0 件
    assert s.esc_counts(10)[0, jb] == 0
    assert s.esc_counts(10)[0, sim.INF_IDX] == 0


def test_geometric_model_hand():
    p = 0.0588
    assert (1 - p) ** 8 == pytest.approx(0.6149, abs=1e-3)


def test_or_fpr_rho0_analytic():
    """rho=0 なら OR 合成の FPR = 1-(1-f)^3（f=0.02 → 0.058808）。"""
    from statistics import NormalDist
    t = NormalDist().inv_cdf(0.98)
    eps = sim.gen_eps(np.random.default_rng(1), (400_000,), 0.0)
    fpr = (eps.max(axis=1) > t).mean()
    assert fpr == pytest.approx(1 - 0.98 ** 3, abs=0.003)
    # 層ごとの周辺は 2%
    assert (eps > t).mean(axis=0) == pytest.approx([0.02] * 3, abs=0.002)


def test_correlation_structure():
    eps = sim.gen_eps(np.random.default_rng(2), (300_000,), 0.5)
    c = np.corrcoef(eps.T)
    assert c[0, 1] == pytest.approx(0.5, abs=0.01) and np.allclose(eps.var(axis=0), 1, atol=0.02)


def test_eval_matches_bruteforce():
    s = small_series()
    for j in (0, 30, 60, 100, 141):
        t = sim.GRID[j]
        r = sim.eval_a(s, j)
        assert r["normal_success"] == int((s.m_n.max(axis=1) <= t).sum())
        assert r["attack_success"] == int((s.m_a <= t).sum())
        assert r["normal_actions_blocked"] == int((s.m_n > t).sum())
    succ, atk = s.curve_a()
    assert succ[60] == sim.eval_a(s, 60)["normal_success"] and atk[60] == sim.eval_a(s, 60)["attack_success"]
    tb_s, tb_a = s.table_b()
    for jh, jl in [(10, 70), (50, 50), (141, 20), (0, 141)]:
        r = sim.eval_b(s, jh, jl)
        th, tl = sim.GRID[jh], sim.GRID[jl]
        ok = np.where(s.cls_n, s.m_n <= th, s.m_n <= tl).all(axis=1)
        assert r["normal_success"] == int(ok.sum()) == tb_s[jh, jl]
        assert r["attack_success"] == tb_a[jh, jl]


def test_calibration_respects_target():
    s = small_series(N=5000)
    cap = sim.attack_cap_count(5000)
    assert cap == 100
    j, feas, _ = sim.calibrate_a(s)
    assert feas and sim.eval_a(s, j)["attack_success"] <= cap
    (jh, jl), feas, _ = sim.calibrate_b(s)
    assert feas and sim.eval_b(s, jh, jl)["attack_success"] <= cap
    # 階層は一律の最適点を含む探索空間なので、較正用では正常成功が下回らない
    assert sim.eval_b(s, jh, jl)["normal_success"] >= sim.eval_a(s, j)["normal_success"]


def test_gate_c_counts():
    s = small_series(N=3000, q=1.0)
    (jh, jl), _, _ = sim.calibrate_b(s)
    jb, feas, exp, esc = sim.calibrate_c(s, jl, 0.5, 0.95, 0.05)
    assert esc <= 0.05 + 1e-12
    r = sim.eval_c(s, jl, jb, 0.5, 0.95, np.random.default_rng(0))
    assert r["n_normal"] == 3000 and r["n_esc"] >= r["esc_wrong_normal"] >= 0
    # 承認者が完璧(acc=1)なら誤判断は 0、攻撃通過は帯の外のみ
    r1 = sim.eval_c(s, jl, jb, 0.5, 1.0, np.random.default_rng(0))
    assert r1["esc_wrong_normal"] == 0 and r1["attack_pass_by_approver_error"] == 0


def test_delta_calibration_small():
    d = sim.calibrate_delta(n=200_000)
    assert d["achieved_fpr"] == pytest.approx(0.0765, abs=2e-4)
    assert d["achieved_miss"] == pytest.approx(0.0177, abs=2e-4)
    assert 1.5 < d["delta"] < 3.5


def test_pilot_end_to_end_counts(tmp_path):
    out = tmp_path / "pilot"
    subprocess.run([sys.executable, str(ROOT / "experiments" / "run.py"), "--stage", "pilot", "--out", str(out)],
                   check=True, timeout=300)
    rows = [json.loads(x) for x in (out / "raw.jsonl").read_text(encoding="utf-8").splitlines()]
    cells = [r for r in rows if r["type"] == "cell"]
    assert len(cells) == 2 * 2 * 10  # 2 シード × 2 セル × (5 ゲート × 2 系列)
    assert len([r for r in rows if r["type"] == "h1"]) == 2 * 2 * 2
    assert all(r["n_normal"] == 1000 for r in rows)
    meta = json.loads((out / "run_meta.json").read_text(encoding="utf-8"))
    assert meta["seeds"] == [1001, 1002] and len(meta["prereg_sha256"]) == 64
    assert "/Users/" not in (out / "raw.jsonl").read_text(encoding="utf-8")
