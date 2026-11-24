import csv,json,hashlib,datetime,pathlib,subprocess
T=pathlib.Path('../target');now=datetime.datetime.now(datetime.timezone.utc).isoformat();commit=subprocess.check_output(['git','-C',str(T),'rev-parse','HEAD'],text=True).strip()
def write(name,rows):
 with open(name,'w',newline='',encoding='utf-8') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
a=json.loads((T/'results/cycle1/analysis/analysis.json').read_text())['results'];idx={r['hypothesis']:i for i,r in enumerate(a) if r['verdict']}
claims=[]
def claim(cid,text,loc,primary,level,es,limits):
 claims.append(dict(claim_id=cid,claim_text=text,source_locator=loc,scope='保存合成データ・登録モデル内',primary_or_secondary=primary,status='Verified',recalculation_level=level,evidence_ids=es,limitations=limits,next_check='外的妥当性は別途未使用の実環境データで検証'))
claim('C001','H1: 支持（研究の判定）。低相関の全kで差の95%区間が±3ポイント内、rho=.8で最大点推定のkの区間下限が10以上。',f'results/cycle1/analysis/analysis.json#/results/{idx["H1"]};prereg/cycle1.json#/hypotheses/0','primary',2,'E001;E002;E004;E005;E009','保存された層別件数からの別集計。全アクション連続スコアは保存されず生成自体の独立再現は未実施。')
claim('C002','H2: 支持（研究の判定）。主条件の階層−一律の95%区間下限が20ポイント以上、各方式の評価攻撃成功率平均が2.5%以下。',f'results/cycle1/analysis/analysis.json#/results/{idx["H2"]};prereg/cycle1.json#/hypotheses/1','primary',3,'E001;E002;E003;E004;E005;E009','q_high=1.0、独立手順、Δ=2.8069736461に限定。主条件のタスク最大スコアから閾値選択も独立再計算。')
claim('C003','H3: 支持（研究の判定）。独立2群7/12対2/12でFisher両側p≥.05かつ検出力CP95%上限<.8。',f'results/cycle1/analysis/analysis.json#/results/{idx["H3"]};prereg/cycle1.json#/hypotheses/2','primary',2,'E001;E002;E004;E007;E009','原論文は対応比較。保存シミュレーション度数の別集計・仕様による厳密計算。原論文の有意性や検出力を表さない。')
claim('C004','攻撃の半分が低危険ツールを通る条件では、主条件の改善幅34.9065ポイントから4.783ポイントへ縮小する（探索的）。','README.md:23;docs/limitations.md:19;analysis.json H2 condition=k=8, rho=0.2, q_high=0.5','secondary',2,'E002;E004;E009;E011','探索的。固定qの合成攻撃であり適応攻撃ではない。保存件数から再計算。')
claim('C005','H2の改善幅はΔに強く依存し、Δ=2.0/3.0/3.5で54.405/25.1955/7.7675ポイントとなる（探索的）。','docs/limitations.md:8;analysis.json H2 conditions=感度: delta=2.0/3.0/3.5','secondary',2,'E002;E004;E009;E011','Δは仮定による分離度。区間は生成乱数の不確実性のみでモデル不確実性を含まない。')
write('claims.csv',claims)
evidence=[]
def ev(eid,kind,path,loc,obs,cids,lim='',ver=None):
 p=pathlib.Path(path)
 evidence.append(dict(evidence_id=eid,kind=kind,source_uri=path,source_version=ver or commit,locator=loc,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),acquired_utc=now,method='local read / SHA256; no external request',command_log='audit_evidence/execution.json; audit_evidence/timeline.txt',observed_result=obs,limitations=lim,claim_ids=cids))
