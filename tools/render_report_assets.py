"""報告書の表（report/results.md）と図（report/figures/）を、分析結果から作り直す。

使い方: python tools/render_report_assets.py
入力: results/cycle*/analysis/analysis.json と report/verdicts.json（事前登録の基準による仮説の判定）
標準ライブラリだけで動く。report/report.md の本文と report.html は作り直さない。
"""
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report_charts  # noqa: E402

root = Path(__file__).resolve().parents[1]


def results_block(results: list[dict[str, Any]], verdicts: dict[str, str]) -> str:
    v = {"supported": "支持", "not_supported": "不支持", "inconclusive": "判定保留"}
    lines = ["### 仮説の判定（事前登録の基準による）", ""]
    lines += [f"- **{k}**: {v.get(s, s)}" for k, s in sorted(verdicts.items())] or ["（判定なし）"]
    lines += ["", "### 事前登録した仮説の検証結果", "", report_charts.results_table(results, "confirmatory"), "",
              "### 探索的分析（仮説の検証ではない。事前登録の判定基準を当てはめていない分析）", "", report_charts.results_table(results, "exploratory")]
    return "\n".join(lines)


results = []
for p in sorted(root.glob("results/cycle*/analysis/analysis.json")):
    cycle = int(re.search(r"cycle(\d+)", p.as_posix()).group(1))
    results += [r | {"cycle": cycle} for r in json.loads(p.read_text(encoding="utf-8")).get("results", [])]
verdicts = json.loads((root / "report" / "verdicts.json").read_text(encoding="utf-8"))
(root / "report" / "figures").mkdir(parents=True, exist_ok=True)
(root / "report" / "results.md").write_text(results_block(results, verdicts) + "\n", encoding="utf-8")
for name, svg in report_charts.charts_for(results).items():
    (root / "report" / "figures" / name).write_text(svg, encoding="utf-8")
print("report/results.md と report/figures/ を作り直した")
