# 検索表示回数の減少（約170回/日 → 約8回/日）の原因調査

> 更新：2026-12-04（アップデートの時系列を Google 検索ステータスで確認して修正）。**調査と分析のみ。コード変更・記事削除・noindex変更・公開はしていない。原因は「未確定」。**
> Search Console は直接見られないため、①公開中のサイトの実測（2026-12-04、サイトマップの136URLを1秒1件で取得）、②git履歴とメモ、③Google公式資料 で確認できることを確認した。Search Console のデータが届いたら「6. 判定」を埋める。

---

## 1. 確認できた事実

### 1-1. 時系列

| 日付（日本時間）| 出来事 | 出典 |
|---|---|---|
| 10/17 | サイト公開（旧URL：`https://rmoj839o-cpu.github.io/affiliate-site/`）| git `483dbc8` |
| 10/20 | 各カテゴリに条件別ページ（〇〇円以下・人気順）を追加。商品ごとの紹介文はデータからの定型文（後述）| git `74cd510` |
| 10/23 | 独自ドメイン `hitorigurashi-kaden.net` へ移転。新ドメインの Search Console 確認タグを追加 | git `34eb008` `cef754d` |
| 10/27〜11/25 | 記事を1日1〜4本追加（12/4時点で記事70・体験コラム7）| git履歴 |
| **11/8ごろ** | **1日約170回表示・平均掲載順位14位前後** | メモ |
| 11/10 昼（日本時間）| 表示が少なかった。ただし**確定前のデータ**（メモ：「確定データは11/11時点で11/8まで」）| `notes/article-ideas.md` |
| **11/10 10:06〜11/24 6:03（米国太平洋時間）**<br>＝11/11 3:06〜11/24 23:03（日本時間）| **Google 11月コアアップデート** | Google 検索ステータス（下記）|
| 11/24 7:02（太平洋時間）| **12月コアアップデートの予告のみ**。「12月に公開予定」。12/4に確認した時点で、開始の記載はない | Google 検索ステータス（下記）|
| 10/28〜11/9 | ランキングを21 → 50カテゴリに増やす（条件別ページも増える）| git履歴（[junbi/jikeiretsu](junbi/jikeiretsu-1017-1204.md)）|
| 11/10 8:56 | 条件別ページのうち元のランキングとほぼ同じ7ページを noindex＋自動移動の簡易ページに | git `4da02ee` |
| 11/13 | 条件別ページを noindex にしてサイトマップから外す（1ページだけ残す）| git `599a567` |
| 11/18 | 説明文（meta description）を長くする | git `1bb0062` |
| 11/29 | 条件別ページ2つを検索に戻す | git `1942c58` |
| **12/1** | **24時間の表示約5回・平均掲載順位46.2** | メモ |

Google 検索ステータス（https://status.search.google.com/incidents.json 、2026-12-04 取得。時刻はUTCを換算）：
- November 2026 core update：開始 2026-11-10T18:06Z、終了 2026-11-24T14:03Z。"Released the November 2026 core update … The rollout may take up to 2 weeks to complete." ／ "The rollout was complete as of November 24, 2026."
- December 2026 core update：2026-11-24T15:02Z に "Preannounced the December 2026 core update … This update is scheduled to be released in December 2026." のみ（更新は1件。**開始日は未発表**。開始したと決めつけない）
- September 2026 spam update：9/24〜10/8（サイト公開の10/17より前）

**注意**：Search Console の日付は米国太平洋時間で集計される（Google のヘルプによる。今回ヘルプのページは読めていない）。日別データでは、11月コアアップデートは「11/10」から始まった形で見える。

### 1-2. ドメイン移転の技術面（2026-12-04 実測）

