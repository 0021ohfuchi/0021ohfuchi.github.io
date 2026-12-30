# 旅さき診断

10個の質問から、予算別に観光地やテーマパークをすすめる診断ページ。 https://0021ohfuchi.github.io/tabisaki/

- `index.html` 画面、質問、定番の146か所(`S`)、写真の出典(`C`)
- `discover.js` (直したら index.html の `?v=` の数字も上げる) 日本語版Wikipediaから「発見」の場所を探す処理。`JP`/`WD` の並びはシェア用リンクに使うので変えない(増やすときは `WD` の最後に足す)
- 質問は1〜3問目が `Q`、4・5問目が `WIDE` で共通、6問目からは `ask()` がそれまでの答えを見て選ぶ。シェア用リンクは選んだ番号だけを持つので、質問や選択肢の順番は変えない(変えるときはリンクの先頭の文字も新しくする)
- `img/` 定番の写真。番号は `S` の並び順と同じ。Wikimedia Commons の写真を切り抜いたもので、撮影者とライセンスは `C` とページ下部に記載
- `og.jpg` SNSでリンクを貼ったときの画像

## 予約アフィリエイト

いまは出していない(`index.html` の `AD_ON` が `false`)。見た目は `https://0021ohfuchi.github.io/tabisaki/?ad=preview` で確かめられる。

1. NAINS AFFILIATE(旧バリューコマース)に登録し、サイトのURLを `https://0021ohfuchi.github.io/tabisaki/` を含む形で申請する
2. じゃらんnetとアソビュー！に提携を申し込む。LinkSwitch の自動提携は、使わないならオフにする
3. LinkSwitch の広告コードを、`index.html` の `<head>` にあるコメントと置きかえる。コードは書きかえない(規約で禁止)
4. `AD_ON` を `true` にして公開する
5. 診断結果の「広告」リンクにカーソルを合わせ、`dalr.valuecommerce.com` で始まるURLに変わるか確かめる。結果のリンクは後から描いているので、変わらないときは報酬が付かない。`AD_ON` を `false` に戻して方法を見直す

「広告」の表示、`#adnote` の説明、`privacy.html` の説明は消さない。写真の撮影者とライセンスの表示も残す。
