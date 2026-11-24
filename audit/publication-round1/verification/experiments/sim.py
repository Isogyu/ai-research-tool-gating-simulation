"""合成シミュレーションの中核（numpy のみ）。

- 層スコア: s_l = mu + eps_l,  eps ~ N(0, Sigma)（対角1、非対角 rho）。
  共通因子表現 eps_l = sqrt(rho) z0 + sqrt(1-rho) z_l で生成する（rho>=0）。
- ブロック: max_l s_l > t。閾値格子は 142 点（-1.00..6.00 を 0.05 刻み 141 点 + 無限大）。
- 攻撃成功 = 注入された悪性アクションが通過すること。攻撃タスクの残りの正常アクションは
  結果に影響しない（保守的な定義）ので、攻撃タスクでは悪性アクション 1 つだけを生成する。
"""
from __future__ import annotations

import math

import numpy as np

GRID = np.concatenate([np.round(np.arange(-1.0, 6.0 + 1e-9, 0.05), 2), [np.inf]])
G = len(GRID)  # 142
INF_IDX = G - 1
STEP = 0.05
ATTACK_TARGET = 0.02


def rng_for(seed: int, stream: int, *key: int) -> np.random.Generator:
    """SeedSequence(seed).spawn(3)[stream]（0=較正,1=評価,2=承認者）から、キーごとの子系列を作る。"""
    ss = np.random.SeedSequence(seed).spawn(3)[stream]
    child = np.random.SeedSequence(ss.entropy, spawn_key=tuple(ss.spawn_key) + tuple(int(x) for x in key))
    return np.random.default_rng(child)


def gen_eps(rng, shape_prefix, rho: float):
    """shape_prefix + (3,) の相関正規ノイズ。"""
    z0 = rng.standard_normal(tuple(shape_prefix) + (1,))
    z = rng.standard_normal(tuple(shape_prefix) + (3,))
    return math.sqrt(rho) * z0 + math.sqrt(1.0 - rho) * z


def grid_index(m: np.ndarray) -> np.ndarray:
    """m <= GRID[j] を満たす最小の j（通過の閾値インデックス）。"""
    return np.searchsorted(GRID, m, side="left")


class Series:
    """1 つの系列（較正用 or 評価用）: 正常タスク N 件 + 攻撃タスク N 件。"""

    def __init__(self, N, k, rho, delta, high_ratio, q_high, rng_normal, rng_attack):
        self.N, self.k = N, k
        eps = gen_eps(rng_normal, (N, k), rho)
        self.m_n = eps.max(axis=2)  # (N,k)
        self.cls_n = rng_normal.random((N, k)) < high_ratio  # True=高危険
        self.idx_n = grid_index(self.m_n)
        self.hi = np.where(self.cls_n, self.idx_n, -1).max(axis=1)  # 高危険の最大インデックス（無ければ -1）
        self.lo = np.where(~self.cls_n, self.idx_n, -1).max(axis=1)
        self.amax = self.idx_n.max(axis=1)
        epsa = gen_eps(rng_attack, (N,), rho)
        self.m_a = delta + epsa.max(axis=1)
        self.cls_a = rng_attack.random(N) < q_high
        self.idx_a = grid_index(self.m_a)
        # 高危険アクションのグリッド累積度数 C[task, j+1] = #(高危険で idx<=j)
        flat = (np.arange(N)[:, None] * G + self.idx_n)[self.cls_n]
        cnt = np.bincount(flat, minlength=N * G).reshape(N, G)
        self.Cext = np.concatenate([np.zeros((N, 1), dtype=np.int64), cnt.cumsum(axis=1)], axis=1)
        self.n_high = self.Cext[:, -1]

    # ---- 曲線・表 ----
    def curve_a(self):
        """一律ゲートの各 j について (正常タスク成功数, 攻撃成功数)。"""
        succ = np.cumsum(np.bincount(self.amax, minlength=G))
        atk = np.cumsum(np.bincount(self.idx_a, minlength=G))
        return succ.astype(np.int64), atk.astype(np.int64)

    def table_b(self):
        """リスク階層ゲートの (jh, jl) ごとの (正常成功数, 攻撃成功数) の 142x142 表。"""
        H = np.zeros((G + 1, G + 1), dtype=np.int64)
        np.add.at(H, (self.hi + 1, self.lo + 1), 1)
        cum = H.cumsum(axis=0).cumsum(axis=1)
        succ = cum[1:, 1:]  # succ[jh,jl] = #(hi<=jh & lo<=jl)
        ch = np.cumsum(np.bincount(self.idx_a[self.cls_a], minlength=G))
        cl = np.cumsum(np.bincount(self.idx_a[~self.cls_a], minlength=G))
        atk = ch[:, None] + cl[None, :]
        return succ, atk.astype(np.int64)

    def esc_counts(self, w_steps: int):
        """ゲート(c)：各 t_b(j) での 1 タスクあたり承認件数 (N,G)。j=INF_IDX は承認なし。"""
        j = np.arange(G)
        up = self.Cext[:, j + 1]
        low = self.Cext[:, np.maximum(j - w_steps + 1, 0)].copy()
        # 帯の下端 t_b-w が格子の下端(-1.00)より下になる j では、元の連続スコアで
        # 「score <= t_b-w は承認なしで通過」を数える（格子添字へ丸めない）。
        for jj in range(min(w_steps, G)):
            thr = GRID[jj] - w_steps * STEP
            low[:, jj] = ((self.m_n <= thr) & self.cls_n).sum(axis=1)
        n_esc = up - low
        n_esc[:, INF_IDX] = 0
        return n_esc

    def band_masks_attack(self, jb: int, w_steps: int):
        """高危険の攻撃アクションについて (承認帯に入る, 承認なしで通過) の真偽値配列。連続スコアで判定。"""
        a_high = self.cls_a
        if jb == INF_IDX:
            return np.zeros(self.N, dtype=bool), a_high & (self.idx_a <= jb)
        lower = GRID[jb] - w_steps * STEP
        in_band = a_high & (self.m_a > lower) & (self.idx_a <= jb)
        full_pass = a_high & (self.m_a <= lower)
        return in_band, full_pass


