# LINE内カード（Flexメッセージの下書き）

- 対象：ガイド G-C01・G-C02・G-C03・G-S01・G-S03・G-C04（中身は ../conf/line_post_content.tsv の「中身」から作る）。
- 呼び出し：診断結果カード（R-C01 など）のボタンをポストバックにし、押されたらKUZENでこのカードを返す（URLには飛ばさない）。
- 形式：LINE Messaging API の Flexメッセージ（bubble：見出し＋本文。※の注記は小さく灰色）。画像は任意（入れるなら hero に足す）。
- 中身を直したら、line_post_content.tsv を直してからこのJSONを作り直す（手でJSONだけを直さない）。
