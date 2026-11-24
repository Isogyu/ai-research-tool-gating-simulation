# 再実行

監査ディレクトリから次を実行する。入力は ../target の保存データのみ。対象コードのimportや新規実験は行わない。依存はPython標準ライブラリ、numpy2.5.1、scipy1.18.1。

```sh
python3 independent_checks/recalculate.py > audit_evidence/recalculation.log 2>&1
python3 independent_checks/additional_checks.py > audit_evidence/additional_checks.log 2>&1
```

1本目がrecomputed_metrics.csvを新規作成し、2本目が承認攻撃の対比を追記するため順序を守る。2本目だけ繰り返すと追記が重複する。finish_audit.pyは現在の台帳・報告の組立と保全比較を行う今回専用の記録であり、新規の別監査にそのまま使わない。

既存テストはaudit_evidence/test_copyへ複製し、`python3 -m pytest -q -p no:cacheprovider audit_evidence/test_copy/tests -k 'not pilot_end_to_end_counts'`で20件成功。テストは対象の複製モジュールを使うが、独立計算コードはこれに依存しない。テスト中の小さな人工入力生成を研究main/pilotの再実験と混同しない。

入力ハッシュはmanifest_before/after、結果はindependent_results.jsonとadditional_results.json。丸め前浮動差は1e-8、件数は完全一致。追加有料API・外部計算0。未実施の範囲はaudit_report.md。