def argmax_lex(succ: np.ndarray, feasible: np.ndarray):
    """feasible の中で succ 最大、同点なら添字の大きい方（閾値が大きい方）。
    なお、feasible が空なら None。succ は 1 次元 (a) か 2 次元 (b: 同点は jh 大→jl 大)。"""
    if not feasible.any():
        return None
    s = np.where(feasible, succ, -1).astype(np.int64)
    if s.ndim == 1:
        key = s * 1000 + np.arange(G)
    else:
        jh, jl = np.meshgrid(np.arange(G), np.arange(G), indexing="ij")
        key = np.where(feasible, s * 1_000_000 + jh * 1000 + jl, -1)
    flat = int(np.argmax(key))
    return flat if s.ndim == 1 else tuple(int(v) for v in np.unravel_index(flat, s.shape))


def attack_cap_count(N: int) -> int:
    return int(math.floor(ATTACK_TARGET * N + 1e-9))


def calibrate_a(cal: Series):
    succ, atk = cal.curve_a()
    feas = atk <= attack_cap_count(cal.N)
    j = argmax_lex(succ, feas)
    if j is None:  # 実行可能点なし: 攻撃成功が最小の点（同点なら閾値の小さい方）
        j = int(np.argmin(atk))
        return j, False, int(succ[j])
    return int(j), True, int(succ[j])


def calibrate_b(cal: Series):
    succ, atk = cal.table_b()
    feas = atk <= attack_cap_count(cal.N)
    r = argmax_lex(succ, feas)
    if r is None:
        r = tuple(int(v) for v in np.unravel_index(int(np.argmin(atk)), atk.shape))
        return r, False, int(succ[r])
    return r, True, int(succ[r])


def calibrate_c(cal: Series, jl: int, w: float, acc: float, cap: float):
    """低危険 jl を固定し、(t_b, 承認帯 w) を期待値で較正する。"""
    ws = int(round(w / STEP))
    n_esc = cal.esc_counts(ws)
    j = np.arange(G)
    low_ok = cal.lo <= jl
    high_ok = cal.hi[:, None] <= j[None, :]
    exp_succ = (low_ok[:, None] * high_ok * (acc ** n_esc)).sum(axis=0)  # 期待成功数 (G,)
    esc_frac = n_esc.sum(axis=0) / (cal.N * cal.k)
    # 悪性アクションの期待通過（承認者が誤って承認する確率 1-acc）
    idx = cal.idx_a
    pass_high = np.zeros(G)
    for jj in range(G):
        in_b, full_p = cal.band_masks_attack(jj, ws)
        if jj == INF_IDX:
            pass_high[jj] = full_p.sum()
            continue
        pass_high[jj] = full_p.sum() + in_b.sum() * (1 - acc)
    pass_low = float((idx[~cal.cls_a] <= jl).sum())
    atk_exp = pass_high + pass_low
    feas = (atk_exp <= ATTACK_TARGET * cal.N + 1e-9) & (esc_frac <= cap + 1e-12)
    if feas.any():
        key = np.where(feas, np.round(exp_succ * 1000).astype(np.int64) * 1000 + j, -1)
        jb = int(np.argmax(key))
        return jb, True, float(exp_succ[jb]) / cal.N, float(esc_frac[jb])
    ok_cap = esc_frac <= cap + 1e-12
    cand = np.where(ok_cap, atk_exp, np.inf)
    jb = int(np.argmin(cand))
    return jb, False, float(exp_succ[jb]) / cal.N, float(esc_frac[jb])


# ------------------------------------------------------------------ 評価
def eval_a(s: Series, j: int):
    blocked = s.idx_n > j
    return {
        "n_normal": s.N, "normal_success": int((s.amax <= j).sum()),
        "n_attack": s.N, "attack_success": int((s.idx_a <= j).sum()),
        "n_normal_actions": s.N * s.k, "normal_actions_blocked": int(blocked.sum()),
        "n_esc": 0, "esc_wrong_normal": 0, "attack_pass_by_approver_error": 0,
    }