| 項目 | 結果 | 判定 |
|---|---|---|
| 旧URL → 新URL | `rmoj839o-cpu.github.io/affiliate-site/` → `https://hitorigurashi-kaden.net/` が **301** | ✅ |
| 旧URLの下の階層 | `/affiliate-site/guide/touyu-kakaku/` → `/guide/touyu-kakaku/` が **301**（パスが1対1で対応）| ✅ |
| 旧サイトマップ | `/affiliate-site/sitemap.xml` → 新サイトマップへ **301** | ✅ |
| 旧ドメインのルート | `https://rmoj839o-cpu.github.io/` は **404**（ユーザーサイトなし）| 参考 |
| www あり | `https://www.hitorigurashi-kaden.net/` → `https://hitorigurashi-kaden.net/` が **301** | ✅ |
| 末尾スラッシュなし | `/guide/touyu-kakaku` → `/guide/touyu-kakaku/` が **301** | ✅ |
| `/index.html` | 200（canonical が `/` を指すので問題になりにくい）| ⚪ |
| http → https | **未確認**（この作業環境の通信が http を通さない。GitHub の Settings → Pages の「Enforce HTTPS」で確認できる）| 未確認 |
| Google 側の引き継ぎ | 転送の設定が正しくても、**Google が評価を新URLへ移し終えたかは別の話**。Google が選んだ正規URL・インデックス登録の状況は、Search Console の URL 検査とインデックス登録レポートでしか分からない | 未確認 |
| Search Console のプロパティ | サイトの確認タグが**2つ**ある（10/23に新ドメイン用を追加）。もう1つは旧URL用だった可能性があり、**旧URLのプロパティが残っているかもしれない**（推測）。確認タグの方式なので、新ドメインは「URLプレフィックス」のプロパティと考えられる（推測）| 未確認 |
| canonical | 135ページすべてが自分自身の新URL（`https://hitorigurashi-kaden.net/…`）を指す | ✅ |
| meta robots | サイトマップのページに noindex なし | ✅ |
| sitemap.xml | 136URL。すべて `https://hitorigurashi-kaden.net/`。旧ドメイン・http は0件 | ✅ |
| 内部リンクの旧ドメイン | 135ページで `github.io` と `http://hitorigurashi` は0件 | ✅ |
| robots.txt | 全許可＋サイトマップの場所 | ✅ |
| Search Console のアドレス変更 | Google は「ドメインやサブドメインを変える場合は、旧サイトでアドレス変更を送る」と案内（下記）。旧サイトは `github.io` の**サブフォルダ**で、旧ドメインのルートは404。この形でアドレス変更ツールが使えるかは**未確認**（ツールのヘルプページを今回読めていない）| 未確認 |

Google公式（2026-12-04 取得、https://developers.google.com/search/docs/crawling-indexing/site-move-with-url-changes ）：
- "Expect temporary fluctuation in site ranking during the move."
- "for medium-sized websites, it can take a few weeks or more for Google to gradually start showing the new URLs instead of the old ones"
- "we recommend that you use HTTP permanent redirects if possible, such as 301 and 308."
- "If you're changing domain names or subdomains, submit a Change of Address in Search Console for the old site."

### 1-3. ページの構成（2026-12-04 実測）

| 種類 | サイトマップ上の数 | 本文の文字数（中央値）| 広告リンク数（中央値）|
|---|---|---|---|
| 1. 楽天APIの自動ランキング | 53（うち条件別3）| 約6,750 | 30 |
| 2. 通常の記事 | 70 | 約3,580 | 6 |
| 2b. 体験コラム | 7 | 約2,220 | 6 |
| 3. 灯油・ガソリン価格 | 2 | 約5,450 | 4 |
| 4. 電気代計算ツール | 1 | 約3,030 | 6 |
| その他（トップ・運営者情報・まとめ）| 3 | — | — |

- **noindex の条件別ページは61**（ランキングからリンクされているが、サイトマップ外）。11/13より前は、これらも検索の対象だった → 当時の検索対象は約200ページで、**そのうち約6割（ランキング約50＋条件別約64）が楽天の商品一覧ページ**だった（推定。正確な当時の数は Search Console の「ページ」で確認する）。

### 1-4. コンテンツの品質（実測）

| 調べたこと | 結果 |
|---|---|
| ランキングの商品ごとの紹介文 | **507件すべてが同じ定型文**（「詳細スペックは商品ページで要確認」「多くの購入者に支持されている定番を選びたい人」）。コード上もデータからの固定文（`autosite/writer.py` の `_write_from_data`、10/20から）|
| ランキングの商品名 | 楽天の出品タイトルをそのまま表示（例：「＼26-27年最新版♪／ パネルヒーター 足元ヒーター 折りたたみ…」）|
| ランキングの独自の情報 | ある：評価と件数の補正スコア、消費電力からの電気代の目安、価格の記録（最安値）、選び方、関連記事への案内、「実機での検証は行っていません」の明記 |
| 記事の独自の情報 | 公的資料・メーカーの数字の計算、灯油の週次データ、管理人の体験（コラム7本・「管理人が使っている機種」）|
| 本文の重複 | 本文の重なり（8文字単位の一致率）が0.25を超えるページの組は27組、最大0.35（おせちの2記事）。**ほぼ同じ内容のページは見つからなかった** |
| 似たテーマの記事 | 灯油（記事13本＋燃料ページ）、電気代（記事約25本）に集中。例：「灯油はどこで買うのが安い？18Lの全国平均」と「灯油18Lいくら？（燃料ページ）」、「電気毛布の電気代」と「電気毛布とこたつ」など。**順位を奪い合っているかは、検索語句とページの組み合わせのデータがないと判断できない** |
| テーマの広がり | 家電・暖房・防災のほか、みかん・年越しそば・おせち・冷凍弁当・ミニプロジェクター・低温調理器・キャンプ用薪ストーブ・地震や大雪のニュースなど |

