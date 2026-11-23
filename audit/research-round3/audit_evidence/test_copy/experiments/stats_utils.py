"""統計の自作ユーティリティ（標準ライブラリ + numpy のみ）。"""
from __future__ import annotations

import math

import numpy as np

# t 分布 0.975 分位点（自由度 19）。事前登録の解析は 20 シード固定。
T_975_DF19 = 2.0930240544
Z_975 = 1.959963984540054


def t_ci(values, t_crit: float | None = None):
    """平均, 下限, 上限, SD, d_z。n=20（df=19）以外は t_crit を明示する必要がある。"""
    x = np.asarray(values, dtype=float)
    n = len(x)
    if n == 20:
        t_crit = T_975_DF19
    elif t_crit is None:
        raise ValueError("t_crit required for n != 20")
    mean = float(x.mean())
    sd = float(x.std(ddof=1)) if n > 1 else float("nan")
    half = t_crit * sd / math.sqrt(n)
    dz = mean / sd if sd and sd > 0 else None
    return mean, mean - half, mean + half, sd, dz


# ---------------------------------------------------------------- Fisher
def _hyper_pmf(x: int, r1: int, c1: int, n: int) -> float:
    return math.comb(c1, x) * math.comb(n - c1, r1 - x) / math.comb(n, r1)


def fisher_exact_two_sided(a: int, b: int, c: int, d: int) -> float:
    """2x2 表 [[a,b],[c,d]] の両側 Fisher 正確検定。
    確率が観測表の確率×(1+1e-7) 以下の表をすべて合計する。"""
    r1, r2, c1 = a + b, c + d, a + c
    n = r1 + r2
    lo, hi = max(0, r1 - (n - c1)), min(r1, c1)
    p_obs = _hyper_pmf(a, r1, c1, n)
    thr = p_obs * (1 + 1e-7)
    total = 0.0
    for x in range(lo, hi + 1):
        p = _hyper_pmf(x, r1, c1, n)
        if p <= thr:
            total += p
    return min(1.0, total)


def binom_pmf(n: int, p: float):
    return np.array([math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(n + 1)])


def fisher_p_table(n1: int, n2: int):
    """群1 の成功数 x (0..n1)、群2 の成功数 y (0..n2) ごとの p 値行列。"""
    P = np.zeros((n1 + 1, n2 + 1))
    for x in range(n1 + 1):
        for y in range(n2 + 1):
            P[x, y] = fisher_exact_two_sided(x, n1 - x, y, n2 - y)
    return P


def exact_power(n1: int, n2: int, p1: float, p2: float, alpha: float = 0.05) -> float:
    P = fisher_p_table(n1, n2)
    w = np.outer(binom_pmf(n1, p1), binom_pmf(n2, p2))
    return float(w[P < alpha].sum())


# ---------------------------------------------------------------- 区間
def _binom_cdf(k: int, n: int, p: float) -> float:
    return sum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(0, k + 1))


def clopper_pearson(x: int, n: int, alpha: float = 0.05):
    """Clopper–Pearson 区間（二分法。n が大きい場合は対数で計算）。"""

    def log_pmf(i, p):
        if p <= 0:
            return 0.0 if i == 0 else -math.inf
        if p >= 1:
            return 0.0 if i == n else -math.inf
        return (math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
                + i * math.log(p) + (n - i) * math.log1p(-p))

    def cdf(k, p):  # P(X<=k)
        if k < 0:
            return 0.0
        if k >= n:
            return 1.0
        # 平均付近から離れた項は無視できるが、単純に全部足す（n<=1e5 で十分高速とは限らないので numpy 化）
        idx = np.arange(0, k + 1)
        if p <= 0:
            return 1.0
        if p >= 1:
            return 0.0
        lg = (math.lgamma(n + 1) - np.vectorize(math.lgamma)(idx + 1)
              - np.vectorize(math.lgamma)(n - idx + 1)
              + idx * math.log(p) + (n - idx) * math.log1p(-p))
        return float(np.exp(lg).sum())

    def bisect(f, lo=0.0, hi=1.0, it=100):
        for _ in range(it):
            mid = (lo + hi) / 2
            if f(mid):
                hi = mid
            else:
                lo = mid
        return (lo + hi) / 2

    if x == 0:
        lower = 0.0
    else:
        # lower: P(X>=x | p) = alpha/2  -> 1-cdf(x-1,p) が増加関数
        lower = bisect(lambda p: 1 - cdf(x - 1, p) >= alpha / 2)
    if x == n:
        upper = 1.0
    else:
        # upper: P(X<=x | p) = alpha/2 -> cdf は p について減少
        upper = bisect(lambda p: cdf(x, p) <= alpha / 2)
    return lower, upper


def wilson(x: int, n: int, z: float = Z_975):
    p = x / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return centre - half, centre + half


def newcombe_diff(x1: int, n1: int, x2: int, n2: int, z: float = Z_975):
    """リスク差 p1-p2 の Newcombe (method 10, Wilson 合成) 95% 区間。"""
    p1, p2 = x1 / n1, x2 / n2
    l1, u1 = wilson(x1, n1, z)
    l2, u2 = wilson(x2, n2, z)
    d = p1 - p2
    lo = d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2)
    hi = d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)
    return d, lo, hi


def odds_ratio(a: int, b: int, c: int, d: int):
    """標本オッズ比 ad/bc。0 を含む場合は None（無限大または不定）。"""
    if b * c == 0:
        return None
    return a * d / (b * c)
