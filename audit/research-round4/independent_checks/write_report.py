from pathlib import Path
import csv,json,hashlib,datetime,subprocess
R=Path(__file__).resolve().parents[1]; T=R.parent/'target'; now=datetime.datetime.now(datetime.timezone.utc).isoformat()
def writecsv(name,fields,rows):
 with (R/name).open('w') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
claims=[
['C001','H1の登録判定は支持（低相関全kは±3点内、高相関最大kの下限は10点以上）','prereg/cycle1.json#/hypotheses/0; results/cycle1/analysis/analysis.json#results[H1]','生成モデル内の20シード','primary','Verified','2','E001;E002;E003;E005','H1のタスク別スコアは未保存。層間相関と手順間相関を区別。','実環境一般化は別実験'],
['C002','主H2の階層−一律34.9065点と評価攻撃成功率1.869%（両方式）','prereg/cycle1.json#/hypotheses/1; raw.jsonl keys cell=grid_k8_rho0.2_q1.0','q_high=1.0の合成主条件','primary','Verified','3','E002;E003;E004;E005;E006','攻撃が常に高危険クラスという有利な仮定。現実の効力ではない。','なし（保存された主条件の範囲）'],
['C003','独立2群の仮想例でFisher p>=.05、検出力<.8、H3登録判定は支持','prereg/cycle1.json#/hypotheses/2; raw.jsonl type=h3_sim','各群12件の独立二項モデルの教育的計算','primary','Verified','2','E002;E003;E005;E007','原典は対応比較。原典の有意性・検出力の証明としては使えない。','原典への推論にはタスクの対応データが必要'],
['C004','探索的な差・感度とトレードオフ表は保存されたカウントから再集計可能','results/cycle1/analysis/{analysis.json,tradeoff.csv,sensitivity.csv}','全grid32セルと感度11セル、承認ゲート含む','secondary','Verified','2','E003;E005','ゲートcの原スコア/承認乱数は保存されず、個別生成経路は未検証。CSVの数値列を照合した。','cの機構は新しい保存データなしでは未確定'],
['C005','実装は較正/評価の別乱数系列を使い、主条件で完全一致のスコア重複を認めない','experiments/sim.py:rng_for; experiments/run.py:run_cell; raw_tasks.npz','静的コードと保存主条件','secondary','Supported','3','E004;E005;E006','全アクションスコアがないため独立性を完全証明しない。条件間の乱数共有は対応比較として意図されたもの。','全splitの真正性は独立実行記録が必要'],
['C006','最終発信用原稿・図の数値/表現/視覚品質を確認できる','report/report.md; report/report.html; report/figures/fig1.svg..fig6.svg','受領作業ツリー','primary','Not Tested','N/A','E001;E008','11発信ファイルが削除状態。Git履歴の過去版は受領最終物の代わりにしない。','I001: 最終成果物を含めて再提出'],
['C007','原典の識別子と主要要旨数値、および対応比較という解釈','DOI:10.22266/ijies2026.1231.11; docs/limitations.md:23','出版社PDFの該当箇所と照合','secondary','Supported','N/A','E007','原典の実験結果そのものは再現せず。全文精読・体系的関連研究調査ではない。','公開版を固定し参照範囲を記録'],
['C008','事前登録が初回結果閲覧以前に固定されたこと','prereg/cycle1.json; git history e369c29→75724dc→961966e','受領Git履歴','secondary','Inconclusive','N/A','E001;E002','登録内容は履歴内で不変、登録コミットが実装/結果コミットに先行。ただし自己申告時刻だけで外部の事前固定は証明しない。','第三者登録/CI等の時刻証拠'],
['C009','実エージェントでも同じ安全性・有用性改善が得られる','prereg/cycle1.json#/threats_to_validity; README.md:23-29','外的妥当性（研究は主張を制限）','secondary','Not Tested','N/A','E002;E006','実エージェントの実験は保存されていない。追加生成・有料APIは実行していない。','別途承認済みの実環境検証が必要']]
fields=['claim_id','claim_text','source_locator','scope','primary_or_secondary','status','recalculation_level','evidence_ids','limitations','next_check']
writecsv('claims.csv',fields,[dict(zip(fields,x)) for x in claims])
ev=[]
def evidence(eid,kind,path,loc,result,claims,lim=''):
 p=T/path
 ev.append(dict(evidence_id=eid,kind=kind,source_uri=str(Path('../target')/path),source_version='f03aa3ce5e040cc3abd9b8c766f38fd2f6a2429e + recorded deletions',locator=loc,sha256=hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else '',acquired_utc=now,method='read-only inspection / independent computation as specified',command_log='audit_evidence/commands.md',observed_result=result,limitations=lim,claim_ids=claims))
