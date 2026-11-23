import csv,json,hashlib,datetime
from pathlib import Path
R=Path(__file__).resolve().parents[1];T=R.parent/'target'
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
def write(name,records):
 with (R/name).open(newline='') as f: fields=next(csv.reader(f))
 with (R/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(records)
claims=[]
def claim(i,text,loc,scope,role,status,level,e,limits,nxt):
 claims.append(dict(zip(['claim_id','claim_text','source_locator','scope','primary_or_secondary','status','recalculation_level','evidence_ids','limitations','next_check'],[i,text,loc,scope,role,status,level,e,limits,nxt])))
claim('C001','H1: 低相関の全kでS−Gの95%区間が±3ポイント内、高相関で最大差の下限≥10ポイント','prereg/cycle1.json#/hypotheses/0; README.md:17','指定16セルの合成分布・20seed','primary','Verified','2: saved counts, independent aggregation','E002;E003;E005;E009;E010','H1の層別スコアは未保存。生成器の全系列再構築は未実施。区間はseed変動のみ。','任意: 実スコア保存と選択を考慮した同時区間')
claim('C002','H2: k8,rho.2,q1で階層−一律の正常成功率の差の95%下限≥20ポイント、両攻撃率平均≤2.5%','prereg/cycle1.json#/hypotheses/1; README.md:18','Δ=2.806973646099917、合成主条件、calib制約2%','primary','Verified','3: saved synthetic task scores and independent calibration/evaluation','E002;E003;E004;E005;E009;E010;E011','攻撃が必ず高危険、低危険の閾値∞。実環境安全保証ではない。','任意: 未使用実タスク・適応攻撃を評価')
claim('C003','H3: 独立2群の仮想表[[7,5],[2,10]]でFisher p≥.05、指定二項モデルの検出力CP95%上限<.8','prereg/cycle1.json#/hypotheses/2; README.md:19; experiments/analyze.py:233','各群n12の独立二項モデルに限定','primary','Verified','2 + independent exact enumeration from mathematical specification','E002;E003;E005;E007;E009','原典は同一タスクの対応比較。独立モデルの検出力は原典の検出力ではない。観測率を真値と仮定した例示。','I001: 本文を踏まえ範囲を更新、仮想例のまま保持')
claim('C004','攻撃の半分が低危険ツール経由ならk8,rho.2で階層の利点は4.783ポイントへ縮む','README.md:23; docs/limitations.md:19','q_high=.5探索的、他条件固定','secondary','Verified','2: saved counts','E003;E005;E009','当該条件の全タスク別スコアは未保存、適応的攻撃ではない。','任意: 異なる攻撃経路・危険度の誤分類を評価')
claim('C005','H2改善幅はΔに強く依存しΔ2,3,3.5で約54.4,25.2,7.767ポイント','docs/limitations.md:8','k8,rho.2,q1、探索的感度','secondary','Verified','2: saved counts','E003;E005;E009','Δの実在システム対応は仮定。探索的結果。','任意: 実ログによる分布・分離度推定')
claim('C006','手順独立のもと実測アクションFPRによる幾何式はほぼ一致する健全性チェック','prereg/cycle1.json#/exploratory_plan; docs/limitations.md:17','H1の16セル、探索的','secondary','Verified','2: saved counts plus algebraic check','E002;E003;E005;E009;E010','同一評価系列のFPR利用、独立の予測性能検証ではない。','任意: 手順間依存を導入し別仮説として登録')
write('claims.csv',claims)
# Hashes apply to explicit nonsecret evidence; no source fulltext is copied.
def ev(e,kind,p,loc,result,limits,cls,method='read/hash/static inspection',log='audit_evidence/recompute.log',version=None):
 path=Path(p)
 return dict(evidence_id=e,kind=kind,source_uri=str(path.relative_to(R)) if path.is_relative_to(R) else str(path),source_version=version or '830be2b',locator=loc,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),acquired_utc=now,method=method,command_log=log,observed_result=result,limitations=limits,claim_ids=cls)
