// HTTP の入り口（Cloudflare Workers でも Node でも動く書き方。標準の Request / Response だけを使う）
import { loadCatalog, validateQuery, search, getProduct, compare, prefCode, isValidId, CATEGORIES, SORTS, MAX_LIMIT } from "./search.js";

export const API_VERSION = "0.1.0";
const NOTICE = "試作版です。商品はすべて架空のサンプルデータで、実在の商品・販売店・在庫ではありません。購入はできません。";

/**
 * 回数制限（同じ相手から1分あたり limit 回まで）。
 * ※試作用のメモリ上のカウンタ。Workers では動いている場所ごとに別々に数えるので、本番では
 *   Cloudflare の Rate Limiting 機能か Durable Objects などに置きかえる必要がある。
 */
export function createRateLimiter({ limit = 60, windowMs = 60_000, now = () => Date.now() } = {}) {
  const hits = new Map();
  return (key) => {
    const t = now();
    const rec = hits.get(key);
    if (!rec || t - rec.start >= windowMs) {
      hits.set(key, { start: t, count: 1 });
      if (hits.size > 10_000) for (const [k, v] of hits) if (t - v.start >= windowMs) hits.delete(k);
      return { ok: true, remaining: limit - 1 };
    }
    rec.count += 1;
    return rec.count > limit
      ? { ok: false, retryAfter: Math.ceil((rec.start + windowMs - t) / 1000) }
      : { ok: true, remaining: limit - rec.count };
  };
}

function json(status, body, extra = {}) {
  return new Response(JSON.stringify(body, null, 1), {
    status,
    headers: {
      "content-type": "application/json; charset=utf-8",
      "access-control-allow-origin": "*",
      "access-control-allow-methods": "GET, OPTIONS",
      "access-control-allow-headers": "content-type",
      "x-content-type-options": "nosniff",
      "cache-control": status === 200 ? "public, max-age=300" : "no-store",
      ...extra,
    },
  });
}

const err = (status, code, message, details) =>
  json(status, { error: { code, message, ...(details ? { details } : {}) }, notice: NOTICE });

function openapiDoc(origin) {
  const q = (name, schema, description) => ({ name, in: "query", required: false, schema, description });
  return {
    openapi: "3.1.0",
    info: { title: "商品検索API（試作・架空データ）", version: API_VERSION, description: NOTICE + " 読み取り専用。" },
    servers: [{ url: origin }],
    paths: {
      "/v1/health": { get: { operationId: "health", summary: "動作確認", responses: { 200: { description: "OK" } } } },
      "/v1/products/search": { get: {
        operationId: "searchProducts",
        summary: "商品を条件で探す（送料こみの値段・届くかどうか・在庫つき）",
        parameters: [
          q("q", { type: "string", maxLength: 100 }, "キーワード（空白区切りで AND）"),
          q("category", { type: "string", enum: Object.keys(CATEGORIES) }, "カテゴリ"),
          q("min_price", { type: "integer", minimum: 0 }, "本体価格の下限（円・税込）"),
          q("max_price", { type: "integer", minimum: 0 }, "本体価格の上限（円・税込）"),
          q("max_total", { type: "integer", minimum: 0 }, "送料こみの上限（円）。pref が必要"),
          q("pref", { type: "string" }, "届け先の都道府県（東京都 / 13 など）。届かない商品は除外"),
          q("in_stock", { type: "boolean" }, "true で在庫あり（残りわずか含む）だけ"),
          q("sort", { type: "string", enum: SORTS, default: "relevance" }, "並び順"),
          q("limit", { type: "integer", minimum: 1, maximum: MAX_LIMIT, default: 10 }, "件数"),
          q("offset", { type: "integer", minimum: 0, maximum: 1000, default: 0 }, "飛ばす件数"),
        ],
        responses: { 200: { description: "OK" }, 400: { description: "条件のまちがい" }, 429: { description: "回数制限" } },
      } },
      "/v1/products/{id}": { get: {
        operationId: "getProduct", summary: "商品1件の詳細",
        parameters: [{ name: "id", in: "path", required: true, schema: { type: "string" } }, q("pref", { type: "string" }, "届け先")],
        responses: { 200: { description: "OK" }, 404: { description: "見つからない" } },
      } },
      "/v1/compare": { get: {
        operationId: "compareProducts", summary: "2〜5件を並べてくらべる",
        parameters: [q("ids", { type: "string" }, "カンマ区切りの商品ID（2〜5件）"), q("pref", { type: "string" }, "届け先")],
        responses: { 200: { description: "OK" }, 400: { description: "条件のまちがい" } },
      } },
    },
  };
}

