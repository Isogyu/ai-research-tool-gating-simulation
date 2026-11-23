# 実行記録

作業場所: このaudit。対象: ../target。開始UTCはaudit_plan.md。以下はツール実行結果と照合した記録であり、各コマンドの個別開始時刻・実行時間は取得していない。追加の実行実績は推測で補っていない。

1. Skill / references 5種 / assets 2種をcatで読取。対象ファイル一覧、git status/log、登録、コード、テスト、README/docsをread-onlyで確認。終了0（存在しないAGENTS候補のlsを含む複合readコマンドは終了1、対象読取は完了）。関連AGENTSは探索範囲内で未発見。
2. Python標準ライブラリで95ファイルのSHA-256、HEAD/status/historyを保存。終了0。
3. `python3 independent_checks/recalculate.py > audit_evidence/recalculation.log 2>&1`。終了0、843値/833対比、不一致0。実行時seedなし（保存rawのseed1001..1020、H3保存seed31415926）。
4. 対象からstats_utils.py/common.py/test_stats.py/conftest.pyのみ監査内にコピーし、`python3 -m pytest -q audit_evidence/test_copy/tests/test_stats.py`。終了0、10 passed。親の設定2警告とaudit外cache書込拒否1警告。元ログのホームパスは個人識別を避けて伏せた。
5. `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -c /dev/null --rootdir=audit_evidence/test_copy -p no:cacheprovider -q audit_evidence/test_copy/tests/test_stats.py`。終了0、10 passed、警告なし。
6. `python3 independent_checks/check_tables.py > audit_evidence/table_checks.log 2>&1`。終了0、5152行/55行一致、プールした全シードのsplit完全一致重複0。
7. `python3 independent_checks/write_report.py`。終了0。台帳を生成し報告書を書込。
8. `python3 independent_checks/finalize.py`。成果物検査・対象前後保全比較を行う。最終結果はvalidation.json/preservation.json参照。

環境: Python3.13.2、numpy2.5.1、scipy1.18.1、pytest9.1.1、macOS26.6.1 arm64。対象ライブラリをimportしたのは隔離コピー上の既存統計テストだけ。独立再計算は対象関数のimport/コピーなし。install、runner、新規シミュレーション、有料API、外部計算、ネットワーク送信は実行なし。公開出典のread-only web閲覧はsource_review.mdに記録。
