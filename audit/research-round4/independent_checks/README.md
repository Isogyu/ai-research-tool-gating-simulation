# 再実行
作業ディレクトリ audit で `python3 independent_checks/recalculate.py`、続いて `python3 independent_checks/check_tables.py`。
Python3.13.2、numpy2.5.1、scipy1.18.1、pytest9.1.1（既存テストのみ）。新規install不要。元研究関数はimportしない。
recalculate.pyはrecomputed_metrics.csvとaudit_evidence内の独立結果/閾値/タスク数を生成。check_tables.pyはCSVの数値と全20シード間のsplit完全重複を検査。
統計実装はFisherを有理数列挙、t/Beta分位をSciPyで求める。対象はt定数/CP二分法の自作なのでその部分は別経路。乱数生成なし。
write_report.pyは台帳の出力用であり指標再計算には使わない。
既存テストの隔離コピーはaudit_evidence/test_copy。実行は `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -c /dev/null --rootdir=audit_evidence/test_copy -p no:cacheprovider -q audit_evidence/test_copy/tests/test_stats.py`。