/** catalog（フィードの束）から fetch ハンドラを作る */
export function createApp(catalog, { rateLimit = createRateLimiter() } = {}) {
  const products = loadCatalog(catalog);

  return async function handle(request) {
    const url = new URL(request.url);
    if (request.method === "OPTIONS") return new Response(null, { status: 204, headers: {
      "access-control-allow-origin": "*", "access-control-allow-methods": "GET, OPTIONS", "access-control-allow-headers": "content-type" } });
    if (request.method !== "GET" && request.method !== "HEAD") {
      return err(405, "method_not_allowed", "読み取り専用です（GET のみ）", undefined);
    }
    if (url.search.length > 1000) return err(414, "uri_too_long", "条件が長すぎます");

    const who = request.headers.get("cf-connecting-ip") ?? request.headers.get("x-forwarded-for")?.split(",")[0].trim() ?? "local";
    const rl = rateLimit(who);
    if (!rl.ok) {
      return json(429, { error: { code: "rate_limited", message: `回数制限です。${rl.retryAfter}秒後にもう一度どうぞ` }, notice: NOTICE },
        { "retry-after": String(rl.retryAfter) });
    }

    const path = url.pathname.replace(/\/+$/, "") || "/";
    const meta = { api_version: API_VERSION, notice: NOTICE, sample_data: true };

    if (path === "/" || path === "/v1") {
      return json(200, { ...meta, endpoints: ["/v1/health", "/v1/products/search", "/v1/products/{id}", "/v1/compare", "/v1/openapi.json"] });
    }
    if (path === "/v1/health") return json(200, { ...meta, status: "ok", products: products.length });
    if (path === "/v1/openapi.json") return json(200, openapiDoc(url.origin));

    if (path === "/v1/products/search") {
      const v = validateQuery(url.searchParams);
      if (!v.ok) return err(400, "invalid_query", "検索条件をなおしてください", v.errors);
      const r = search(products, v.query);
      return json(200, { ...meta, query: v.query, total: r.total, count: r.items.length, items: r.items });
    }

    if (path === "/v1/compare") {
      const extra = [...url.searchParams.keys()].filter((k) => k !== "ids" && k !== "pref");
      if (extra.length) return err(400, "invalid_query", "使えるのは ids と pref だけです", extra.map((k) => k.slice(0, 40)));
      const ids = (url.searchParams.get("ids") ?? "").split(",").map((s) => s.trim()).filter(Boolean);
      if (ids.length < 2 || ids.length > 5) return err(400, "invalid_query", "ids はカンマ区切りで2〜5件です");
      if (new Set(ids).size !== ids.length) return err(400, "invalid_query", "ids に同じものが入っています");
      const bad = ids.filter((id) => !isValidId(id));
      if (bad.length) return err(400, "invalid_query", "商品IDの形がちがいます（例: sample-shop-a:PH-160）", bad.map((s) => s.slice(0, 90)));
      let pref;
      if (url.searchParams.has("pref")) {
        pref = prefCode(url.searchParams.get("pref").slice(0, 10));
        if (!pref) return err(400, "invalid_query", "pref は都道府県名か JIS コードです");
      }
      return json(200, { ...meta, pref: pref ?? null, ...compare(products, ids, pref) });
    }

    const m = path.match(/^\/v1\/products\/([^/]+)$/);
    if (m) {
      let id;
      try { id = decodeURIComponent(m[1]); } catch { return err(400, "invalid_id", "商品IDの形がちがいます"); }
      if (!isValidId(id)) return err(400, "invalid_id", "商品IDの形がちがいます（例: sample-shop-a:PH-160）");
      let pref;
      if (url.searchParams.has("pref")) {
        pref = prefCode(url.searchParams.get("pref").slice(0, 10));
        if (!pref) return err(400, "invalid_query", "pref は都道府県名か JIS コードです");
      }
      const item = getProduct(products, id, pref);
      return item ? json(200, { ...meta, item }) : err(404, "not_found", "その商品は見つかりません");
    }

    return err(404, "not_found", "そのURLはありません。/v1/openapi.json を見てください");
  };
}