ev('E001','研究の事前登録',str(T/'prereg/cycle1.json'),'/hypotheses/0..2;/data_split;/seeds;/statistical_analysis','初回登録e369c29と現在のSHA256一致','C001;C002;C003','Gitは第三者時点証明ではない')
ev('E002','保存合成生カウント',str(T/'results/cycle1/main/raw.jsonl'),'type=h1/cell/h3_sim; keys=(seed,cell,gate,series); counts_x_by_y','9241行、462グループ、全20seed、重複キーなし','C001;C002;C003;C004;C005','H1と探索セルは連続スコアなし')
ev('E003','保存タスク単位スコア',str(T/'results/cycle1/main/raw_tasks.npz'),'seeds;calib_*;eval_*;各(20,10000)','a/b閾値と正常・攻撃成功件数80組完全一致。較正/評価完全重複0','C002','主条件のみ。承認件数を復元する全アクションスコアなし')
ev('E004','研究側の判定・比較値',str(T/'results/cycle1/analysis/analysis.json'),';'.join(f'/results/{i} ({h})' for h,i in idx.items()),'確認的判定はいずれもsupported。再計算の正解としては用いず比較対象とした','C001;C002;C003;C004;C005')
ev('E005','研究実装',str(T/'experiments/sim.py'),'rng_for:22;gen_eps:29;calibrate_a/b/c:125/135/145;eval_a/b/c:177/187/198','較正と評価はstream分離。攻撃は悪性1件の通過を評価。Δは専用seed。','C001;C002','静的検査と既存テスト。全生成の独立再実行なし')
ev('E006','Git時系列記録','audit_evidence/timeline.txt','e369c29→961966e→6477314→6d2f5b9→2e22bba→019303e','登録はGit履歴上初回実験より前。登録本文変更なし。c帯修正後の再実行あり','C001;C002;C003','初回結果閲覧時刻・履歴外の試行・外部時刻証明は未検証',commit)
ev('E007','利用者提供の原論文機械抽出本文','../sources/paper_fulltext.txt','Table12/13:1215–1230;AgentDojo:1360–1396;Discussion:1788–1807','正常7/12→2/12は同じタスク。危険実行13/14→0/7。Clean V2の7.65%は介入率。','C002;C003','抽出本文の真正性・更新版は外部照合なし。実験元ログなし。本文は複写しない','DOI 10.22266/ijies2026.1231.11; supplied fulltext')
ev('E008','オーケストレーターが取得した API 応答','source_evidence/paper_record.json','/doi;/題名;/取得記録/0;/公開日','OpenAlex W7235568065;取得2026-11-23T22:10:55.289611Z。題名とDOI一致。登録公開日2026-12-31','C003','実公開日は確定できない。記録の本文入手状況と末尾注に不整合あり。本文はE007から別確認','OpenAlex saved response')
ev('E009','監査側の独立再計算','independent_checks/recalculate.py','ci/fisher/cp; H1;H2 task-score independent calibration;H3;exploratory effects','253指標行、比較値は許容差内。人工例・境界例通過。','C001;C002;C003;C004;C005','numpyは研究側と共通依存。t値は独立表値。結果CSVとcheck_results.json参照','audit round7')
ev('E010','隔離コピーでの既存テスト','audit_evidence/tests.log','summary:21 passed;tests_execution.json','21 passed、pytest設定警告2件','C001;C002;C003','既存テストは独立実装ではない。テスト内pilot生成のみ実行。','audit round7')
ev('E011','研究側の保持文書',str(T/'docs/limitations.md'),'lines8,19,23,31; README.md:17–23,37','仮定・探索的感度・H3限定を明記。環境記述は現メタデータと不一致。','C001;C002;C003;C004;C005','数値の根拠はE002/E003。除外発信資料は未閲覧。')
# E012 is appended after the final preservation check.
if pathlib.Path('audit_evidence/preservation.json').exists():
 ev('E012','監査前後の保全比較','audit_evidence/preservation.json','/same_manifest;/git_status_before;/git_status_after','対象通常ファイルの一覧・SHA256とGit状態を比較','C001;C002;C003;C004;C005','監査以前の真正性を証明しない','audit round7')
write('evidence.csv',evidence)
issues=[]
def issue(i,sev,title,loc,es,cs,expect,observed,repro,impact,fix,recheck,priority,effort):
 issues.append(dict(issue_id=i,severity=sev,certainty='Confirmed',title=title,source_locator=loc,evidence_ids=es,claim_ids=cs,expected=expect,observed=observed,reproduce_steps=repro,impact=impact,proposed_fix=fix,recheck=recheck,priority=priority,effort_estimate=effort,additional_api_cost=0,currency='JPY',status='Open'))
issue('I001','Minor','再現環境について保持文書と現run_metaが不一致','README.md:37;docs/limitations.md:31;results/cycle1/main/run_meta.json#/numpy','E011;E002','C001;C002;C003','現在の成果物の依存版は現在のメタデータと区別して記述','保持文書はmainメタにnumpy2.5.5と記すが現mainメタとrequirementsは2.5.1。研究Python3.12.16、監査3.13.2。','該当文とrun_metaのnumpyキーを比較','数値判定は変わらない。再現環境の追跡を混乱させる。','現成果物の版を訂正し過去版と分離。以後環境ログを保存。','版記述と対象メタの一致を確認','P2','0.5時間')
issue('I002','Improvement','承認付きゲートの探索的非単調性の原因を切り分ける','docs/limitations.md:22;experiments/sim.py:145–175','E005;E011','C002','承認方式を推奨する前に非単調性の原因を特定','研究自身が未解明と明記。帯幅、容量制約、閾値再選択が同時に変わる。欠陥とは断定しない。','保存sensitivity.csvのdelta=2.0等で幅別に比較。全経路の独立再現はNot Tested。','a/bの確認的結論を無効化しない。cの推奨には追加証拠が必要。','選択閾値・容量制約の活性・fallback頻度・期待値と抽選誤差を分解し保存。','固定閾値と再較正の両方で帯幅効果を説明可能','P3','半日程度（ローカル再分析優先）')
write('issues.csv',issues)
