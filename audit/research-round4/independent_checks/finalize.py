from pathlib import Path
import json,hashlib,csv,subprocess,datetime
R=Path(__file__).resolve().parents[1];T=R.parent/'target'
# Redact home location exposed by inherited pytest configuration in the first test run.
p=R/'audit_evidence/existing_tests.log'
s=p.read_text(); home=str(Path.home());p.write_text(s.replace(home,'<HOME>'))
before=json.loads((R/'audit_evidence/input_manifest_before.json').read_text())
after={str(p.relative_to(T)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(T.rglob('*')) if p.is_file() and '.git' not in p.parts}
(R/'audit_evidence/input_manifest_after.json').write_text(json.dumps(after,indent=2))
git=json.loads((R/'audit_evidence/git_before.json').read_text())
status=subprocess.check_output(['git','-C',str(T),'status','--porcelain'],text=True)
head=subprocess.check_output(['git','-C',str(T),'rev-parse','HEAD'],text=True)
pres={'completed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'files_before':len(before),'files_after':len(after),'added':sorted(after.keys()-before.keys()),'deleted':sorted(before.keys()-after.keys()),'changed':[p for p in before.keys()&after.keys() if before[p]!=after[p]],'head_unchanged':head==git['head'],'git_status_unchanged':status==git['status']}
pres['preserved']=not(pres['added'] or pres['deleted'] or pres['changed']) and pres['head_unchanged'] and pres['git_status_unchanged']
(R/'audit_evidence/preservation.json').write_text(json.dumps(pres,indent=2))
valid={}
for name in ['claims.csv','evidence.csv','issues.csv','recomputed_metrics.csv']:
 with (R/name).open() as f:
  rr=list(csv.DictReader(f)); assert rr and all(None not in r for r in rr)
 valid[name]=len(rr)
claims=list(csv.DictReader((R/'claims.csv').open())); issues=list(csv.DictReader((R/'issues.csv').open()))
assert all(r['status'] in ['Verified','Supported','Inconclusive','Contradicted','Not Tested'] for r in claims)
assert all(r['severity'] in ['Critical','Major','Minor','Improvement'] for r in issues)
assert any(r['issue_id']=='I001' and r['severity']=='Major' for r in issues)
assert pres['preserved']
assert (R/'executive_summary.md').stat().st_size>0
result={'audit_status':'partial','research_verdict':'Workshop or Technical Report Ready（合成モデルの仮定内でH1〜H3を再現）','publication_verdict':'Not Yet Publishable','independent_recalculation_done':True,'data_leak_found':False,'summary':'主要数値の対比833件は許容差内で一致。主条件の改善差34.9065ポイントと閾値選択も再現。発信用原稿・図の欠落が続き、I001（Major）は未解消。対象の保全を確認し、必須5成果物と独立コードを保存した。','not_tested':['最終原稿・HTML・図の数値／表現／視覚品質（受領複製で欠落）','主条件a/b以外の原アクションからの再現、承認ゲートの機構と非単調性の原因','生成runner・全シミュレーションテスト・Δ較正の再生成','実エージェントでの効果、原典実験の再現、体系的な新規性調査','外部時刻証拠による登録固定時点と初回結果閲覧以前の固定の証明']}
(R/'structured_report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
valid['preserved']=pres['preserved'];valid['checked_utc']=pres['completed_utc']
(R/'audit_evidence/validation.json').write_text(json.dumps(valid,indent=2))
print(json.dumps(valid,indent=2))
