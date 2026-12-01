# W1-C 条件の属性表（波1）

- ブランチ：work/r2-w1c（lm_kit の main から）
- 範囲：共通（attrs.py・attrs_schema/）＋ 今ある列の作り手と読み手の切り替え（R1〜R5 にまたがるが、波1では W1-C だけがこれらを直す）
- 並行する作業票：W1-A・W1-B（触るファイルは重ならない）

## 目的
項目を1つ足すたびに、通り道の工程（プロセス3→4→戦略判断→検索広告→LINE）を全部直していた。条件・テーマの属性を案件フォルダの attrs/ の属性表で渡し、下流は ID で引く形にする。波1では**今ある列だけ**を属性表に載せ、出力を変えずに切り替える。

## 読むもの
- 契約.md の「1. 属性表」
- refs/直しの計画.md の「改訂2の進め方」
- lm_kit：usp_match/flow4.py・match.py、persona_cep/handoff.py、common_brief/brief.py、opportunity/opp.py、strategy/extract.py、channel/sem/sem_pre.py・sem_post.py、channel/line/line_pre.py（照合・ペルソナCEP・ブリーフの値をどこで読んでいるか）

## 作るもの
1. `lmkit/attrs.py`（契約どおり）と `lmkit/attrs_schema/R1.tsv`〜`R5.tsv`（波1の列だけ。R1＝theme の p2 の列、R2＝cond の p3 の列）
2. 作り手：
   - プロセス3：flow4.py の最後で `attrs/cond_p3_YYYYMMDD.tsv` を書く（案件フォルダは 照合ファイルの場所から求めるか、引数 `--case` を足す。手順書に書く）
   - プロセス2：handoff.py（または brief.py）で `attrs/theme_p2_YYYYMMDD.tsv` を書く
3. 読み手：プロセス4・戦略判断・検索広告・LINE のうち、照合の「基本フローの分類」「比較」やペルソナCEP・ブリーフから**条件・テーマの属性を引いている所**を、attrs があれば attrs.py から読む形にする。attrs がなければ今までどおり Excel から読む（既存案件のため）
4. 手順書：各工程の docs に「attrs/ を書く・読む」の1行

## 終わりの条件
- グラマラスパッツの写しで、attrs を作ってから下流を動かした出力が、今の main の出力と一致する（W1-A のスクリプトがまだなければ手で比べる。比べた方法を報告に書く）
- attrs を消すと今までどおり Excel から読んで同じ出力になる
- 同じ表・列を2つの工程が作るとエラーになる
- 報告 work_reports/W1-C.md に、切り替えた読み手の一覧（ファイル・関数・読んでいた列）と、切り替えなかった所と理由を書く（波2・3の作業者が読む）
