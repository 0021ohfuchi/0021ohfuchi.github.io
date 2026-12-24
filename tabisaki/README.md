# 旅さき診断

10個の質問から、予算別に観光地をすすめる診断ページ。 https://0021ohfuchi.github.io/tabisaki/

- `index.html` 画面、質問、定番の107か所(`S`)、写真の出典(`C`)
- `discover.js` (直したら index.html の `?v=` の数字も上げる) 日本語版Wikipediaから「発見」の場所を探す処理。`JP`/`WD` の並びはシェア用リンクに使うので変えない(増やすときは `WD` の最後に足す)
- `img/` 定番の写真。番号は `S` の並び順と同じ。Wikimedia Commons の写真を切り抜いたもので、撮影者とライセンスは `C` とページ下部に記載
- `og.jpg` SNSでリンクを貼ったときの画像