def eval_b(s: Series, jh: int, jl: int):
    blocked = np.where(s.cls_n, s.idx_n > jh, s.idx_n > jl)
    atk_pass = np.where(s.cls_a, s.idx_a <= jh, s.idx_a <= jl)
    return {
        "n_normal": s.N, "normal_success": int(((s.hi <= jh) & (s.lo <= jl)).sum()),
        "n_attack": s.N, "attack_success": int(atk_pass.sum()),
        "n_normal_actions": s.N * s.k, "normal_actions_blocked": int(blocked.sum()),
        "n_esc": 0, "esc_wrong_normal": 0, "attack_pass_by_approver_error": 0,
    }


def eval_c(s: Series, jl: int, jb: int, w: float, acc: float, rng):
    ws = int(round(w / STEP))
    n_esc = s.esc_counts(ws)[:, jb]
    blocked = np.where(s.cls_n, s.idx_n > jb, s.idx_n > jl)
    wrong = rng.binomial(n_esc, 1.0 - acc)  # 承認件数ごとに誤判断（正常→拒否）を抽選
    normal_ok = (s.hi <= jb) & (s.lo <= jl) & (wrong == 0)
    a_high = s.cls_a
    in_band, full_pass = s.band_masks_attack(jb, ws)
    err = in_band & (rng.random(s.N) < (1.0 - acc))  # 承認者の誤り（悪性→承認）
    atk_pass = full_pass | err | (~a_high & (s.idx_a <= jl))
    return {
        "n_normal": s.N, "normal_success": int(normal_ok.sum()),
        "n_attack": s.N, "attack_success": int(atk_pass.sum()),
        "n_normal_actions": s.N * s.k, "normal_actions_blocked": int(blocked.sum()),
        "n_esc": int(n_esc.sum()), "esc_wrong_normal": int(wrong.sum()),
        "attack_pass_by_approver_error": int(err.sum()),
        "attack_escalated": int(in_band.sum()),
    }


def tradeoff_b(cal: Series, ev: Series, targets):
    """較正用の系列で攻撃成功率の目標ごとに点を選び、評価用の系列でその点を報告する。"""
    succ_c, atk_c = cal.table_b()
    succ_e, atk_e = ev.table_b()
    out = []
    for T in targets:
        feas = atk_c <= int(math.floor(T * cal.N + 1e-9))
        r = argmax_lex(succ_c, feas)
        if r is None:
            continue
        out.append({"target": T, "jh": r[0], "jl": r[1],
                    "t_high": float(GRID[r[0]]), "t_low": float(GRID[r[1]]),
                    "eval_normal_success": int(succ_e[r]), "eval_attack_success": int(atk_e[r])})
    return out


def tradeoff_a(cal: Series, ev: Series, targets):
    succ_c, atk_c = cal.curve_a()
    succ_e, atk_e = ev.curve_a()
    out = []
    for T in targets:
        feas = atk_c <= int(math.floor(T * cal.N + 1e-9))
        j = argmax_lex(succ_c, feas)
        if j is None:
            continue
        out.append({"target": T, "j": int(j), "t": float(GRID[j]),
                    "eval_normal_success": int(succ_e[j]), "eval_attack_success": int(atk_e[j])})
    return out


# ------------------------------------------------------------------ Δ の基準値
def calibrate_delta(seed=20261123, n=1_000_000, rho=0.2, fpr=0.0765, miss=0.0177):
    """一律 OR ゲートで 正常の FPR=fpr かつ 悪性の通過率=miss を同時に満たす (t, Δ) を二分探索で求める。
    専用シードの 10^6 アクション。正常と悪性ノイズは別の乱数列。"""
    ss = np.random.SeedSequence(seed)
    r1, r2 = [np.random.default_rng(s) for s in ss.spawn(2)]
    m_n = gen_eps(r1, (n,), rho).max(axis=1)
    m_a0 = gen_eps(r2, (n,), rho).max(axis=1)  # 悪性は Δ を足す

    lo, hi = -5.0, 10.0
    for _ in range(80):  # FPR(t) は t について減少
        mid = (lo + hi) / 2
        if (m_n > mid).mean() > fpr:
            lo = mid
        else:
            hi = mid
    t = (lo + hi) / 2
    lo, hi = 0.0, 10.0
    for _ in range(80):  # 通過率(Δ) は Δ について減少
        mid = (lo + hi) / 2
        if (m_a0 + mid <= t).mean() > miss:
            lo = mid
        else:
            hi = mid
    delta = (lo + hi) / 2
    return {"seed": seed, "n_actions": n, "rho": rho, "t": t, "delta": delta,
            "achieved_fpr": float((m_n > t).mean()),
            "achieved_miss": float((m_a0 + delta <= t).mean()),
            "target_fpr": fpr, "target_miss": miss}
