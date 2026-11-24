from pathlib import Path
import csv,json,hashlib,subprocess,datetime
A=Path('.');T=Path('../target');E=A/'audit_evidence'
now=datetime.datetime.now(datetime.timezone.utc).isoformat();before=json.loads((E/'manifest_before.json').read_text())
after={str(p.relative_to(T)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(T.rglob('*')) if p.is_file() and '.git' not in p.relative_to(T).parts}
(E/'manifest_after.json').write_text(json.dumps(after,indent=2))
status=subprocess.check_output(['git','--no-optional-locks','-C',str(T),'status','--short'],text=True)
(E/'git_after.txt').write_text(status)
preservation=dict(utc=now,files_before=len(before),files_after=len(after),added=sorted(after.keys()-before.keys()),deleted=sorted(before.keys()-after.keys()),changed=[k for k in before.keys()&after.keys() if before[k]!=after[k]],git_status_unchanged=status==(E/'git_before.txt').read_text(),scope='all ordinary target files excluding .git; Git HEAD/status checked separately')
(E/'preservation.json').write_text(json.dumps(preservation,indent=2));assert not any(preservation[k] for k in ['added','deleted','changed']);assert preservation['git_status_unchanged']
res=json.loads((E/'independent_results.json').read_text());assert not res['mismatches']
def write_csv(name,rows):
 with open(name) as f: headers=next(csv.reader(f))
 with open(name,'w') as f:
  wr=csv.DictWriter(f,fieldnames=headers);wr.writeheader();wr.writerows(rows)
def claim(i,text,loc,scope,status,level,ev,lim,nextcheck,primary='primary'):
 return dict(claim_id=i,claim_text=text,source_locator=loc,scope=scope,primary_or_secondary=primary,status=status,recalculation_level=level,evidence_ids=ev,limitations=lim,next_check=nextcheck)
write_csv('claims.csv',[
claim('C001','H1登録判定(A)(B)を満たす','prereg/cycle1.json#/hypotheses/0','指定の独立手順・3層正規ORモデル','Verified','2','E002;E003;E005','保存集計からの検算。全アクションの層スコアは未保存','実分布への一般化には独立の実データが必要'),
claim('C002','H2主条件で階層−一律の正常成功差が20ポイント以上かつ攻撃成功平均が両者2.5%以下','prereg/cycle1.json#/hypotheses/1','k8 rho.2 q1.0 Delta2.8069736461','Verified','3 for main task outcomes; 2 for seed CI','E002;E003;E005','主条件は攻撃が全て高危険クラスを通る。安全性は分布内の平均であり将来保証ではない','q=.5とDelta感度を発信で併記'),
claim('C003','H3独立2群数学例のFisher p>=.05かつ検出力CP上限<.8','prereg/cycle1.json#/hypotheses/2','仮想独立群7/12対2/12のみ','Verified','2 plus independent exact enumeration','E002;E003;E005','原典の対応タスクの検出力を示さない。推定効果を真の率と置く条件付き計算','教育例であることを全掲載箇所に明記'),
claim('C004','主条件a/bの較正選択と評価成功件数が保存連続スコアに整合','experiments/run.py:91; results/cycle1/main/raw_tasks.npz','20seeds/calib+eval/a+b','Verified','3','E003;E005','生成前の層スコアから最大値への処理は静的検査のみ','元スコアと生成時環境を保存'),
claim('C005','探索的な感度分析・曲線・承認ゲートの集計値は保存データと整合','results/cycle1/analysis/{analysis.json,tradeoff.csv,sensitivity.csv}','全43セル5ゲートの保存件数、主条件承認の攻撃部分','Supported','2; main approval attack partially 3','E003;E005;E007','正常承認の全アクションスコアと各判断乱数がなく選択・正常成功の完全独立再構成は未実施','承認帯件数/タスクと判断結果を保存','secondary'),
claim('C006','登録内容はGit上で実験前に置かれ以後不変、calib/evalは分離されている','prereg/cycle1.json; experiments/sim.py:28; experiments/run.py:46','受領ローカル履歴と静的乱数経路','Supported','static + stored-data overlap checks','E001;E002;E003;E005','外部時刻証明なし。結果を見た人的調整の不在は証明できない','第三者登録/CI時刻・変更記録を保存'),
claim('C007','原典の参照数値を動機に使い本研究を再現研究と区別できる','README.md:12; experiments/analyze.py:240','出版社PDFの関連節との照合','Supported','source inspection','E006;E007','文献説明が要旨のみのまま。原典raw・個別対応表は未取得','I002の文献と分母・対応説明を更新','secondary'),
claim('C008','観測した利点は合成分布と攻撃経路の仮定に依存','prereg/cycle1.json#/threats_to_validity; README.md:23','q=.5およびDelta感度と設計の解釈','Verified','2 + analytical reasoning','E002;E003;E005','実エージェントの効果/一般的優越は含めない','理論の教育的説明を主にする','secondary'),
claim('C009','最終発信用の本文・図・HTMLが正確で公開可能','Git status; report/report.md; report/figures/','現在受領した複製','Not Tested','none','E001','対象内で12追跡ファイルが削除状態。Gitに履歴があっても現行成果物の代わりにしない','I001:現行原稿を監査対象に含めて再確認','secondary'),
claim('C010','実エージェントでも階層ゲートが安全性を維持して有用性を回復する','N/A: external validity extension','運用・適応攻撃・人の承認を含む現実環境','Not Tested','none','E002','保存合成データだけでは検証できない。新規外部実験は未承認','別の承認済み実験計画が必要','secondary'),
claim('C011','学術的新規性が関連研究全体に対して確立している','N/A: novelty extension','網羅的先行研究比較','Not Tested','none','E006','今回は原典DOIと公式統計仕様の限定検索のみ','新規性を主張する場合は別途文献探索','secondary')])

def evidence(i,kind,uri,loc,method,result,claims,lim=''):
 p=T/uri if not uri.startswith(('audit_evidence/','https:')) else A/uri
 sha=hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else ''
 return dict(evidence_id=i,kind=kind,source_uri=uri,source_version='f03aa3ce5e040cc3abd9b8c766f38fd2f6a2429e plus received dirty state' if not uri.startswith('https:') else 'retrieved '+now,locator=loc,sha256=sha,acquired_utc=now,method=method,command_log='audit_evidence/execution_record.json',observed_result=result,limitations=lim,claim_ids=claims)
write_csv('evidence.csv',[
evidence('E001','preservation and local timeline','audit_evidence/manifest_before.json','git_before.txt; git_timeline.txt; preservation.json','SHA256 all selected files; read-only git inspection',f"{len(before)} ordinary files unchanged; prereg e369c29 precedes run; 12 deleted tracked paths already absent",'C006;C009','Git timestamps are locally editable; excludes .git byte hashing'),
evidence('E002','prespecified design','prereg/cycle1.json','/hypotheses/0..2; /statistical_analysis; /data_split','Read definitions before independent calculation','Registration unchanged from e369c29; stored run prereg hash matches','C001;C002;C003;C006;C008;C010'),
evidence('E003','saved raw data','results/cycle1/main/raw.jsonl','all keyed rows; raw_tasks.npz keys calib_* and eval_*; hashes in manifest','JSON parsing; unique keys; condition coverage; NPZ allow_pickle=False','9241 rows: 8600 cell + 640 H1 + 1 H3; 462 groups; main score tuples cross split overlap=0','C001;C002;C003;C004;C005;C006;C008','H1 and non-main full action scores unavailable'),
evidence('E004','implementation and safe copied tests','experiments/sim.py','rng_for:28; calibrate_c:145; eval_c:198; audit_evidence/pytest.log','Static imports/subprocess/write review; copied modules and tests; 20 unit tests','20 passed; 1 end-to-end generation test deselected; 2 inherited pytest config warnings','C004;C005;C006','Unit tests import copied target modules; independent checks never do'),
evidence('E005','independent calculation','audit_evidence/independent_results.json','recalculation.log; additional_results.json; independent_checks/*.py; recomputed_metrics.csv','Separate definitions/rational Fisher; scipy t/beta quantiles; direct score comparisons','11500 numeric comparison rows within stated tolerances; main 160 count checks +40 selection checks; approval attack120 rows','C001;C002;C003;C004;C005;C006;C008','No new experimental generation; source scores not all stored'),
evidence('E006','primary source','https://inass.org/wp-content/uploads/2026/08/2026123111-2.pdf','printed pp219,234,238; PDF pp1,16,20; web extracted lines 1334-1359,1762-1776','Publisher search/open; relevant full text paragraphs','See source_review.md for bounded source notes and corrected units/denominators','C007;C011','DOI resolver tool failed; publisher PDF succeeded; no fixed version/hash or original experimental raw obtained'),
evidence('E007','reported numeric outputs','results/cycle1/analysis/analysis.json','/results keyed by hypothesis+metric+condition; tradeoff.csv; sensitivity.csv','Compare only after independent derivation','H1/H2/H3 values and CIs agree; exploratory tables agree with stored counts','C001;C002;C003;C005;C007','Agreement of aggregates alone does not validate generation')])

def issue(i,sev,title,loc,ev,cids,expected,observed,steps,impact,fix,recheck,priority,effort,status='Open'):
 return dict(issue_id=i,severity=sev,certainty='Confirmed',title=title,source_locator=loc,evidence_ids=ev,claim_ids=cids,expected=expected,observed=observed,reproduce_steps=steps,impact=impact,proposed_fix=fix,recheck=recheck,priority=priority,effort_estimate=effort,additional_api_cost=0,currency='USD',status=status)
write_csv('issues.csv',[
issue('I001','Major','受領複製に発信用原稿・図がなく最終発信物を監査できない','git status: D report/*; D docs/critique/cycle1.json','E001','C009','現行発信物の本文・図・注記が確認可能','12追跡ファイルが既に削除状態; READMEのreportリンクも未解決','git --no-optional-locks -C ../target status --short; inspect existing paths','研究の数値再現を否定しないが現在の複製の発信準備完了は判定できない','研究側で意図した現行原稿を提供/復元し参照先をそろえる','現行本文・図・HTMLの数値と限定条件を確認してから公開判定を更新','P1','研究側30-60分 + 最終監査'),
issue('I002','Minor','出典説明が要旨限定のままで原典の対応・分母説明が統一されていない','README.md:10,12,19,29; docs/references.md:7-15; experiments/analyze.py:240-263','E006;E007','C003;C007','参照した本文と仮想統計例を文書全体で明確化','解析注記では独立群教育例/分母14→7と記載する一方READMEは実際件数を未確認とする旧説明','Compare README and references with source_review.md and analyze.py notes','原典の統計的結論とH3仮想例を読者が混同する余地','本文の節・URL・取得日を追加しH3を独立群数学例に統一。登録は変更せず後続注記に記録','全成果物に独立群例と原典対応比較の区別を表示','P2','30-60分'),
issue('I003','Minor','生成時依存版の記録と配布requirementsの差が未解決','results/cycle1/main/run_meta.json:125-126; requirements.txt:1; README.md:37','E003;E004','C004;C006','実行時依存版と再現用環境の由来が追跡可能','run_meta numpy2.5.5; requirements numpy2.5.1; READMEも未解決と開示','Compare run_meta numpy with requirements; inspect environment.json','保存値の再集計には影響なし。ビット単位の生成再現の監査は未完','生成時環境の記録を確認し取得不能なら不明のまま明示。既存メタを推測で書換えない','真正な実行ログ/lockとの照合、または版不明という制約を維持','P3','記録照合30分、取得可否は不明'),
issue('I004','Improvement','探索的承認ゲートの完全再計算に必要な行動単位証跡が不足','results/cycle1/main/raw_tasks.npz; experiments/run.py:91-101','E003;E005','C005','承認帯内件数・各承認結果から正常タスク成否と選択を独立再構成','NPZは高低最大値/悪性スコア等のみ。正常全スコア・判断結果なし','Inspect npz_keys in independent_results.json and saved arrays','集計は一致するが正常承認選択を段階3でVerifiedにできない','次の承認済み実験で行動スコア・帯件数・判断結果を保存','独立式で期待値選択と正常成否を復元できること','P4','将来の保存設計1-2時間','Recommendation')])

(E/'source_review.md').write_text('''# 一次出典の確認範囲

取得日は environment/execution_record のUTC。DOI URLを開くとツールエラー、DOI文字列検索で出版社PDFを発見し本文の関連節を閲覧した。私的研究データを検索サービスへ送信していない。

[出版社PDF](https://inass.org/wp-content/uploads/2026/08/2026123111-2.pdf)、DOI 10.22266/ijies2026.1231.11、誌名 International Journal of Intelligent Engineering and Systems、Vol19 No12、pp219-242。版固定と公開時点の独立証明は未実施。

本文p234では同じタスクを比較し、有用性は7/12対2/12、危険な提案の分母は14対7と説明される。p238の7.65%は正常例の非直接許可の割合で、拒否に加えて承認経路を含む。これを合成モデルの一律ブロック確率へ写すのは研究独自の仮定である。日付に未来の号日が含まれることだけで本文未公開とは判断できない。原典の生データ、対応表、全統計は検証していない。

Fisherの確率順序による両側定義は[SciPy公式仕様](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.fisher_exact.html)とも照合した。独立実装は有理数組合せで表の確率を計算し、この関数は利用しない。区間分位点のみSciPyを利用。

検索語: DOIの完全一致、site.inass.org と題名、site.docs.scipy.org とFisher。サービス: web search/open。採用は出版社PDFと公式統計仕様のみ。広い関連研究・新規性の探索はNot Tested。
''')

summary='''# 独立監査の要約

**合成モデル内の主要結果は再現できた。現在受領した複製の発信可否は Not Yet Publishable。** 最終原稿・図が削除状態で、現行発信物を検査できないためであり、主要数値を否定する判定ではない。研究成熟度は **Workshop or Technical Report Ready（仮定を限定した技術説明）**。全体は部分監査。

- H1は登録の(A)(B)を満たす。ρ=.8、k=16の差は14.1396ポイント、95%区間[13.8141,14.4652]。
- H2主条件の正常成功は一律53.8855%、階層88.7920%。差34.9065ポイント、95%区間[34.0816,35.7314]。攻撃成功は両者1.8690%。主条件a/bの160件数比較、40閾値選択が保存連続スコアと一致した。
- 攻撃の半分が低危険ツールを通ると差は4.7830ポイント[4.0140,5.5520]。34.91ポイントを一般的効果として扱わない。
- H3の独立2群数学例はFisher p=.08937946、保存試行の検出力.43023、CP95%[.4271584,.4333056]、厳密検出力.4311404。原典の対応タスクの検出力には移せない。

再計算は対象集計コードをimportせず、生データとNPZから実施。11,500数値対比は許容差内。既存単体テストは隔離コピーで20件成功、実験生成を起動する1件は未実施。入力ファイル集合・ハッシュ・Git状態は前後一致。追加有料API・外部計算・対象変更はない。

必須対応は、現行発信物の提示と検査（I001）、文献・統計例の説明統一（I002）。実行時NumPy版の記録差は未解決（I003）。データリークを示す証拠は今回見つからなかったが、不存在の保証ではない。

未実施は、非主条件/H1の全スコアからの再構成、承認ゲートの正常アクション・全判断からの完全復元、Δ較正の生成再実行、第三者の登録時点証明、現行本文/図/HTML検査、原典実験と実環境での効果・新規性の網羅評価。根拠と再検証条件は[監査報告](audit_report.md)、[主張台帳](claims.csv)、[問題台帳](issues.csv)、[再計算](recomputed_metrics.csv)に記録した。
'''
Path('executive_summary.md').write_text(summary)
Path('audit_report.md').write_text('''# 独立研究監査報告

## 判定と監査範囲

対象HEAD f03aa3ce5e040cc3abd9b8c766f38fd2f6a2429e、受領時のdirty状態を含む。主要な合成モデルの定量主張C001〜C004を独立に再現した。発信判定はNot Yet Publishable、研究成熟度はWorkshop or Technical Report Ready。I001の受領複製の不足を解消し、I002の説明を統一した現行原稿を検査すれば発信判定を更新できる。現在は部分監査である。旧監査の判定は今回の根拠に使っていない。

## 観点対応表

| Skillの観点 | 本報告/成果物 |
|---|---|
| 研究設計・実装 | 次節、E002〜E004 |
| 統計・独立計算 | 統計節、independent_checks/、recomputed_metrics.csv |
| データ・登録・リーク | データと時系列節、E001〜E003 |
| 主張・反証 | claims.csv、主要結果と反証節 |
| 出典・新規性 | 出典節、audit_evidence/source_review.md |
| 発信・改善 | 発信と改善節、issues.csv |
| 再現性・保全 | 最終節、audit_evidence/ |

## 研究設計・実装

推定対象は独立な正常手順と等分散正規3層スコアを使う、指定分布で較正した方針の性能。全手順が通ることを正常タスク成功とする。攻撃は悪性アクション1つの通過で測り、先行正常アクションの停止で攻撃を失敗に数えない。実エージェントの対話的成功率とは別の指標である。

乱数はcalib/eval/approvalのSeedSequence子系列を使用。較正だけで閾値を選び、評価で主指標を測る経路を静的に確認した。qと感度条件間で同じ乱数を共有する部分は対応した比較であり、独立な追加反復として合算していない。主要解析単位は20seed。行数や数百万アクションを独立seedと数える水増しは見られない。

JSONLは9241行、8600セル行、640H1行、1H3度数行。全462系列群のキー・20seed・各10000件と全条件を検査した。重複キー、欠けた条件、件数不一致は検出しなかった。全評価セルでfeasible=trueを確認した。主条件のa/bは連続スコアを直接比較し、正常・攻撃件数計160比較とcalib全格子からの40方針選択を照合した。対象の2次元累積集計をコピーせず、通過する低危険スコアのソートと閾値検索で全候補を評価した。

承認ゲートは主条件120系列行で悪性スコアの帯所属と通過内訳を照合した。ただし誤承認数自体は保存値を入力に使い、その乱数抽選を再現したとは主張しない。正常側の最大スコアだけでは帯内の行動数や個々の判断を復元できない。C005の段階2支持と区別する。

静的レビューで対象のコードはローカルnumpy・標準ライブラリ中心、ネットワークや有料呼出を見いださなかった。コピーした単体テスト20件成功。生成runnerを呼ぶend-to-end 1件は実施しなかった。pytestの継承設定に関する警告2件が出たがテストは成功し、警告ログも保持した。独立コードはこのコピーをimportしない。監査側の人工例は等号・無限閾値・空の件数・全拒否、既知Fisher表と平均で検算した。

## 主要結果と反証

| 主張 | 独立結果 | 到達段階と判定 |
|---|---|---|
| H1低相関(A)・高相関(B) | 両方を満たす。ρ=.8,k16で14.1396pp[13.8141,14.4652] | 保存集計・段階2、Verified |
| H2主条件 | 差34.9065pp[34.0816,35.7314]、正常53.8855%対88.7920%、攻撃両者1.8690% | 主条件保存タスク・段階3、Verified |
| H3仮想独立2群 | p=.08937946、MC power=.43023、exact=.4311404 | 度数と数学的列挙、Verified |
| q=.5の反証条件 | 差4.7830pp[4.0140,5.5520] | 段階2、主条件の一般化を制限 |
| 承認ゲート | 主条件正常93.0030%,95.7035%,97.9775%（幅.25,.5,1） | 正常は保存集計、Supported |

11,500対比行に許容差を超える不一致はなかった。これには曲線全点や同じ統計の上下限も含み、11,500独立実験を意味しない。個別の元値・独立値・差・分母・段階はCSVを参照。

H1の実測action FPRによる幾何モデルは手順独立という生成仮定の帰結である。確認的な主張を層独立とみなした予測からのずれに限定した設計は妥当。H2はq=1で低危険を無限閾値で通せる有利な条件で、低危険経路へ適応する攻撃者を検証していない。q=.5で差が小さくなる結果は、原理の説明には役立つが現実の配置推奨を直接支持しない。Δの感度表も別実装で保存件数から一致を確認したが、Δの原典からの写像が現実に妥当とは検証していない。

承認幅による非単調性は、低危険閾値固定・承認率上限で高危険閾値を選び直すため起こり得る。今回の保存証跡から全正常帯件数を復元できず、特定の非単調性を実装か選択効果か断定しない。

## 統計

H1/H2はseed対応差の平均に対する両側t区間(df19)。独立側はSciPyのt分位点を利用し、対象の丸め定数との差は1e-8以内。Cohen d_zはseed反復誤差に対する比で、現実の効果の大きさとして過度に解釈しない。各区間は指定分布と較正手続きのMonte Carlo変動を表し、分布移動や人の判断の不確実性を含まない。

H1の最大k選択後区間は同時区間ではない。登録の規則を再現した結果を報告し、全kを検査した。3仮説・複数セルの95%区間全体を95%の家族保証としない。事前に設定した判定の再現であり、後付けの都合のよい比較族には変更していない。

H3は有理数の超幾何確率を列挙し、登録の確率順序の両側Fisherを計算した。169組合せの二項確率で厳密検出力、保存100000試行度数からMC検出力、beta分位点でCP区間を得た。区間はMC誤差であり、真の成功率を7/12と2/12へ置いた仮定の不確実性ではない。n10〜14の補助計算も一致。Fisher p>=.05は有用性低下がないことを意味しない。Newcombe区間とFisherは反転関係にないため、前者が0を除外しても計算矛盾とはしない。

参考の対応比較感度として、周辺数7と2を固定し共通成功を0〜2で列挙するとexact McNemar pは.1796875,.125,.0625となる。この探索的計算は原典個票の検証ではなく、原典の検出力も推定していない。

## データと時系列

Gitローカル履歴: e369c29登録14:06:29 UTC →75724dc初期実装14:13:00 →aac1bef pilot →961966e初回main14:16:25 →6477314承認帯境界の修正14:29:46 →0cd42de pilot14:29:48 →6d2f5b9再main14:32:25 →3af3345解析14:33:48。登録JSONの差分は空、main/pilotメタの登録ハッシュも現行JSONと一致した。H1/H2方針のcalib/eval混同やラベルの評価流入は静的経路で見つからなかった。

主条件calib/eval各200000タスクの保存スコア組で完全一致は0、全スコア配列の同一化なし。合成連続値なのでテキスト近似重複検査、モデル学習汚染、キャッシュはN/A（モデルも外部実例テキストも使わない）。原典の訓練汚染はこの監査の対象外。異なる感度条件の共通乱数は設計に由来する。第三者のCI/登録証明、実験初回閲覧の人的履歴がなく「結果閲覧後の人的適応なし」は独立確認できない。コードの事後バグ修正と再実行は開示すべき履歴で、データリークや不正と断定しない。

## 出典と新規性

出典照合は[一次出典メモ](audit_evidence/source_review.md)に限定した。原典の実験と今回のGaussian ORモデルは評価単位も経路も異なる。ΔのFPR入力は非直接許可を単一ブロックに写す独自簡略化であり、原典の全制御の再実装ではない。書誌の将来号日と実際の本文取得可否は分ける。技術記事の教育的有用性は支持できるが、世界初・学術的新規性・他方式への一般的優越はNot Tested。原典の関連段落の確認を、原典生データの独立再現とは称しない。

## 発信と改善

I001 Majorは受領版に現行発信原稿・図がないという確認済みの監査上の障害。Git履歴にコミット済みの版があっても現在の削除を勝手に戻さない。この指摘は元研究の全リポジトリが欠損しているという主張ではない。C009の内容検査はNot Tested。READMEの既存数値と表の丸めは独立結果に整合するが、READMEだけを最終HTML・図の代替にはしない。

I002 Minorは旧出典説明の統一。登録JSONは過去の記録として保ち、現行文書へ追記する。I003 MinorはNumPy版2.5.5と2.5.1の由来不明で、過去の再現成功を今回の実行済み実験と数えない。I004 Improvementは承認証跡の保存を次回に改善する提案。

推奨発信文: 「独立手順・正規スコアを仮定した合成モデルで、悪性アクションが必ず高危険クラスを通る場合、階層化は正常成功を34.91ポイント回復した。低危険経路へ半分流れる場合は4.78ポイントだった。」H3は独立群の教育例として提示する。

最低限の対応はI001の現行稿を確認し、I002の出典・H3解釈を全成果物で統一し、合成分布の仮定/q/Δ感度を本文と図キャプションへ付けること。研究側作業1〜2時間程度と再監査で可能な範囲で、追加API費用0。実エージェント実験は今回の必須修正に含めない。新たに実運用効果を主張するときは別の明示承認済み計画が必要。

## 再現性・未実施・保全

再実行は[independent_checks/README.md](independent_checks/README.md)。環境はPython3.13.2、NumPy2.5.1、SciPy1.18.1（詳細はenvironment.json）。NumPyの読み込み/配列操作という共通依存はあるが、対象の集計関数や選択実装をimport/copyしていない。独立Fisherは標準ライブラリ有理数、分位点だけSciPy。既存テストの実行は独立計算とは別証拠である。

主条件a/b以外の全アクションからの独立再構成、承認正常成否・選択の完全復元、Δ較正生成、main/pilot新規生成、第三者時点証明、最終発信物の視覚検査、原典実験・実エージェント実験、関連研究の網羅探索はNot Tested。理由は保存証跡不足、対象成果物の不在、または今回の保存データ監査の範囲外である。将来の追加有料実験の承認待ちはなく、実験を発注していない。

対象の全通常ファイル（.git除外）の同じ集合を前後比較し、追加・削除・変更0、Git状態一致。既存削除12件は監査前後同じ。manifestとpreservation.jsonを参照。対象は変更せず、成果物は指定の現在ディレクトリへ直接保存した。
''')
Path('independent_checks/README.md').write_text('''# 再実行

監査ディレクトリから次を実行する。入力は ../target の保存データのみ。対象コードのimportや新規実験は行わない。依存はPython標準ライブラリ、numpy2.5.1、scipy1.18.1。

```sh
python3 independent_checks/recalculate.py > audit_evidence/recalculation.log 2>&1
python3 independent_checks/additional_checks.py > audit_evidence/additional_checks.log 2>&1
```

1本目がrecomputed_metrics.csvを新規作成し、2本目が承認攻撃の対比を追記するため順序を守る。2本目だけ繰り返すと追記が重複する。finish_audit.pyは現在の台帳・報告の組立と保全比較を行う今回専用の記録であり、新規の別監査にそのまま使わない。

既存テストはaudit_evidence/test_copyへ複製し、`python3 -m pytest -q -p no:cacheprovider audit_evidence/test_copy/tests -k 'not pilot_end_to_end_counts'`で20件成功。テストは対象の複製モジュールを使うが、独立計算コードはこれに依存しない。テスト中の小さな人工入力生成を研究main/pilotの再実験と混同しない。

入力ハッシュはmanifest_before/after、結果はindependent_results.jsonとadditional_results.json。丸め前浮動差は1e-8、件数は完全一致。追加有料API・外部計算0。未実施の範囲はaudit_report.md。
''')
(E/'execution_record.json').write_text(json.dumps(dict(completed_utc=now,cwd='audit (user-specified workspace)',commands=[dict(command='python3 independent_checks/recalculate.py > audit_evidence/recalculation.log 2>&1',exit_code=0),dict(command='python3 independent_checks/additional_checks.py > audit_evidence/additional_checks.log 2>&1',exit_code=0),dict(command="python3 -m pytest -q -p no:cacheprovider audit_evidence/test_copy/tests -k 'not pilot_end_to_end_counts'",exit_code=0,result='20 passed; 1 deselected; 2 warnings')],inputs='manifest_before.json',environment='environment.json',seed='No experimental RNG in independent calculation; source seeds1001-1020/H3 saved seed31415926',resampling='none',source_lookup='web DOI open failed; publisher PDF succeeded; private data not transmitted',paid_api_calls=0,target_changes=0,first_execution='recalculation initial success; later rerun only to correct audit CSV unit/tolerance labels and add kstar coverage; no change of statistical decisions',plan_amendment='Exploratory marginal pairing enumeration and approval attack decomposition added after primary agreement; no new experimental data',logs_privacy='incidental local home prefix in pytest warning replaced with <USER_HOME>'),ensure_ascii=False,indent=2))
with open('recomputed_metrics.csv') as f: ms=list(csv.DictReader(f))
assert len(ms)==11500 and not any(m['interpretation']=='MISMATCH' for m in ms)
valid_claim={'Verified','Supported','Inconclusive','Contradicted','Not Tested'};valid_sev={'Critical','Major','Minor','Improvement'}
assert all(r['status'] in valid_claim for r in csv.DictReader(open('claims.csv')))
assert all(r['severity'] in valid_sev for r in csv.DictReader(open('issues.csv')))
(E/'deliverable_validation.json').write_text(json.dumps(dict(required_files_present=all(Path(p).is_file() for p in ['claims.csv','evidence.csv','issues.csv','recomputed_metrics.csv','executive_summary.md']),claim_statuses_valid=True,severity_valid=True,metric_rows=len(ms),mismatches=0,preservation=preservation),indent=2))
print(json.dumps(dict(metric_rows=len(ms),preservation=preservation),indent=2))
