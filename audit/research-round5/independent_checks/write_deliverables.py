"""Assemble audit ledgers from inspected evidence; does not modify target."""
from pathlib import Path
import json,csv,hashlib,datetime
B=Path(__file__).resolve().parents[1];T=B.parent/'target'
before=json.loads((B/'audit_evidence/before.json').read_text());s=json.loads((B/'independent_checks/summary.json').read_text());now=datetime.datetime.now(datetime.timezone.utc).isoformat()
def csvout(name,rows):
 headers=next(csv.reader((B/name).open()))
 with (B/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=headers);w.writeheader();w.writerows(rows)
claims=[]
def claim(i,text,loc,scope,primary,status,level,ev,lim,nextcheck='保存済みデータの検証は完了'):
 claims.append(dict(claim_id=i,claim_text=text,source_locator=loc,scope=scope,primary_or_secondary=primary,status=status,recalculation_level=level,evidence_ids=ev,limitations=lim,next_check=nextcheck))
claim('C001','H1: ρ=0,.2の全kで層独立予測との差の95%区間が±3ポイント内、ρ=.8の最大平均差の区間下限≥10','prereg/cycle1.json#/hypotheses/0; README.md:17','固定閾値・独立手順の合成モデル','primary','Verified',2,'E001;E002;E004;E006;E008','H1全16セルを確認。タスク生スコア未保存。区間はシード乱数の変動のみ')
claim('C002','H2: 主条件の階層−一律の正常成功差は20ポイント以上で、評価攻撃率の両ゲート平均≤2.5%','prereg/cycle1.json#/hypotheses/1; README.md:18','k=8,rho=.2,q_high=1,delta=2.806973646099917','primary','Verified',3,'E002;E003;E004;E005;E006;E008','全20シードの較正・評価のa/bを保存スコアから検算。q_high=1は階層側に有利')
claim('C003','H3: 独立2群7/12対2/12のFisher両側p≥.05かつ登録モデルの検出力CP95%上限<.8','prereg/cycle1.json#/hypotheses/2; README.md:19','推定件数を置いた独立二項の教育的計算','primary','Verified',2,'E002;E004;E006;E007;E008','原論文の実件数・対応構造・検出力の検証ではない。CPはMC誤差のみ')
claim('C004','攻撃の半分が低危険を通るq_high=.5では主条件の改善差は4.783ポイントに縮小','README.md:23','k=8,rho=.2;探索的','secondary','Verified',2,'E004;E006;E008','q=.5のタスクスコア未保存。集計件数と静的実装からの検証')
claim('C005','H2の改善幅はΔに強く依存しΔ=2,3,3.5で54.4,25.2,7.767ポイント','docs/limitations.md:8','k=8,rho=.2;探索的感度分析','secondary','Verified',2,'E004;E006;E008','各パラメータ一因子変更。経験的な外部妥当性の証明ではない')
claim('C006','手順独立のもと実測アクションFPRの幾何モデルは合成の正常タスク成功をほぼ再現','prereg/cycle1.json#/exploratory_plan; docs/limitations.md:17','H1全16セルの探索的健全性チェック','secondary','Verified',2,'E002;E003;E004;E006;E008','構成上の帰結。実測FPRは評価集合の値を用いる説明的診断で、未使用データ予測ではない')
claim('C007','原典評価は同一タスクの対応比較で危険分母は14→7である','experiments/analyze.py:236,253; results/cycle1/analysis/analysis.json H3 notes','原典の評価設計について研究が添えている事実認定','secondary','Inconclusive',0,'E007;E009','APIの要旨には対応構造も実件数もない。主張が誤りと確認したわけではない','原典本文の該当表を提示するか、未確認の仮定に書き換える')
csvout('claims.csv',claims)
evidence=[]
def ev(i,kind,path,loc,result,cids,limitations='',version=None,log='audit_evidence/executions.json'):
 p=B/path if not path.startswith('../target/') else B/path
 evidence.append(dict(evidence_id=i,kind=kind,source_uri=path,source_version=version or before['commit'],locator=loc,sha256=hashlib.sha256(p.read_bytes()).hexdigest(),acquired_utc=now,method='ローカル静的照合・独立再計算（各ログ参照）',command_log=log,observed_result=result,limitations=limitations,claim_ids=cids))
