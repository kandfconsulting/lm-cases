# LINE内カード（Flexメッセージの下書き）

line_post.py build が line_post_content.tsv の「中身」から作る（ページIDのない遷移先コンテンツ）。手でJSONだけを直さず、tsv を直して build し直す。

- 呼び出し：このカードを遷移先にするメッセージのボタンをポストバックにし、押されたらKUZENでこのカードを返す（URLには飛ばさない）。
- 形式：LINE Messaging API の Flexメッセージ（bubble：見出し＝コンテンツ名、本文＝中身の1行ごと。「※」で始まる注記は小さく灰色）。画像は任意（入れるなら hero に足す）。
- altText は見出しと同じ。KUZENにそのまま読み込めないときは、見出しと本文を画面で組む。