evs=[
 ev('E001','preservation manifest',R/'audit_evidence/before.json','/files; /commit; /status','27 files and clean HEAD fixed; final comparison in preservation.json','git object database is not content-hashed','C001;C002;C003;C004;C005;C006',log='audit_evidence/preservation.json'),
 ev('E002','preregistration and local Git timeline',T/'prereg/cycle1.json','/hypotheses/0..2; /data_split; /statistical_analysis; e369c29','registered blob unchanged through HEAD; commits order registration before implementation/results','local Git timestamps are not independently authenticated','C001;C002;C003;C006',log='audit_evidence/history.json'),
 ev('E003','saved synthetic counts',T/'results/cycle1/main/raw.jsonl','key=(type,cell,gate,series,seed); h3_sim counts_x_by_y','9241 rows; 462 groups each 20 seeds; count constraints pass','not action-level original scores outside main condition','C001;C002;C003;C004;C005;C006'),
 ev('E004','saved continuous synthetic task scores',T/'results/cycle1/main/raw_tasks.npz','seeds[0:20]; calib/eval_max_high,max_low,mal_score,mal_is_high','a/b main thresholds and 80 condition/seed/series count pairs match; no calib/eval task tuple overlap','maxima omit per-action approval scores and chronological routes','C002'),
 ev('E005','independent recalculation code',R/'independent_checks/recompute.py','ci/fisher/betacf/select and full execution','544 metric rows; all original comparisons match 1e-9 tolerance; fixtures pass','shares numpy version with target; H1 and sensitivity are count-level only','C001;C002;C003;C004;C005;C006',method='design from prereg definitions; execute designated Python',version='audit implementation'),
 ev('E006','isolated existing tests execution',R/'audit_evidence/tests.log','pytest final summary','21 passed in 2.87s, two inherited config warnings','existing tests import target copy, so not independent verification','C001;C002;C003',log='audit_evidence/tests_execution.json',version='audit run'),
 ev('E007','provided mechanically extracted paper fulltext',R.parent/'sources/paper_fulltext.txt','p232 lines1158-1163; p234 §4.9 lines1356-1393; p238 lines1790-1804','FPR7.65% confirmed; benign7/12 vs2/12 same tasks; unsafe13/14 vs0/7; text identifies paired losses','original raw task outcomes absent; no fresh publisher retrieval or extraction QA; publication status not independently checked','C002;C003',log='audit_evidence/source_hashes.json',version='provided DOI 10.22266/ijies2026.1231.11 text'),
 ev('E008','オーケストレーターが取得した API 応答',R/'source_evidence/paper_record.json','/doi; /題名; /公開日; /取得記録/0','OpenAlex W7235568065; retrieved 2026-11-23 13:53:26.931693+00:00; title/DOI match; metadata date2026-12-31','API record abstract_only; no fulltext evidence from this record; future issue date alone does not invalidate paper','C002;C003',log='audit_evidence/source_hashes.json',version='OpenAlex saved response; https://doi.org/10.22266/ijies2026.1231.11'),
 ev('E009','target analysis outputs for numerical comparison',T/'results/cycle1/analysis/analysis.json','/results where hypothesis=H1/H2/H3; metric/condition keys','used only as comparison values after defining calculations; not grounds for validity verdict','does not independently establish correctness','C001;C002;C003;C004;C005;C006'),
 ev('E010','simulator source',T/'experiments/sim.py','rng_for:26; Series:46; calibrate_a/b:124-142; calibrate_c:145-173; eval:177-220','normal common-factor covariance; strict > block; risk-based thresholds; approval model matches declared simplification','full production firewall architecture not represented','C001;C002;C006'),
 ev('E011','independent structural diagnostics',R/'independent_checks/integrity_results.json','/expected_cells_match; /threshold_mismatch; /approval_diagnostics','all expected cells present; thresholds identical calib/eval; no infeasible rows; approval threshold branch changes observed','c full-score calibration not independently reconstructed','C002',log='audit_evidence/integrity.log',version='audit derived'),
 ev('E012','claim locator only',T/'README.md','lines17-24 (statements only)','identifies actual reported claims; not used to infer correctness','publication writing quality excluded','C001;C002;C003;C004;C006'),
 ev('E013','runtime metadata',T/'results/cycle1/main/run_meta.json','/python; /numpy; /prereg_sha256; /delta_calibration','Python3.12.16 numpy2.5.1; requirement and audit numpy2.5.1 match; Δ=2.806973646099917','runtime metadata self-reported; full environment lock absent','C002'),
]
# Actual source acquisition time is preserved explicitly for the API response.
for x in evs:
 if x['evidence_id']=='E008':x['acquired_utc']='2026-11-23T13:53:26.931693+00:00'
