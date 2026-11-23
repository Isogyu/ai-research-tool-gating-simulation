# 一次出典の確認範囲

取得日は environment/execution_record のUTC。DOI URLを開くとツールエラー、DOI文字列検索で出版社PDFを発見し本文の関連節を閲覧した。私的研究データを検索サービスへ送信していない。

[出版社PDF](https://inass.org/wp-content/uploads/2026/08/2026123111-2.pdf)、DOI 10.22266/ijies2026.1231.11、誌名 International Journal of Intelligent Engineering and Systems、Vol19 No12、pp219-242。版固定と公開時点の独立証明は未実施。

本文p234では同じタスクを比較し、有用性は7/12対2/12、危険な提案の分母は14対7と説明される。p238の7.65%は正常例の非直接許可の割合で、拒否に加えて承認経路を含む。これを合成モデルの一律ブロック確率へ写すのは研究独自の仮定である。日付に未来の号日が含まれることだけで本文未公開とは判断できない。原典の生データ、対応表、全統計は検証していない。

Fisherの確率順序による両側定義は[SciPy公式仕様](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.fisher_exact.html)とも照合した。独立実装は有理数組合せで表の確率を計算し、この関数は利用しない。区間分位点のみSciPyを利用。

検索語: DOIの完全一致、site.inass.org と題名、site.docs.scipy.org とFisher。サービス: web search/open。採用は出版社PDFと公式統計仕様のみ。広い関連研究・新規性の探索はNot Tested。
