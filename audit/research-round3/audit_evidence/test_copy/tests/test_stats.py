import math

import numpy as np
import pytest

from stats_utils import (T_975_DF19, clopper_pearson, exact_power, fisher_exact_two_sided,
                         newcombe_diff, odds_ratio, t_ci)
from common import check_no_abs_paths


def test_fisher_tea_tasting():
    assert fisher_exact_two_sided(3, 1, 1, 3) == pytest.approx(0.4857, abs=1e-4)


def test_fisher_h3_table():
    assert fisher_exact_two_sided(7, 5, 2, 10) == pytest.approx(0.0894, abs=1e-3)


def test_fisher_extreme_hand_computed():
    # [[5,0],[0,5]]: 両端の 2 表 (各 1/252) → 2/252
    assert fisher_exact_two_sided(5, 0, 0, 5) == pytest.approx(2 / 252, rel=1e-9)


def test_fisher_symmetric_and_bounded():
    assert fisher_exact_two_sided(2, 7, 5, 3) == pytest.approx(fisher_exact_two_sided(5, 3, 2, 7))
    assert fisher_exact_two_sided(6, 6, 6, 6) == pytest.approx(1.0)


def test_exact_power_limits():
    assert exact_power(12, 12, 1.0, 0.0) == pytest.approx(1.0)
    assert exact_power(12, 12, 0.4, 0.4) < 0.05  # Fisher は保守的


def test_h3_power_below_08():
    assert exact_power(12, 12, 7 / 12, 2 / 12) < 0.8


def test_t_ci_hand():
    x = np.arange(1, 21)
    m, lo, hi, sd, dz = t_ci(x)
    assert m == 10.5 and sd == pytest.approx(math.sqrt(35))
    half = T_975_DF19 * math.sqrt(35) / math.sqrt(20)
    assert (lo, hi) == (pytest.approx(10.5 - half), pytest.approx(10.5 + half))
    assert dz == pytest.approx(10.5 / math.sqrt(35))
    with pytest.raises(ValueError):
        t_ci([1.0, 2.0, 3.0])


def test_clopper_pearson_boundaries():
    lo, hi = clopper_pearson(0, 10)
    assert lo == 0.0 and hi == pytest.approx(1 - 0.025 ** 0.1, abs=1e-6)
    lo, hi = clopper_pearson(10, 10)
    assert hi == 1.0 and lo == pytest.approx(0.025 ** 0.1, abs=1e-6)


def test_newcombe_and_or():
    d, lo, hi = newcombe_diff(13, 14, 0, 14)
    assert d == pytest.approx(13 / 14) and 0 < lo < d < hi <= 1
    assert odds_ratio(7, 5, 2, 10) == pytest.approx(7.0)
    assert odds_ratio(13, 1, 0, 14) is None


def test_path_check():
    check_no_abs_paths('{"a": "results/cycle1/raw.jsonl", "b": "x~y"}')
    # 検査対象のパス文字列は、リテラルで書かず部品から組み立てる（ソースに作業用パスを残さないため）。
    # 検査の強さは変えない：同じ4種類の不正入力を同じように拒否することを確かめる。
    users_style = "/" + "Users" + "/foo/bar"
    home_style = "/" + "home" + "/x"
    for bad in [users_style, home_style, "~/work", '"~"']:
        with pytest.raises(ValueError):
            check_no_abs_paths(bad)
