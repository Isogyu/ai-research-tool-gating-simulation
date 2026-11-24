# 公開品質監査の記録

- 監査担当: codex:default
- Skill: repo-publication-audit@9f68540f8367
- 対象コミット: 553e1ad17517ce1eeb0678a15d491a5bd3866a0c
- 監査の回: 4
- 結果の検証: 正常

- 公開判定: B（主要数値と登録判定は保存データ・コード・独立監査記録で裏付けられる。Critical/Majorや重大な安全・権利の保留事項は確認されず、残る対応はMinor。ただし文書等の改善前の無条件公開は勧めない。）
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

## 公開前の必須項目（監査担当の申告）

- 秘密情報・認証情報（追跡ファイルと、取得済みの全履歴）: **問題なし** — git rev-list --objects --allとcat-fileで取得済み全23コミットの300blobを分類。298テキストblobに秘密鍵・トークン・認証URL・資格情報代入の秘匿検索を実施し、検出なし。2NPZは内部が数値配列であることを確認。Git設定に認証付きURLなし。未追跡・ignoredは0件。
- 個人情報・機密情報・作業用パス: **問題なし** — 取得済み履歴のテキストblobにメール・作業用パスを検索。メール候補は行列演算コードの誤検出、パス候補は旧テストの架空入力で、実在個人・作業領域の露出ではなかった。監査ログ・メタのパスは一般化されていた。
- 第三者の著作物（論文の文章・図表・コード）の収録と、再配布できる根拠: **問題なし** — 現行ファイル一覧、全300履歴blobの分類、paper_recordの各履歴版、長い英語文章候補、docs/paper_review.md、報告書、SVG、コードの帰属を調査。paper_recordの要旨は非収録の案内のみで、本文・PDF・他者図表・まとまった第三者コードは見つからなかった。引用は題名・DOI・集計事実と自作の説明が中心。原典本文との直接的全文一致照合は実施していない。
- リポジトリのライセンスと、依存・データのライセンスとの両立: **問題なし** — LICENSEのMIT全文、requirements.txtのnumpy==2.5.1、docs/third_party_licenses.md、docs/license_evidence.jsonの提供元URL・取得日時・ハッシュ・ライセンス式を確認。依存本体は同梱されず、MITとの両立を妨げる収録物は確認されなかった。誤ったデータ取得説明はI008の文書問題として指摘。
- データの権利・利用条件・再配布: **問題なし** — preregのdatasets、experiments/run.py・sim.py、rawとNPZ、license_evidence.jsonの空data配列を照合。実験データはnumpyによる合成生成で、外部コーパス・モデル・個票の再配布はない。論文の集計値は出典を示す参照値として使用している。

## 公開前の必須項目（決定的な検査）

- 秘密情報（追跡ファイルと全履歴）: **ok** — 検出なし
- 個人情報（作業用パス、メールアドレス）: **ok** — 検出なし
- 第三者の文章の収録（原論文の要旨・本文との照合）: **ok** — 一致なし（調べたファイル 300 件）
- ライセンス（リポジトリと外部データ）: **ok** — LICENSE は MIT; 依存 numpy==2.5.1: BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0
- 第三者のデータの再配布: **ok** — 外部データを使っていない

## 指摘

- **I001** [Minor] README.md:37; docs/limitations.md:31–32; results/cycle1/main/run_meta.json; audit/research-round7/audit_evidence/tests_execution.json: 元実験と独
- **I002** [Minor] README.md:14,34; docs/references.md:7; report/report.md:19,35,364,373; report/talk_script.md; docs/limitations.md:35: 原典確認と独立検証の範囲・時点を誤認させる。
- **I003** [Minor] report/report.md:324; report/report.html; prereg/cycle1.json#/exploratory_plan: 事前に計画した探索と事後追加分析の区別を誤って伝える。
- **I004** [Minor] README.md:再現方法; tools/render_report_assets.py: 公開成果物全体を再生成できず、更新時に本文・表・HTMLの同期が漏れやすい。
- **I005** [Minor] docs/references.md:本研究で使った統計手法: 自作統計実装が採用した定義・方式の典拠を追跡しにくい。
- **I006** [Minor] README.md; tools/report_charts.py:1: 読者が成果物の生成・確認責任を把握しにくい。
- **I007** [Minor] tests/test_sim.py; tests/test_stats.py; experiments/analyze.py: 将来の変更で判定ロジックや入力完全性の検査が壊れても検出しにくい。
- **I008** [Minor] docs/third_party_licenses.md:5: 外部データ利用と権利確認の範囲について不要な混乱を生む。

Skill の報告の全文は `skill_report.md`、実行ログは `execution_log.jsonl`、依頼文は `prompt.md`。
