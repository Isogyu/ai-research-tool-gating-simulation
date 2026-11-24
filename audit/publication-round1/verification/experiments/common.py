"""成果物の書き出し前チェック（絶対パス・ホームのパスの混入を防ぐ）。"""
from __future__ import annotations

import re

_PAT = re.compile(r"(/Users/|/home/|(?<![\w.])~/|(?<![\w.])~(?=[\"'\s/]|$))")


def check_no_abs_paths(text: str, label: str = "") -> None:
    m = _PAT.search(text)
    if m:
        s = max(0, m.start() - 30)
        raise ValueError(f"絶対パスらしい文字列を検出 ({label}): ...{text[s:m.end() + 30]!r}")
