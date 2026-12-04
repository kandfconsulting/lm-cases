# lm-cases：案件データの置き場（社内専用）

ListeningMindの基本フロー（共通のプロセス1〜4と、その先の施策ごとの工程）の案件データを、案件ごとのフォルダに置く。kit（スクリプト）は別リポジトリ kandfconsulting/lm_kit の版のブランチ（release/v<版>）から取る。

## 1工程＝1会話
- 会話は工程ごとに分ける。開始の一文は、共通の工程は「【案件フォルダ名】プロセスN を開始」（例：【lepeel-mametetsu】プロセス2 を開始）、施策ごとの工程は「【案件フォルダ名】<施策>・<段> を開始」（例：【lepeel-mametetsu】検索広告・前段 を開始）。
- プロセス4から先は施策ごとに分かれ、順番はない。連番を振らず施策名で呼ぶ。始めるときは、その工程の必須の入力があるかを確かめ、なければ止めて伝える。あると使える入力（他の施策の出力）があれば反映する。
- リポジトリは、会話の始めは読むだけ（add_repo の access＝read）でつなぐ。pushする直前に access＝push でつなぎ直す（そこで許可を求められたら、ユーザーに許可を頼む）。
- 会話を始めたら、`cases/<案件>/進捗.md` と、その工程の入力ファイルだけを読む。前の会話の要約や、他の工程のファイルは読まない。
- 工程の途中で区切るときも、終えるときも、出力と状態をpushし、進捗.md を更新する。最後に、次の会話で送る開始の一文を出す。

## 工程と入出力
| 工程 | スキル | 入力 | 出力（置き場所） |
|---|---|---|---|
| プロセス1 | lm-search-kw-database | LP、conf/ | p1/conf/・p1/st/・p1/基本データベース_*.xlsx |
| プロセス2 | lm-persona-cep → lm-common-brief | p1の基本DB | p2/ペルソナCEP_*.xlsx・p2/共通ブリーフ_*.xlsx |
| プロセス3 | lm-business-db（または lm-product-db）→ lm-usp-match | p1・p2の出力 | p3/事業者側DB_*.xlsx・p3/照合_*.xlsx |
| プロセス4 | lm-opportunity-map（工程06） | p2・p3の出力 | p4/conf/・p4/施策機会DB_*.xlsx |
| 戦略判断 | lm-strategy-judge（lm_kit の lmkit/strategy、2026.12.01j）：extract.py → assign.py → sheet.py。案件の文言は strategy/conf/（page_text・theme_text・weapons.tsv） | 必須：p2・p3・p4の出力。あると使う：指名・競合（p1）、外部データ | strategy/戦略判断シート_*.html・strategy/strategies_*.tsv（正本、最新の日付）・strategy/商品企画_*.tsv（商品企画に渡す条件。該当がなければ出ない）・strategy/decisions.md（判断ログ）・strategy/REPORT03_*.pptx |
| 検索広告・前段 | lm-sem-planner（前段） | 必須：p4の施策機会DB・p1の基本DB・p3の照合。あると使う：他の施策の出力（LP施策など） | ch/sem/SEM前段_*.xlsx・ch/sem/conf/（仕様は lm_kit/docs/07_sem_前段_仕様.md） |
| LINE・前段 | lm-line-planner（前段。lm_kit の channel/line/line_pre.py、2026.11.30k 以降。手順は channel/line/docs/前段.md） | 必須：p4の施策機会DB・p3の照合・p2の共通ブリーフとペルソナCEP。あると使う：p3の事業者側DB（LP一覧）・strategy_channel | ch/line/LINE前段_*.xlsx・.json・遷移図_*.html（アーティファクト）・ch/line/conf/（line_rules・line_text・lp_pages、選択_*.tsv）（仕様は lm_kit/docs/07_line_前段_仕様.md） |
| LINE・後段 | lm-line-planner（後段。lm_kit の channel/line/line_post.py、2026.11.30l 以降。手順は channel/line/docs/後段.md） | 必須：ch/line/conf/選択_*.tsv と LINE前段の .json（同じ前段から。後段はこの2つと ch/line/conf/ だけを読む） | ch/line/LINE後段_*.xlsx（KUZENの設計シート）・ch/line/conf/line_post_*.tsv（Claudeが書く本文・診断・差し込み・遷移先）（仕様は lm_kit/docs/07_line_後段_仕様.md。シートの見本は references/LINE_KUZEN設計シート_見本_ラディール.xlsx） |
| LINE・遷移マップ | lm-line-planner（遷移マップ。lm_kit の channel/line/line_map.py、2026.11.30s 以降。手順は channel/line/docs/遷移マップ.md。後段とは別の会話） | 必須：ch/line/LINE後段_*.xlsx（これだけを読む。前段の .json・選択TSV・conf は読まない）。あると使う：前に図にした後段の xlsx（--prev で変更を表示） | ch/line/遷移マップ_*.html（アーティファクト。設計シートは直さない）（仕様は lm_kit/docs/07_line_遷移マップ_仕様.md） |
| 検索広告・後段（新規アカウント） | lm-sem-planner（後段） | 必須：ch/sem/SEM前段_*.xlsx | ch/sem/SEM後段_*.xlsx・ch/sem/upload/（仕様は lm_kit/docs/07_sem_後段_仕様.md） |