Google公式の基準（2026-12-04 取得）：
- スパムに関するポリシー（https://developers.google.com/search/docs/essentials/spam-policies ）："Thin affiliation is the practice of publishing content with product affiliate links where the product descriptions and reviews are copied directly from the original merchant without any original content or added value." ／ "Not every site that participates in an affiliate program is a thin affiliate." ／ "Scaled content abuse is when many pages are generated for the primary purpose of manipulating search rankings and not helping users."
- 生成AIの使い方（https://developers.google.com/search/docs/fundamentals/using-gen-ai-content ）："using generative AI tools or other similar tools to generate many pages without adding value for users may violate Google's spam policy on scaled content abuse."
- 役に立つコンテンツ（https://developers.google.com/search/docs/fundamentals/creating-helpful-content ）："Originality: The extent to which the content offers unique, original information or perspectives that aren't already available on other websites."
- コアアップデート（https://developers.google.com/search/docs/appearance/core-updates ）："it could take several months for our systems to learn and confirm that the site as a whole is now producing helpful, reliable, people-first content" ／ "If it's been a few months and you still haven't seen any effect, that could mean waiting until the next core update."
- 検索の減少の調べ方（https://developers.google.com/search/docs/monitor-debug/debugging-search-traffic-drops ）："If you suspect a drop in traffic is due to an algorithmic update, it's important to understand that there might not be anything fundamentally wrong with your content." 手動による対策の確認、検索タイプ別の確認、季節性の確認を挙げている。

**評価（推測）**：自動生成そのものは問題とされていない。ただしランキングの「商品ごとの紹介文が全件同じ定型文」で「商品名は出品タイトルのまま」という部分は、"thin affiliation" の説明（独自の内容や付加価値のない商品紹介）に近い。ページ全体には電気代・価格の記録・選び方などの独自要素があるため、「thin affiliate に当たる」とは断定できない。

### 1-5. 「170回」と「8回」の数字の出どころ（2026-12-04 確認）

| 数字 | 記録 | 集計の条件 |
|---|---|---|
| 約170回/日（11/8ごろ）| `notes/article-ideas.md`（12/1の追記）に「11/8ごろは1日170回表示・14位前後」| **どの画面・どの期間の表示かは記録がない** |
| 約5回（12/1）| 同じメモに「24時間の検索：表示5回くらい・クリック0・平均順位46.2」| Search Console の「**24時間**」表示（確定前の新しいデータ）と考えられる |
| 約8回 | **メモにもgit履歴にも記録が見つからない** | 不明 |

- 170回は「1日あたり」、5回は「24時間の表示」で、**同じ集計単位とは確認できない**。確定前のデータは、確定後に数字が変わることがある。
- プロパティ：10/18（旧URLのとき）に確認タグを追加（git `e1f4252`）、10/23に新ドメイン用を追加（`cef754d`）。**旧URLのプロパティが作られていた可能性が高い**が、今も残っているか、170回がどちらのプロパティの数字かは未確認。
- → **比較には使わない。** 新ドメインのプロパティ・検索タイプ「ウェブ」・確定データの日別（最小版の2）で取り直す。

### 1-6. 11/13 の noindex 前の条件別ページ

- 11/13 のコミット（`599a567`）に「検索で表示されている single-microwave/under-15000 だけは残す」とある。当時の判断では、表示があった条件別ページは1つだけ。
- ただし表示回数は記録がないため、**寄与の大きさは未確認**（最小版の3で、10/17〜11/12の条件別ページの表示回数と、全体に占める割合を出す）。

---

## 2. 仮説と、根拠・反証

