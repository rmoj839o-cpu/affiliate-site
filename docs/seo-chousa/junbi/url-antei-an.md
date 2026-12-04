# 条件別ページのURLを安定させる場合の最小限の改修案（**案だけ。実施していない**）

> 2026-12-04 作成。調査結果は [url-state.md](url-state.md)。**実施は管理人の許可を得てから。** 検索順位との関係は Search Console のデータが届くまで未確定なので、「直せば戻る」とは言えない。

## 前提（Google の公式説明。2026-12-04 取得）

- 4xx（404 など）：「Google doesn't index URLs that return a 4xx status code, and URLs that are already indexed and return a 4xx status code are removed from the index.」「The 4xx status codes, except 429, have no effect on crawl rate.」（https://developers.google.com/crawling/docs/troubleshooting/http-status-codes ）
- 0秒の meta refresh：「Google Search interprets instant meta refresh redirects as permanent redirects.」。リダイレクトの種類の表では、301・308 と並んで「meta refresh (0 seconds)」が「Permanent」に入っている（https://developers.google.com/search/docs/crawling-indexing/301-redirects ）
- noindex：「When Googlebot crawls that page and extracts the tag or header, Google will drop that page entirely from Google Search results」（https://developers.google.com/search/docs/crawling-indexing/block-indexing ）

→ **ないページが404を返すのは正常な動き。404 があることだけで、サイト全体の評価が下がるとは判断しない。** 気になるのは「同じURLが、通常・簡易（移動）・404 のあいだを何度も行き来する」こと（Google から見ると、同じURLの答えが作り直しのたびに変わる）。

## 案（小さい順）

| 案 | 中身 | 変わること | 作業量の目安 | リスク・注意 |
|---|---|---|---|---|
| **1** | 条件別ページを作れなかったとき（商品が5件未満・楽天APIの取得に失敗）も、404 にせず**簡易ページ**（noindex＋canonical＋0秒で移動）にする | 一度できた条件別URLは、ずっと200で、元のランキングへ移動するようになる。記事の固定リンク3つも404にならない | `autosite/build.py` の数行（作らなかった理由に関係なく `skipped` に入れる）| 存在しない条件に「移動」させるので、Google がソフト404と見ることはありうる（noindex なので検索には出ない）。**404 のままでも間違いではない** |
| **2** | 検索に残す3ページ（`build.keep_subpages`）は、商品が5件未満でも**ページを作り続ける**（件数が少ない旨を表示）| 検索の対象のページが、作り直しで突然404になることを防ぐ | `build.py` の数行＋表示の1行 | 商品が少ないページが検索に出る |
| **3** | 楽天APIの取得に失敗したときは、**前回の判定**（作った／簡易）をそのまま使う | 一時的な通信の失敗で状態が変わらなくなる | `data/ranking.json` に記録済みの前回の条件別ページの一覧を読んで使う。十数行 | 前回の商品のまま表示すると価格が古くなるので、「判定だけ前回」にするか検討が要る |
| **4** | 条件別ページの**判定は1日1回**（毎日の自動更新）だけにし、記事の公開や燃料ページの更新による作り直しでは、その日の判定を使い回す | 1日に何度も状態が変わることがなくなる | 3 と同じ仕組みに、「今日の判定があれば使う」を足す。数十行 | 1日の中で商品が変わっても、条件別ページの有無は翌日まで変わらない |
| 5 | 記事・コラムの固定リンク3つを、元のランキングへのリンクに変える | 404・移動へのリンクがなくなる | 記事3本の文章の修正 | **記事の修正なので、今回の方針（記事を変えない）では保留** |

## 管理人の決定（2026-12-04）

- 改修は Search Console の実データを確認してから判断する。**案4を有力候補として保留**。今は何も実施しない。
- 季節もののページの扱いは [kisetsu-hoshin.md](kisetsu-hoshin.md)。

## 調査担当のおすすめ（データが届いてから決める）

- まず **案2**（検索の対象のページを404にしない）。ただし、ログからの再現（10/20〜12/4）では、検索に残している3ページが通常でなくなったことは**一度もない**（[url-state.md](url-state.md) の4.）。なので「予防」の位置づけで、急ぎではない。
- 次に **案1**（404 にしない）か **案4**（判定を1日1回）。どちらを選ぶかは、Search Console の「インデックス登録」で条件別ページが何の理由に入っているか（⑤b）を見てから。
- 記事の固定リンク3つ（案5）のリンク先も、同じ期間は一度も簡易・404になっていない。今のところ急ぎではない。
- 状態が変わった回の多くは main への push による作り直しで起きている（[url-state.md](url-state.md) の6.）。回数を減らすなら **案4** がいちばん効く。
- 1月から季節外で休みになるおせち・年越しそばのページは、意図どおりの404（[url-state.md](url-state.md) の7.）。この案の対象には入れていない。
- どの案も、**noindex の設定・ページの削除・URLの変更は含まない**。
