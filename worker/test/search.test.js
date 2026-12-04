import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { loadCatalog, validateQuery, search, shippingFee, prefCode, compare, getProduct } from "../src/search.js";
import { createApp, createRateLimiter } from "../src/app.js";

const catalog = JSON.parse(readFileSync(new URL("../data/sample-catalog.json", import.meta.url)));
const products = loadCatalog(catalog);
const q = (s) => validateQuery(new URLSearchParams(s));
const run = (s) => { const v = q(s); assert.ok(v.ok, JSON.stringify(v.errors)); return search(products, v.query); };

test("サンプルは全部架空（example.com・license=sample）", () => {
  assert.equal(products.length, 9);
  for (const p of products) {
    assert.match(p.url, /^https:\/\/example\.com\//);
    assert.equal(p.license.status, "sample");
  }
  const text = JSON.stringify(catalog);
  assert.ok(!/rakuten|amazon|affiliate|hb\.afl/i.test(text), "楽天・Amazon・アフィリエイトの文字が入っていない");
});

test("フィードの必須項目がそろっている", () => {
  for (const f of catalog.feeds) {
    for (const k of ["feed_version", "merchant", "license", "updated_at", "products"]) assert.ok(k in f, k);
    for (const p of f.products) {
      for (const k of ["sku", "name", "category", "price", "shipping", "ships_to", "stock", "url", "updated_at"]) assert.ok(k in p, `${p.sku} ${k}`);
      assert.ok(Number.isInteger(p.price) && p.price >= 0);
    }
  }
});

test("都道府県は名前でもコードでも", () => {
  assert.equal(prefCode("東京都"), "13");
  assert.equal(prefCode("東京"), "13");
  assert.equal(prefCode("１"), "01");
  assert.equal(prefCode("47"), "47");
  assert.equal(prefCode("48"), null);
  assert.equal(prefCode("ムー大陸"), null);
});

test("送料：送料無料ライン・地域別・届かない", () => {
  const a = products.find((p) => p.id === "sample-shop-a:PH-160");   // 4980円・5000円以上無料
  assert.equal(shippingFee(a, "13"), 660);
  assert.equal(shippingFee(a, "01"), 1320);
  const w = products.find((p) => p.id === "sample-shop-a:PH-200W");  // 6980円 → 無料
  assert.equal(shippingFee(w, "47"), 0);
  const b = products.find((p) => p.id === "sample-shop-b:B-PH01");   // 関東だけ
  assert.equal(shippingFee(b, "13"), 0);
  assert.equal(shippingFee(b, "27"), null);
});

test("キーワード検索（全角・半角ゆれも OK）", () => {
  const r = run("q=パネルヒーター");
  assert.equal(r.total, 4);
  assert.ok(r.items.every((i) => i.name.includes("パネルヒーター")));
  assert.equal(run("q=ﾊﾟﾈﾙﾋｰﾀｰ 200W").total, 1);
  assert.equal(run("q=存在しない言葉").total, 0);
});

test("条件の組み合わせ：大阪に届く・在庫あり・送料こみ6000円以下・安い順", () => {
  const r = run("category=desk-panel-heater&pref=大阪府&in_stock=true&max_total=6000&sort=total_asc");
  assert.deepEqual(r.items.map((i) => i.id), ["sample-shop-a:PH-160"]);  // 4980+660=5640。B は大阪に届かない
  assert.equal(r.items[0].total_price, 5640);
  assert.equal(r.items[0].ships_to_pref, true);
});

test("在庫：in_stock=true は品切れ・予約を除く", () => {
  const ids = run("category=small-ceramic-heater&in_stock=true").items.map((i) => i.id);
  assert.deepEqual(ids, []);
  assert.equal(run("category=small-ceramic-heater&in_stock=false").total, 2);
});

test("並び順と件数", () => {
  const r = run("sort=price_asc&limit=3");
  assert.equal(r.total, 9);
  assert.deepEqual(r.items.map((i) => i.price), [2980, 2980, 3480]);
  assert.equal(run("sort=price_desc&limit=1").items[0].price, 6980);
  assert.equal(run("sort=price_asc&limit=3&offset=8").items.length, 1);
});

test("入力チェック：まちがった条件ははっきり断る", () => {
  for (const bad of ["limit=0", "limit=21", "limit=abc", "min_price=-1", "max_price=1e9", "min_price=5000&max_price=100",
    "category=pc", "sort=random", "in_stock=yes", "pref=ムー大陸", "max_total=5000", "sort=total_asc", "foo=1",
    "q=" + "あ".repeat(101), "q=a&q=b"]) {
    const v = q(bad);
    assert.equal(v.ok, false, bad);
    assert.ok(v.errors.length > 0, bad);
  }
});

test("わからない値はでっちあげない（スペック空・送料不明は null）", () => {
  const b = getProduct(products, "sample-shop-b:B-PH01");
  assert.deepEqual(b.specs, {});
  const noFee = { ...products[0], shipping: {} };
  assert.equal(shippingFee(noFee, "13"), null);
});

test("比較：送料こみで一番安いもの", () => {
  const r = compare(products, ["sample-shop-a:PH-160", "sample-shop-c:C-PH-TALL", "sample-shop-x:NOPE"], "01");
  assert.equal(r.items.length, 2);
  assert.deepEqual(r.missing, ["sample-shop-x:NOPE"]);
  assert.equal(r.cheapest_total_id, "sample-shop-a:PH-160"); // 4980+1320=6300 < 5980+1540=7520
});

// ---- HTTP ----
const app = createApp(catalog);
const get = async (path, init) => {
  const res = await app(new Request("https://api.example.test" + path, init));
  return { res, body: res.status === 204 ? null : await res.json() };
};

test("HTTP: 検索は200・架空データの注意書きつき・CORS", async () => {
  const { res, body } = await get("/v1/products/search?q=" + encodeURIComponent("電気毛布") + "&pref=13");
  assert.equal(res.status, 200);
  assert.equal(res.headers.get("access-control-allow-origin"), "*");
  assert.equal(body.sample_data, true);
  assert.match(body.notice, /架空/);
  assert.ok(body.items.length >= 1);
});

test("HTTP: 400/404/405", async () => {
  assert.equal((await get("/v1/products/search?limit=999")).res.status, 400);
  assert.equal((await get("/v1/products/sample-shop-a:NOPE")).res.status, 404);
  assert.equal((await get("/v1/products/..%2F..%2Fetc")).res.status, 400);
  assert.equal((await get("/v1/nothing")).res.status, 404);
  assert.equal((await get("/v1/products/search", { method: "POST", body: "x" })).res.status, 405);
  assert.equal((await get("/v1/compare?ids=sample-shop-a:PH-160")).res.status, 400);
});

test("HTTP: 詳細・比較・OpenAPI", async () => {
  const d = await get("/v1/products/" + encodeURIComponent("sample-shop-a:PH-160") + "?pref=沖縄");
  assert.equal(d.res.status, 200);
  assert.equal(d.body.item.shipping_fee, 1650);
  const c = await get("/v1/compare?ids=sample-shop-a:PH-160,sample-shop-b:B-PH01&pref=13");
  assert.equal(c.body.cheapest_total_id, "sample-shop-b:B-PH01");
  const o = await get("/v1/openapi.json");
  assert.equal(o.body.openapi, "3.1.0");
  assert.ok(o.body.paths["/v1/products/search"]);
});

test("回数制限：61回目は429", async () => {
  let t = 0;
  const app2 = createApp(catalog, { rateLimit: createRateLimiter({ limit: 60, now: () => t }) });
  const call = () => app2(new Request("https://x.test/v1/health", { headers: { "cf-connecting-ip": "203.0.113.1" } }));
  for (let i = 0; i < 60; i++) assert.equal((await call()).status, 200);
  const r = await call();
  assert.equal(r.status, 429);
  assert.ok(Number(r.headers.get("retry-after")) > 0);
  t += 60_000;
  assert.equal((await call()).status, 200);
});
