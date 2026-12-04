# 商品検索API（試作・架空データ）

AI向け商品仲介の第2段階の試作。**未公開**・**読み取り専用**・**商品はすべて架空**。
楽天・Amazon のデータは使っていない（今後も再配信しない）。

## 手元で動かす（Node 20 以上・追加インストール不要）

    cd worker
    npm test                      # テスト
    node src/local-server.js      # http://127.0.0.1:8787 （自分のPCの中だけ）

## エンドポイント

| URL | 内容 |
|---|---|
| `GET /v1/products/search` | 条件で探す：`q` `category` `min_price` `max_price` `max_total` `pref` `in_stock` `sort` `limit`(≦20) `offset` |
| `GET /v1/products/{id}` | 1件の詳細（`pref` で送料計算） |
| `GET /v1/compare?ids=a,b` | 2〜5件をくらべる（送料こみ最安を表示） |
| `GET /v1/openapi.json` | 説明書（OpenAPI 3.1） |
| `GET /v1/health` | 動作確認 |

例：`/v1/products/search?q=パネルヒーター&pref=東京都&in_stock=true&max_total=6000&sort=total_asc`

## ファイル

- `src/search.js` … 検索・送料計算・入力チェック（純粋な関数）
- `src/app.js` … HTTP（GETのみ・CORS・回数制限・エラー）
- `src/worker.js` … Cloudflare Workers の入口（**まだデプロイしていない**）
- `data/sample-catalog.json` … 架空の3店舗・9商品
- `schema/product-feed.schema.json` … 将来、販売店から許諾を得たデータを受け取る形

## 本番にする前に必要なこと

- 回数制限はメモリ上の簡易版 → Cloudflare の Rate Limiting などに置きかえ
- 公開・アカウント作成・独自ドメイン設定は管理人の許可をとってから
- 実データは販売店の利用許諾（`license.status = "licensed"`）があるものだけ
