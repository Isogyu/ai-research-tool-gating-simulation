# 公開品質監査の記録

- 監査担当: codex:default
- Skill: repo-publication-audit@9f68540f8367
- 対象コミット: 0e478c6a0cc9bad7e7997abb283e26309e1f1ed5
- 監査の回: 3
- 結果の検証: 正常

- 公開判定: B（主要主張は保存結果・実装・事前登録に裏付けられ、Critical/Majorや重大な安全・権利の保留事項は見つからなかった。残る対応は文書更新、出典・再生成手順・AI利用説明、回帰テストのMinor。最新脆弱性と原典書誌の未照合は明示しており、具体的な重大リスクの兆候はない。）
- 確認済み得点: 91 / 100、保留点: 2
- LinkedIn 投稿判定: 修正・確認後に可

| 項目 | 得点 | 保留 | 上限 |
|---|---:|---:|---:|
| 研究・検証の妥当性 | 25 | 0 | 25 |
| 再現性 | 18 | 0 | 20 |
| 技術的正確性・コード品質 | 14 | 0 | 15 |
| セキュリティ・公開リスク | 14 | 1 | 15 |
| README・ドキュメント | 8 | 0 | 10 |
| 学術的・技術的信頼性 | 7 | 1 | 10 |
| LinkedInでの発信価値 | 5 | 0 | 5 |

## 指摘

- **D101** [Minor] README.md:37,52; docs/limitations.md「実行環境の記録」; results/cycle1/main/run_meta.json: 存在しない依存版不一致への対処や、元実験と再計算環境の混同を招く。
- **D102** [Minor] README.md:34; docs/limitations.md; docs/references.md; report/report.md:33,330; report/talk_script.md; report/future_work.md; audit/research
- **D103** [Minor] report/report.md:322; prereg/cycle1.json exploratory_plan: 確認的分析との区別は保たれるが、探索分析が計画済みだったことを誤って伝える。
- **R101** [Minor] README.md:59; tools/render_report_assets.py: 数値分析は再現できるが公開成果物全体の更新方法が追跡しにくい。
- **C101** [Minor] docs/references.md; README.md; tools/report_charts.py: 手法の帰属と成果物の作成・検証責任を追跡しにくい。
- **T101** [Minor] tests/test_sim.py; tests/test_stats.py; experiments/analyze.py: 将来の変更で判定規則や入力完全性検査が壊れても既存テストで検出できない可能性がある。

Skill の報告の全文は `skill_report.md`、実行ログは `execution_log.jsonl`、依頼文は `prompt.md`。
