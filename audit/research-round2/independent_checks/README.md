# 再実行

監査ディレクトリをcwdとし、既存環境のPython 3.13.2、numpy 2.5.1、SciPy 1.18.1を使用。インストール不要。対象への書込・外部呼出・有料計算なし。

```sh
python3 independent_checks/recalculate.py > audit_evidence/recalculation.log 2>&1
python3 independent_checks/check_approval.py > audit_evidence/approval.log 2>&1
PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider independent_checks/isolated_target/tests -k 'not pilot_end_to_end'
```

1本目がrecomputed_metrics.csvを新規出力し、2本目が承認方式の720行を追記する。必ずこの順で実行する。基本665行＋承認720行。入力は../targetのraw.jsonl/raw_tasks.npz/analysis.json。報告値は比較用にだけ使用し、独立推定は保存生スコア・件数と登録定義から計算する。対象集計コードをimportしない。

人工例はFisherの既知表、平均/標準偏差、承認帯の格子下端・等号・無限閾値を含む。主条件a/bの閾値は較正スコアの経験CDFで全格子を比較し、成功数は連続スコアの直接判定。cは保存seedを再構築し、閾値を固定したまま直接判定する。全セル個票の再構築ではない。

既存テストだけは監査内へコピーした実装をimportする。このコピーは独立実装ではなく、回帰検査用。end-to-endの新規pilot生成は実行していない。

finish_audit.pyは台帳作成補助であり、科学的な推定コードではない。再計算結果・環境はaudit_evidenceのJSON/ログに保存する。計算段階2は保存件数からの再集計、段階3は保存タスクスコアまたは保存seed再構築からの判定。新規モデル生成の段階4は行っていない。
