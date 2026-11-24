# 実行台帳

cwdは依頼指定audit/。入力集合はinput_manifest_before.json、環境とGitはenvironment_and_git.json。コマンドは秘密を含まない。

| 順序 | 処理 | 出力と終了状態 |
|---|---|---|
| 1 | Skill/references/assets、対象JSON/コード/テストをread-onlyで確認。Git status/log/show、入力SHA256取得 | environment_and_git.json, input_manifest_before.json。成功 |
| 2 | python3 independent_checks/recalculate.py | recalculate.log、exit1: system PythonにNumPyなし |
| 3 | project .venv/bin/python independent_checks/recalculate.py | recalculate_venv.log、exit1: venv単独ではSciPyなし |
| 4 | PYTHONPATHで既存のlocal Python3.13 site-packagesを指定しvenv Pythonでrecalculate.py | recalculate_scipy.log、exit0 |
| 5 | 静的確認済み実装/テストだけaudit_evidence/test_copyへコピー、PYTHONDONTWRITEBYTECODE=1、pytest -p no:cacheprovider -k 'not pilot_end_to_end_counts' -q | existing_tests.log、exit0、18 passed/1 deselected |
| 6 | 固定人工例check_approval_boundary.py | approval_boundary.log、exit0、仕様不一致を再現 |
| 7 | venv Python independent_checks/check_tables.py | table_checks.log、exit0、10447照合項目の不一致0 |
| 8 | 同じ対象ファイル集合のハッシュとGit状態を比較、成果物CSVのenumと参照整合を検査 | preservation.json、deliverable_validation.json |

再実行の正確な環境変数・コマンドはindependent_checks/README.md。監査時のUTC開始はenvironment_and_git.json、終了はpreservation.json。純粋な保存データ集計に乱数seed/反復の追加なし。H3は保存seed31415926の100000回度数を再利用。対象研究のrunner/analyzeは実行していない。PDF出典の照会成功/失敗はsource_checks.md。