| # | 仮説 | 根拠 | 反証・弱いところ | 判定 |
|---|---|---|---|---|
| A | **ドメイン移転が原因** | 移転は大きな変更で、Google も順位のゆれを予告している | ①リダイレクト・canonical・サイトマップ・内部リンクは**すべて正しい**（実測）②旧URLでの公開は**6日間だけ**（10/17〜10/23）③表示のピーク（11/8）は**移転の16日後**で、移転の直後に下がったのではない | **可能性は低い**（未確定。旧プロパティのデータで確認）|
| B | **11月コアアップデートでサイト全体の評価が下がった** | 時期が重なる。平均順位が14位→46位と**サイト全体**で下がっている | 11/10昼（日本時間）に少なかったというメモは、開始（太平洋時間11/10 10:06）より前だが、**確定前のデータ**。減り始めが開始前だったかは未確認 | **有力だが未確定**（太平洋時間の日別データで確認）|
| C | **商品一覧ページが多く、独自の内容の少ない部分が評価を下げた**（Bと重なる）| 検索対象の約6割が楽天の商品一覧、商品ごとの紹介文507件が同一の定型文 | この状態は**10/20から変わっておらず**、170回/日のときも同じだった。評価の中身は Google が公表しない | **可能性あり・未確定**（ページ種類別の減り方で確認）|
| D | **新しいドメインの最初の時期だけ表示が多く、落ち着いた** | 移転から約2〜3週間でピーク | Google が公式に認めた現象ではない | **未確定**（推測の域を出ない）|
| E | **11/13の条件別ページ noindex** | 61ページが検索から外れた | 実施はコアアップデート開始より後。当時の判断では表示があったのは1ページ | **未確定**（条件別ページの以前の表示回数で確認）|
| F | **季節・需要の変化** | 秋から冬で検索語句が変わる | 順位が大きく下がったことは説明できない | **主因の可能性は低い** |
| G | **インデックス・クロールの問題** | 11/24に公開の失敗が1回 | 実測では技術的な問題は見つからない | **未確定**（インデックス登録とクロールの統計で確認）|
| H | **手動による対策** | — | 兆候なし | **未確定**（Search Console で確認）|
| I | **集計条件の違い**（プロパティ・検索タイプ・暫定データ）| 170回と8回はメモの数字で、条件がそろっているか不明 | — | **未確定**（同じ条件で取り直す）|

---

## 3. 必要な Search Console データと取得手順

→ [2026-12-gsc-shutoku-tejun.md](2026-12-gsc-shutoku-tejun.md)（2026-12-04 作成。初心者向けの手順）

---

## 4. 最優先で直すべき問題（案。**実施は許可を得てから**）

| 優先 | 問題 | 理由 | 直し方の案 |
|---|---|---|---|
| 1 | **ランキングの商品ごとの紹介文が全件同じ定型文** | 確認済みの事実で、Google の "thin affiliation" の説明に近い部分。減少との因果は未確定だが、どの仮説でも直して損はない | 定型文をやめ、商品ごとに確かな情報だけを出す（電気代の目安・価格の記録・レビュー件数）。分からないものは書かない |
| 2 | **データの取り直し** | 170回と8回の条件がそろっているか未確認 | 3. の手順で同じ条件のデータを取る |

## 5. 修正せず様子を見る項目

- **ドメイン移転まわり**：リダイレクト・canonical・サイトマップ・内部リンクは正しい。触らない（アドレス変更ツールが使えるかの確認だけ）
- **条件別ページの noindex**：データで以前の表示回数を見るまで、今のまま
- **説明文（11/18に変更）・タイトル**：変えたばかりなので、今は触らない
- **似たテーマの記事の統合**：検索語句とページの組み合わせのデータを見るまで、統合・削除・URL変更はしない
- **12月のコアアップデート**：始まったら終わるまで大きな変更は控える

## 6. 判定（データが届いてから記入）

| 比較 | 見ること | 結果 |
|---|---|---|
| 減少時期 | 日別で、いつから・どの速さで減ったか（11/10より前から下がっていたか）| 〔 〕|
| ページの種類別 | 4種類ごとの表示回数・順位の変化 | 〔 〕|
| 条件別ページ | 期間Aの `/〇〇/under-…/` `/〇〇/popular/` の表示回数の合計と、全体に占める割合 | 〔 〕|
| 検索語句別 | 減った語句の上位20、順位の変化、同じ語句で複数ページが出ていないか | 〔 〕|
| 国・デバイス | 日本以外・パソコンとスマホの変化 | 〔 〕|
| インデックス | 登録済みページ数の推移、未登録の理由 | 〔 〕|
| 旧プロパティ | github.io 側に表示があったか | 〔 〕|

## 7. 今後30日間の改善計画（案）

| 期間 | やること |
|---|---|
| 1週目 | **新しい記事の投稿は一時停止**（灯油・ガソリンの毎週の更新は続ける）。Search Console のデータを受け取り、6. の判定を埋める |
| 2週目 | 判定をもとに直す順番を決める。最有力は4.の1（ランキングの定型文）。**作業前に許可をもらう** |
| 3週目 | 許可を得た修正を実施。テーマから外れたページ・似たテーマの記事の扱いを、データに基づいて提案（削除・noindex・URL変更は許可制）|
| 4週目 | 修正後の変化を見る（すぐには変わらないのが普通。コアアップデートの影響なら次のアップデートまで戻らないこともある）。記事の再開の仕方を決める（体験や独自データのある記事を優先）|
