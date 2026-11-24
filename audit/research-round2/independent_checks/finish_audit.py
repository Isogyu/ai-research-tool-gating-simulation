from pathlib import Path
import json,csv,hashlib,subprocess,datetime
r=Path('../target');out=Path('audit_evidence');now=datetime.datetime.now(datetime.timezone.utc).isoformat()
# Preserve timeline, avoiding author identities.
(out/'git_timeline.txt').write_text(subprocess.check_output(['git','-C',str(r),'log','--format=%H %aI %cI %s']).decode())
prereg_unchanged=not subprocess.check_output(['git','-C',str(r),'diff','e369c2922b8fe4abd7b2be5dab88deab1498cddd','HEAD','--','prereg/cycle1.json'])
meta=json.loads((r/'results/cycle1/main/run_meta.json').read_text())
assert hashlib.sha256((r/'prereg/cycle1.json').read_bytes()).hexdigest()==meta['prereg_sha256']
raw=[json.loads(s) for s in (r/'results/cycle1/main/raw.jsonl').read_text().splitlines()]
means={}
for q in [1.,.5]:
 for g in ['a','b','c_w0.25','c_w0.5','c_w1.0']:
  rs=[x for x in raw if x.get('cell')==f'grid_k8_rho0.2_q{q}' and x.get('gate')==g and x['series']=='eval']
  means[f'q={q},{g}']={k:sum(x[k] for x in rs)/2000 for k in ['normal_success','attack_success']}
(out/'condition_means.json').write_text(json.dumps(means,indent=2))
# Isolated-test warning has no audit-relevant personal path.
p=out/'pytest.log';text=p.read_text();import re
text=re.sub(r'/Users/[^\s:]+','[local path]',text);p.write_text(text)
headers={n:next(csv.reader(open(n+'.csv'))) for n in ['claims','evidence','issues']}
def write(name,rows):
 with open(name+'.csv','w') as f:
  w=csv.DictWriter(f,fieldnames=headers[name]);w.writeheader();w.writerows(rows)
def claim(i,txt,loc,scope,status,level,ev,lim='',next=''):
 return dict(claim_id=i,claim_text=txt,source_locator=loc,scope=scope,primary_or_secondary='primary' if i in ['C001','C002'] else 'secondary',status=status,recalculation_level=level,evidence_ids=ev,limitations=lim,next_check=next)
write('claims',[
 claim('C001','H1の事前規定(A)(B)が支持される','prereg/cycle1.json#/hypotheses/0','合成モデルの全16セル','Verified','2','E001;E002;E005;E007','H1個票の層スコアは未保存。seed間のMonte Carlo区間であり実環境の区間ではない'),
 claim('C002','主条件で階層ゲートの正常成功率改善が20ポイント以上、両方式の攻撃成功率平均2.5%以下','prereg/cycle1.json#/hypotheses/1','k8,rho.2,q1,Delta2.80697','Verified','3','E001;E002;E003;E005;E007','q1は高危険クラスが全攻撃を包含する仮定。一般的安全性の保証ではない'),
 claim('C003','独立2群の教育的H3でp>=.05かつ検出力<.8','prereg/cycle1.json#/hypotheses/2','仮想独立12対12','Verified','2','E001;E002;E005;E007','原典への有意性/検出力の推論には使えない'),
 claim('C004','承認帯の格子下端の不一致は解消し再実行値は主条件で仕様と整合する','experiments/sim.py:81-103; results/cycle1/main/raw.jsonl','主条件の3幅・2系列・20seed','Verified','3 (stored-seed replay)','E002;E004;E007','全条件のc最適化と抽選の独立再構築は未実施。既存テスト20件成功'),
 claim('C005','較正データから選んだ主条件a/b閾値を別評価系列へ固定する','experiments/run.py:49-90; raw_tasks.npz','主条件20seed','Verified','3','E003;E004;E007','Git時刻で外部の事前固定は証明できず、共通乱数による条件間の依存はある'),
 claim('C006','H3/安全性補助検定の原典への解釈は撤回・制限されている','experiments/analyze.py H3 note; docs/limitations.md:3-10','現行analysis.json','Verified','document + independent paired-table bounds','E004;E005;E006;E007','原典rawの独立再解析ではない'),
 claim('C007','原典のDOI・本文と参照数値は出版元で照合できる','publisher PDF pp219,234,238','2026-11-23に閲覧できた版','Supported','primary source text','E006','PDF画像取得は失敗。発行未来日だけから不存在とは判断できない'),
 claim('C008','現実のエージェントでも同じ改善幅・安全性を実現する','監査上の外的妥当性検査','実環境への一般化','Not Tested','none','E001;E004','実モデル/適応攻撃/手順依存のデータなし','別の未使用実環境データが必要'),
 claim('C009','関連研究に対する学術的新規性が確立している','監査上の新規性検査','網羅的文献比較','Not Tested','none','E006','原典照合のみ。網羅的探索は未実施','関連研究の系統的比較'),
])
def evidence(i,kind,path,loc,method,result,claims,lim=''):
 p=r/path
 return dict(evidence_id=i,kind=kind,source_uri=str(Path('../target')/path) if i not in ['E006','E007'] else path,source_version='3af3345a40db1bb530208c13d74076fb923a3e76' if i not in ['E006','E007'] else 'accessed '+now,locator=loc,sha256=hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else '',acquired_utc=now,method=method,command_log='audit_evidence/execution_record.json',observed_result=result,limitations=lim,claim_ids=claims)
