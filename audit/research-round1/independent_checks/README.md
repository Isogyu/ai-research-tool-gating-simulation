# 再実行

対象のコードを変更せず audit/ を cwd とする。Python 3.13.2、NumPy 2.5.5、SciPy 1.18.1 を使用。再計算は対象の集計コードを import しない。NumPy は研究実装と共通依存であり乱数生成は再実行しない。SciPy は監査側の統計関数として使用。

```sh
PYTHONPATH=~/.local/lib/python3.13/site-packages ~/autonomous-ai-research/.venv/bin/python independent_checks/recalculate.py
~/autonomous-ai-research/.venv/bin/python independent_checks/check_tables.py
PYTHONDONTWRITEBYTECODE=1 ~/autonomous-ai-research/.venv/bin/python independent_checks/check_approval_boundary.py
```

recalculate.py は CSV を作り直し、check_tables.py が表照合を追記するためこの順序で一度ずつ実行する。再実行時は既存監査を別場所に保全する。
主要計算 1842 行、表照合10447行、合計12289行。比較元がある項目だけ一致/不一致を判定し、比較元のない記述統計を一致件数に混ぜない。保存スコアの再集計は主条件 a/b のみ段階3、他のカウントからの集計は段階2。

check_approval_boundary.py は静的確認済み実装コピーへの補助テストであり、独立再計算の証拠とは分ける。固定人工例だけを用いる。

既存単体テストの実行:
```sh
PYTHONDONTWRITEBYTECODE=1 ~/autonomous-ai-research/.venv/bin/python -m pytest -p no:cacheprovider audit_evidence/test_copy/tests -k 'not pilot_end_to_end_counts' -q
```
対象コードとテストのコピーだけを使用し、研究runnerを起動するend-to-endテストは除外。単体テスト内の小規模合成入力生成は実施。追加の研究実験は実施していない。

実行ログ: recalculate.log は system Python のNumPy欠落による失敗、recalculate_venv.log はvenvのSciPy欠落による失敗。既存ローカルSciPyのパスを明示した recalculate_scipy.log が成功ログ。インストールなし。existing_tests.log は18 passed/1 deselected。approval_boundary.log は仕様不一致の再現。table_checks.log は表の一致件数。