## 索引
- INDEX.md：案件ごとに、最新のペルソナCEPのペルソナ・CEP・選び方の名前（数値なし）と、工程の出力物（基本DB・ペルソナCEP・共通ブリーフ・事業者側DB・照合・施策機会DB・戦略判断・検索広告・LINE）の最新の版と、dictionary-jp・lp-captures の案件名の対応を並べる。main への push のたびに GitHub Actions が `tools/build_index.py` で作り直す（手で直さない）。
- 別の案件の出力物を参照するときは、INDEX.md で場所を確かめてから、そのファイルだけを読む。正本・状態は 進捗.md を見る。
- 新しい出力物の種類を足したら、`tools/build_index.py` の OUTPUTS に1行足す。

## フォルダ
```
cases/<案件>/
  進捗.md        済んだ工程・決めごと・出力ファイル・次の工程と開始の一文
  p1/ conf/ st/  基本DB（st/raw はLMの取得ファイル。作り直しに要るので消さない）
  p2/            ペルソナCEP・共通ブリーフ
  p3/            事業者側DB・照合
  p4/            施策機会DB
  strategy/      戦略判断（人が決める。判断シート・strategies_*.tsv・strategy_channel_*.tsv・decisions.md・REPORT 03）
    base/        ②抜き出し（extract.py が p1〜p4から作る。手で直さない）
    conf/        案件の文言（page_text・theme_text・weapons.tsv。Claudeが書く。weapons・theme_text は「状態（案／確定）」、weapons は「消費者の言葉」も書く）
    add/         ③追加データ（types.tsv＝種類の台帳、<種類>_YYYYMMDD.tsv。追記だけ。消すときは 状態＝取消 の行を足す）
  ch/<施策>/     施策ごとの工程（例：ch/sem/＝検索広告）
templates/進捗.md  新しい案件の進捗の雛形
references/        参考事例（見本。案件の作業では読むだけ）
```
- 案件フォルダ名は英小文字とハイフン（例：lepeel-mametetsu）。ファイル名は日本語のままでよい。
- 出力は日付つきのファイル名で足していく。古い版は消さない（git の履歴でも追えるが、ファイル名で並べる）。
- ブランチは使わず main にpushする（1案件を同時に2つの会話で触らない）。
- 旧名：2026-11-29 より前の案件は、検索広告を p5/sem/（プロセス5・6）に置いている。フォルダは移さず、そのまま使う（進捗.md に書いてある）。

## 追加データ（strategy/add/）
- SNS・自社のオファー・価格・外部データ・言い方・ルールの上書きなど、あとから足すデータは既存のファイルを書き換えず、strategy/add/ に種類ごとの新しいファイルで足す。ルールは lm_kit/docs/戦略判断_仕様.md（2026.11.29g 以降）。
- 検査：`python3 -I lm_kit/lmkit/strategy/add.py check cases/<案件>`。判断シート・TSVを作るときは①〜③を重ねて読む。
- 07以降は、strategy_channel_*.tsv の自施策の行（判断を通して届く）と、台帳の「使う施策」に自施策がある追加データ（素材として直接届く。`add.py merge … --channel <施策>`）を読む。施策の工程は add に書き込まない。
- 事業者の事実（オファー・価格・保証）は add にまとめる。施策の設定（例：ch/sem/conf/business.tsv）と重なれば add を優先し、警告を出す。

## 扱い
- 非公開。クライアントのデータを含むので、lm_kit（パートナーと共有）には入れない。
- APIキー・パスワード・個人情報は置かない。
