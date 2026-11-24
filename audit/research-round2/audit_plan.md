# 独立監査計画

- audit ID: research-round2-20261123T143422Z。作業場所は依頼指定の現在ディレクトリ。
- 対象: ../target、HEAD 3af3345a40db1bb530208c13d74076fb923a3e76。開始時 dirty: D docs/critique/cycle1.json。対象は変更しない。
- 用途: 技術者向け発信。独立研究監査 Skill と指定 references/assets を適用。
- C001 H1、C002 H2、C003 H3独立群数値、C004 承認帯と再実行、C005 較正/評価分離、C006 原典への統計的推論制限、C007 原典と新規性。
- E001 prereg/history、E002 raw counts、E003 task arrays、E004 source/tests、E005 reported analysis、E006 publisher PDF、E007 independent execution。
- 入力24ファイルを明示的に確認後ハッシュ保存。秘密設定・Git objects は内容出力しない。既存CSVはヘッダのみ。
- 主条件は raw_tasks.npz の較正/評価各20×10000件から閾値選択と成功数を別実装で再計算。その他は raw.jsonl の件数から別集計。対象集計コードを import/コピーしない。
- 許容差: 数値指標1e-8、整数件数0、t区間端点1e-8（対象の打切りt定数の丸めに対応）。欠測/重複は失敗。
- 統計: preregのseed単位対応差t95%区間(df19)、H1全16セル・H2主セル。H3両側Fisher確率順序、alpha .05、独立二項の厳密検出力と保存10万反復表、CP両側95%。追加の確認的検定なし。bootstrapなし。乱数の追加生成実験なし。
- 監査コード人工例: Fisher既知表、t平均/SD、承認帯上下端/無限閾値。承認結果は保存seedから主条件のみ再構築し件数を照合（探索的な実装検査）。
- 既存テストはソース確認後に隔離コピーで実施、外部呼出なし、end-to-end実験runner呼出テストは除外。上限ローカル10分、外部計算/有料APIなし。
- Git時刻は履歴順序の証拠に限定。第三者による事前固定証明なし。全セルaction-level保存なし、原典raw/モデル実験/網羅的新規性探索はNot Tested。