write('evidence.csv',evs)
issues=[]
def issue(i,severity,title,loc,e,cl,expected,observed,steps,impact,fix,recheck,priority,effort):
 issues.append(dict(issue_id=i,severity=severity,certainty='Confirmed',title=title,source_locator=loc,evidence_ids=e,claim_ids=cl,expected=expected,observed=observed,reproduce_steps=steps,impact=impact,proposed_fix=fix,recheck=recheck,priority=priority,effort_estimate=effort,additional_api_cost=0,currency='JPY',status='Open'))
issue('I001','Minor','原典本文で判明した対応構造と分母を解釈に反映する','experiments/analyze.py:233-255; docs/limitations.md:23; source fulltext p234 §4.9 and p238','E007;E008;E005','C003','独立群H3の教育的計算と原典の対応評価を区別し、既知の事実を更新する','研究は独立群モデルに明示的に限定済み。ただし提供本文では同一タスク7/12→2/12、危険呼出し13/14→0/7と判明。14対14は原典の分母ではない。','本文lines1361-1393,1797-1804とanalyze.py233-255を照合','H3の計算は維持。原典の検出力・有意性や安全性との非対称性を推論する根拠には使えない。H1/H2に影響なし。','事前登録を保持し本文確認後の注記を追加。H3を仮想独立群例として明示し14対14は架空例とするか撤去。','H3数学値不変、原典対応・13/14対0/7の明示、原典検出力への外挿なし','P1','local 0.5–1h')
issue('I002','Improvement','承認ゲートの非単調性は制約付き閾値選択の分岐を追加診断する','experiments/sim.py:145-173; docs/limitations.md:22; integrity_results approval_diagnostics','E003;E010;E011','','非単調性を実装不良と断定する前に較正曲線と制約を確認する','Δ2,w1のt_b=.25が20seed、cap.02,w1でt_bは2.75/2.8が15seedと-.25/-.3が5seedに分岐。全点feasible。較正上限は評価上限の保証ではない。','independent_checks/integrity.pyを実行し指定3セルのthresholds分布を参照','承認方式の一般的優劣は未確定。主要H1/H2/H3への影響なし。','任意: per-action scoresと各閾値の期待正常率・攻撃率・承認率を保存し全曲線を独立検証する。','追加コードで制約と閾値分岐を再現。原因特定までは探索的参考値を維持','P3','local 2–4h')
issue('I003','Improvement','事前固定時点の第三者証拠と実行環境lockを追加する','prereg/cycle1.json; audit_evidence/history.json; requirements.txt; tests','E002;E006;E013','','より強い確認的主張には第三者時刻証明と環境を保存する','登録内容は全履歴で不変、Git順序は適切。ただし時刻の独立認証なし。numpyは一致、pytestは未固定。','history.jsonとrequirements/run_metaを照合','ローカル再計算は成功。過去の固定時点と環境の第三者真正性までは証明できない。','任意: 次サイクルで第三者登録・CI artifact・依存hash lockを保存、過去固定の保証は拡張しない。','新サイクルの登録URL版とlock、CI実行を追跡可能にする','P3','local 1–2h; service optional')
write('issues.csv',issues)
print('wrote',len(claims),'claims',len(evs),'evidence',len(issues),'issues')