evidence('E001','version and preservation','.git','HEAD; status; prereg history in audit_evidence/git_before.json','HEAD固定、追跡12ファイル削除。95研究ファイルを前後ハッシュ比較。','C001;C005;C006;C008','Git自己申告時刻は外部登録証明ではない')
evidence('E002','preregistration','prereg/cycle1.json','/hypotheses/0..2; /seeds; /data_split; /statistical_analysis','20シード、較正/評価各10000、登録H1-H3を確認。run_metaの登録SHAと一致。','C001;C002;C003;C008')
evidence('E003','saved raw counts','results/cycle1/main/raw.jsonl','rows 1..9241; key=(type,cell,seed,gate,series); h3_sim counts_x_by_y','462群でシード集合と分母一致、重複キーなし。主要/探索的差を別実装集計。','C001;C002;C003;C004')
evidence('E004','task-level scores','results/cycle1/main/raw_tasks.npz','seeds; calib/eval_{max_high,max_low,mal_score,mal_is_high}; [seed_index,task_index]','20x10000の主条件各split。80組のゲート別成功数と較正20シードの全閾値探索が一致。','C002;C005','層別の元スコア/個々のアクション、承認乱数は含まれない')
# Independent outputs live under audit, not target.
ev.append(dict(evidence_id='E005',kind='independent execution',source_uri='audit_evidence/independent_results.json',source_version='audit round4',locator='recalculation.log; table_checks.json; recomputed_metrics.csv rows 2..844',sha256=hashlib.sha256((R/'audit_evidence/independent_results.json').read_bytes()).hexdigest(),acquired_utc=now,method='independent_checks/recalculate.py; independent_checks/check_tables.py',command_log='audit_evidence/commands.md',observed_result='843計算値、833対比で不一致0、H1-H3支持。5152 tradeoff行と55 sensitivity行一致。',limitations='833対比のうち主H2の4率はタスク段階、他は保存カウントの集計段階。',claim_ids='C001;C002;C003;C004;C005'))
evidence('E006','source and unit tests','experiments/sim.py','rng_for; Series; calibrate_a/b/c; eval_a/b/c; experiments/run.py:run_cell; tests/test_stats.py','原コードは静的検査のみ。コピー上の統計テスト10件成功。','C002;C005;C009','実験runner、生成を含むtest_sim.pyは実行しない。')
ev.append(dict(evidence_id='E007',kind='primary publisher source',source_uri='https://inass.org/wp-content/uploads/2026/08/2026123111-2.pdf',source_version='Vol19 No12 2026 pp219-242; DOI 10.22266/ijies2026.1231.11',locator='PDF p1 abstract/header; p16 lines1327-1359; p20 lines1763-1776 (web extraction)',sha256='',acquired_utc=now,method='web open/find at publisher; DOI open failed then exact DOI search',command_log='audit_evidence/source_review.md',observed_result='識別子/要旨数値を確認。本文は同じタスクで比較し、正常7/12→2/12、危険操作13/14→0/7と明記。',limitations='原典実験/配布artifactの再現なし。可変URL、PDFファイルをローカル固定していない。',claim_ids='C003;C007'))
evidence('E008','publication inventory','report','README.md:21,59,66; git status paths report/*','最終原稿MD/HTML、結果表、図6個、発表原稿、今後の課題が受領ツリーに存在しない。','C006','Git履歴にあることと受領最終版の存在は別。')
evidence('E009','environment provenance','results/cycle1/main/run_meta.json','/python; /numpy; requirements.txt:1; README.md:37','run_metaのnumpy2.5.5と指定2.5.1が不一致。監査環境は2.5.1で集計再現。','C002;C004','元実行時の実際の依存版は確認できない。')
fields=['evidence_id','kind','source_uri','source_version','locator','sha256','acquired_utc','method','command_log','observed_result','limitations','claim_ids'];writecsv('evidence.csv',fields,ev)
fields=['issue_id','severity','certainty','title','source_locator','evidence_ids','claim_ids','expected','observed','reproduce_steps','impact','proposed_fix','recheck','priority','effort_estimate','additional_api_cost','currency','status']
issues=[['I001','Major','Confirmed','受領複製に発信用原稿・図がなく最終発信物を監査できない','report/report.md; report/report.html; report/results.md; report/figures/fig1.svg..fig6.svg; README.md:21,59,66','E001;E008','C006','発信対象の最終原稿/図が受領複製に存在する','11発信ファイルがGit上削除状態。主要数値は検証できるが最終表現/図の確認ができない','git -C ../target status --porcelain と report配下の存在確認','用途である発信前妥当性確認の完了を妨げる','最終発信物を含む読み取り専用複製を再提出し、数値/図/結論を再照合','原稿と図の存在・リンク・数値・限定表現・視覚品質の監査完了','P1','再提出後0.5–1日程度','0','USD','Open'],['I401','Improvement','Confirmed','本実験の依存版記録と再現指定の食い違いが未解決','results/cycle1/main/run_meta.json#/numpy; requirements.txt:1; README.md:37','E009;E005','C002;C004','元実行環境と再現環境の違いが実行証拠で説明される','保存メタ2.5.5、再現指定と監査実行2.5.1。研究文書も理由不明と開示','run_meta /numpy と requirements.txt を比較','今回の数値一致は維持。元生成環境の忠実な復元に限界がある','元runのlock/環境ログがあれば追加。なければ復元不能と明記し、今後は実行時環境を自動保存','実行単位の依存版とハッシュが追跡できること','P3','証拠探索1–2時間（不在なら開示のみ）','0','USD','Open']]
writecsv('issues.csv',fields,[dict(zip(fields,x)) for x in issues])
(R/'audit_evidence/source_review.md').write_text('''# 一次出典確認
出版社の公開PDFを閲覧（取得UTC: '''+now+'''）。DOI resolverのopenは取得失敗、DOI完全一致検索から出版社へ到達。
URL: https://inass.org/wp-content/uploads/2026/08/2026123111-2.pdf
照合箇所: PDF p1 題名/DOI/要旨、p16 AgentDojo比較、p20 結論中の正常介入率/対応比較。
DOI、題名、Clean V2の要旨数値を確認。正常7/12→2/12は同じタスクによる比較。危険操作は13/14→0/7で、同じ分母ではない。
本監査は原典の実験再現、原典のコード監査、撤回/改版履歴の網羅調査はしていない。公開可能性を掲載日からだけで否定しない。
探索語: 完全一致DOI。探索範囲: 出版社の原典該当箇所。体系的な関連研究検索/新規性の優先権確認はNot Tested。
本文の取得で研究の独立群仮定の限界を確認したが、登録時の仮定計算を原典の検定へ事後置換しない。
''')
(R/'independent_checks/README.md').write_text('''# 再実行
作業ディレクトリ audit で `python3 independent_checks/recalculate.py`、続いて `python3 independent_checks/check_tables.py`。
Python3.13.2、numpy2.5.1、scipy1.18.1、pytest9.1.1（既存テストのみ）。新規install不要。元研究関数はimportしない。
recalculate.pyはrecomputed_metrics.csvとaudit_evidence内の独立結果/閾値/タスク数を生成。check_tables.pyはCSVの数値と全20シード間のsplit完全重複を検査。
統計実装はFisherを有理数列挙、t/Beta分位をSciPyで求める。対象はt定数/CP二分法の自作なのでその部分は別経路。乱数生成なし。
write_report.pyは台帳の出力用であり指標再計算には使わない。
既存テストの隔離コピーはaudit_evidence/test_copy。実行は `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -c /dev/null --rootdir=audit_evidence/test_copy -p no:cacheprovider -q audit_evidence/test_copy/tests/test_stats.py`。
''')
print('wrote claims',len(claims),'evidence',len(ev),'issues',len(issues))