ev('E001','Git履歴と入力固定','audit_evidence/before.json','commit/status/files; prereg_history.txt; experiment_history.txt','27ファイル固定、dirtyなし。登録e369c29が実装・初回結果より前','C001;C002;C003','Git日時単独では第三者の時点証明にならない')
ev('E002','事前登録','../target/prereg/cycle1.json','/hypotheses/0..2; /data_split; /seeds; /statistical_analysis','登録ハッシュはrun_metaと一致、履歴上の変更なし','C001;C002;C003;C006')
ev('E003','ソースコード・既存テスト','../target/experiments/sim.py','rng_for; calibrate_a/b/c; eval_a/b/c; audit_evidence/pytest.log','既存21テスト成功。ネットワーク呼出しなし。較正/評価は別spawn key','C001;C002;C006','既存テストは研究側コードを使うため独立再計算とは別')
ev('E004','保存生データ（セル別件数）','../target/results/cycle1/main/raw.jsonl','type,cell,gate,series,seedで一意。h3_sim counts_x_by_y','9241行、462群×20seed、各群10000正常・10000攻撃（H1は正常のみ）','C001;C002;C003;C004;C005;C006','H1・他セルはタスク単位スコアでない。生LLM応答は存在しない')
ev('E005','保存タスクスコア','../target/results/cycle1/main/raw_tasks.npz','seeds; calib/eval_max_high,max_low,mal_score,mal_is_high','主条件20seed×2系列×2ゲートで80件の検算、較正閾値も最適規則に一致','C002','主条件a/bのみ。各アクション・各層の元ノイズや承認抽選は保存されない')
ev('E006','研究側の数値集計（比較先）','../target/results/cycle1/analysis/analysis.json','results[].hypothesis/metric/condition; tradeoff.json','原値として使用。結論の根拠は独立計算側','C001;C002;C003;C004;C005;C006','研究側の結論を真と仮定していない')
ev('E007','オーケストレーターが取得した API 応答','source_evidence/paper_record.json','題名,doi,公開日,要旨,取得記録/0','OpenAlex W7235568065、取得2026-11-23 13:53:26.931693+00:00。題名・DOI・要旨を照合','C003;C007','公開日2026-12-31は監査日より後。本文・著者・巻号・件数・対応構造は未確認',version='OpenAlex取得記録 2026-11-23; abstract_only',log='source_evidence/paper_record.json')
ev('E008','監査側の独立実行','independent_checks/summary.json','H1,H2,H3,verdicts,metric_rows,mismatches; task_checks.json; integrity.json','11107対比で不一致0。主要判定すべてsupported。split間の保存正常スコア対と攻撃スコアの完全一致0','C001;C002;C003;C004;C005;C006','同じnumpy依存あり。コードは対象をimportしない。全生成の再実行なし',version='independent_checks/recalculate.py; environment.json')
ev('E009','原典評価条件の研究側記述','../target/experiments/analyze.py','236行および253行; docs/limitations.md:23','原典の対応比較・危険分母14→7を断定して出力するがAPI要旨には根拠なし','C007','偽と確認したのではなく、提示された出典から確認不能')
csvout('evidence.csv',evidence)
issues=[dict(issue_id='I501',severity='Minor',certainty='Confirmed',title='原典の対応構造・危険分母の断定が保存出典の範囲を超える',source_locator='experiments/analyze.py:236,253; results/cycle1/analysis/analysis.json H3 notes; docs/limitations.md:23',evidence_ids='E007;E009',claim_ids='C007',expected='要旨で確認できない評価設計は未確認の仮定として記述する',observed='同一タスクの対応比較、分母14→7という断定を分析出力に含む。取得記録の要旨には件数・対応情報がない',reproduce_steps='source_evidence/paper_record.jsonの要旨とanalyze.pyの236/253行のnoteを照合',impact='H1〜H3の登録モデル内の数値・判定には影響なし。原典への事実認定を裏付けられない',proposed_fix='「原典の対応構造・分母は未確認。仮に対応比較なら…」とし、14→7は根拠がなければ削除。または本文の版・表・取得記録で裏付ける',recheck='保存出典に根拠がある、または未確認の仮定と明記され原典の事実認定になっていないこと',priority='P2',effort_estimate='0.5時間（条件表現への修正）',additional_api_cost='0',currency='JPY',status='Open')]
csvout('issues.csv',issues)
print('wrote claims/evidence/issues')