write('evidence',[
 evidence('E001','preregistration','prereg/cycle1.json','/hypotheses; /data_split; git e369c29→6477314→6d2f5b9→3af3345','Git history, byte hash','登録内容は初版から不変。ローカルGit履歴上は実装より先行','C001;C002;C003;C005','第三者時刻証明なし'),
 evidence('E002','stored raw counts','results/cycle1/main/raw.jsonl','type/cell/gate/series/seed composite key','independent JSON parser','9241行・462群・全群seed1001..1020・各10000件','C001;C002;C003;C004'),
 evidence('E003','task arrays','results/cycle1/main/raw_tasks.npz','seeds; calib_*; eval_* (20,10000)','independent empirical CDF calibration / direct score evaluation','a/b閾値40組、成功件数160項目一致。主条件較正評価のexact tuple overlap 0','C002;C005','maximaだけではcの承認件数を復元できない'),
 evidence('E004','implementation/tests','experiments/sim.py','81-103 approval; 173-204 calibration; run.py 49-90','static safety review; isolated pytest; stored-seed replay','20 passed, 1 end-to-end deselected。主条件c720件数一致','C004;C005;C006','対象集計コードは独立コードにimportしていない。既存テストのみ隔離実装をimport'),
 evidence('E005','reported estimates','results/cycle1/analysis/analysis.json','results keyed by hypothesis/metric/condition','comparison after independent estimates','H1,H2,H3比較値は許容差内。H3注意書き確認','C001;C002;C003;C006','報告文を数値の根拠にしない'),
 evidence('E006','publisher primary source','https://inass.org/wp-content/uploads/2026/08/2026123111-2.pdf','pp219 abstract;234 interactive results;238 utility','web open/find; DOI resolver failed; PDF screenshot failed','題名/DOI一致。独立群の仮定が原典の設計と違うことを本文で確認','C006;C007;C009','テキスト閲覧のみ。原典raw未取得。audit_evidence/source_review.md参照'),
 evidence('E007','independent execution','independent_checks/recalculate.py; independent_checks/check_approval.py','audit_evidence/recalculation_summary.json; approval_summary.json; pytest.log','Python3.13.2/numpy2.5.1/scipy1.18.1','665指標行・比較値不一致0・人工例成功','C001;C002;C003;C004;C005;C006','全セル個票の再生成はしない'),
])
write('issues',[dict(issue_id='I201',severity='Minor',certainty='Confirmed',title='再実行後の承認方式の採用状況と出典整理が古いまま',source_locator='docs/limitations.md:14-15; docs/paper_review.md:3-5; results/cycle1/main/run_meta.json#/stage',evidence_ids='E002;E004;E005;E006;E007',claim_ids='C004;C007',expected='現行の再実行/検算状況と一次出典確認範囲が技術発信資料で一致する',observed='承認方式を再実行・検算済みだがlimitationsは採用保留のまま。paper_reviewは要旨のみと記載',reproduce_steps='limitations 14-15とmain/analysis出力履歴および独立approval_summaryを比較',impact='主要数値は変わらないが読者が採用可能な結果と証拠範囲を誤認する',proposed_fix='事前登録を保持したまま現行版の再実行と検算の範囲/日付を追記し、出典整理を本文照合に更新',recheck='現行HEADのmain/analysis commit、主条件の独立検算範囲、原典本文の節と照合',priority='P2',effort_estimate='30-60 min',additional_api_cost='0',currency='JPY',status='Open')])
print(json.dumps({'means':means,'prereg_unchanged':prereg_unchanged},ensure_ascii=False,indent=2))
