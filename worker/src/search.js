// 商品検索の中身（純粋な関数だけ。ネットワークや外部サービスは使わない）
// データは「販売店ごとのフィード」(schema/product-feed.schema.json) を前提にしている。
// いまは架空のサンプルだけ。将来、販売店から利用許諾を得たフィードに差し替える。

export const PREFS = ["北海道", "青森県", "岩手県", "宮城県", "秋田県", "山形県", "福島県", "茨城県", "栃木県", "群馬県",
  "埼玉県", "千葉県", "東京都", "神奈川県", "新潟県", "富山県", "石川県", "福井県", "山梨県", "長野県", "岐阜県",
  "静岡県", "愛知県", "三重県", "滋賀県", "京都府", "大阪府", "兵庫県", "奈良県", "和歌山県", "鳥取県", "島根県",
  "岡山県", "広島県", "山口県", "徳島県", "香川県", "愛媛県", "高知県", "福岡県", "佐賀県", "長崎県", "熊本県",
  "大分県", "宮崎県", "鹿児島県", "沖縄県"];

export const CATEGORIES = {
  "desk-panel-heater": "デスク下パネルヒーター",
  "electric-blanket": "電気毛布・ひざ掛け",
  "small-ceramic-heater": "小型セラミックヒーター",
  "kiru-moufu": "着る毛布",
};

export const STOCK = ["in_stock", "low_stock", "out_of_stock", "preorder", "unknown"];
export const SORTS = ["relevance", "price_asc", "price_desc", "total_asc", "delivery_asc"];
const ALLOWED = new Set(["q", "category", "min_price", "max_price", "max_total", "pref", "in_stock", "sort", "limit", "offset"]);
const MAX_YEN = 10_000_000;
export const MAX_LIMIT = 20;

const norm = (s) => String(s ?? "").normalize("NFKC").toLowerCase();

/** 都道府県の指定（"13" / "13" / "東京都" / "東京"）を JIS コード "13" にする。だめなら null */
export function prefCode(v) {
  const s = String(v).normalize("NFKC").trim();
  if (/^\d{1,2}$/.test(s)) {
    const n = Number(s);
    return n >= 1 && n <= 47 ? String(n).padStart(2, "0") : null;
  }
  const i = PREFS.findIndex((p) => p === s || p.replace(/[都道府県]$/, "") === s);
  return i >= 0 ? String(i + 1).padStart(2, "0") : null;
}

/** フィードの束を、検索しやすい1列の商品リストにする */
export function loadCatalog(catalog) {
  const out = [];
  for (const feed of catalog.feeds ?? []) {
    for (const p of feed.products ?? []) {
      out.push({ ...p, id: `${feed.merchant.id}:${p.sku}`, merchant: feed.merchant, license: feed.license });
    }
  }
  return out;
}

function intParam(params, name, min, max, errors) {
  if (!params.has(name)) return undefined;
  const raw = params.get(name).trim();
  if (!/^\d{1,9}$/.test(raw)) { errors.push(`${name} は ${min}〜${max} の整数で指定してください`); return undefined; }
  const n = Number(raw);
  if (n < min || n > max) { errors.push(`${name} は ${min}〜${max} の範囲で指定してください`); return undefined; }
  return n;
}

/** URLSearchParams を調べて、検索条件にする。{ ok, query } か { ok:false, errors } */
export function validateQuery(params) {
  const errors = [];
  for (const k of new Set(params.keys())) {
    if (!ALLOWED.has(k)) errors.push(`知らないパラメータです: ${k.slice(0, 40)}`);
    else if (params.getAll(k).length > 1) errors.push(`${k} は1回だけ指定してください`);
  }
  const q = {};
  if (params.has("q")) {
    const s = params.get("q").normalize("NFKC").trim();
    if (s.length > 100) errors.push("q は100文字以内にしてください");
    else if (s) q.q = s;
  }
  if (params.has("category")) {
    const c = params.get("category");
    if (!(c in CATEGORIES)) errors.push(`category は次のどれかです: ${Object.keys(CATEGORIES).join(", ")}`);
    else q.category = c;
  }
  q.min_price = intParam(params, "min_price", 0, MAX_YEN, errors);
  q.max_price = intParam(params, "max_price", 0, MAX_YEN, errors);
  q.max_total = intParam(params, "max_total", 0, MAX_YEN, errors);
  if (q.min_price !== undefined && q.max_price !== undefined && q.min_price > q.max_price) {
    errors.push("min_price が max_price より大きくなっています");
  }
  if (params.has("pref")) {
    const code = prefCode(params.get("pref").slice(0, 10));
    if (!code) errors.push("pref は都道府県名（例: 東京都）か JIS コード（01〜47）で指定してください");
    else q.pref = code;
  }
  if (q.max_total !== undefined && !q.pref && !params.has("pref")) {
    errors.push("max_total（送料こみの上限）を使うときは pref（届け先の都道府県）も指定してください");
  }
  if (params.has("in_stock")) {
    const v = params.get("in_stock");
    if (v !== "true" && v !== "false") errors.push("in_stock は true か false です");
    else q.in_stock = v === "true";
  }
  q.sort = params.get("sort") ?? "relevance";
  if (!SORTS.includes(q.sort)) errors.push(`sort は次のどれかです: ${SORTS.join(", ")}`);
  if (q.sort === "total_asc" && !params.has("pref")) errors.push("sort=total_asc は pref も指定してください");
  q.limit = intParam(params, "limit", 1, MAX_LIMIT, errors) ?? 10;
  q.offset = intParam(params, "offset", 0, 1000, errors) ?? 0;
  for (const k of Object.keys(q)) if (q[k] === undefined) delete q[k];
  return errors.length ? { ok: false, errors } : { ok: true, query: q };
}

/** その都道府県に届くか */
export function shipsTo(p, pref) {
  return p.ships_to === "ALL" || (Array.isArray(p.ships_to) && p.ships_to.includes(pref));
}

/** 送料（円）。届け先が分からないときは基本の送料、届かないときは null */
export function shippingFee(p, pref) {
  if (pref && !shipsTo(p, pref)) return null;
  const s = p.shipping ?? {};
  if (typeof s.free_over === "number" && p.price >= s.free_over) return 0;
  const regional = pref ? s.regional_fees?.[pref] : undefined;
  const fee = typeof regional === "number" ? regional : s.fee;
  return typeof fee === "number" ? fee : null;
}

const isInStock = (p) => p.stock?.status === "in_stock" || p.stock?.status === "low_stock";

function score(p, terms) {
  if (!terms.length) return 0;
  const name = norm(p.name);
  const hay = [name, norm(p.brand), norm(CATEGORIES[p.category]), norm(p.merchant?.name)].join(" ");
  if (!terms.every((t) => hay.includes(t))) return -1;
  return terms.reduce((s, t) => s + (name.includes(t) ? 2 : 1), 0);
}

/** 外に出す形（AIが読みやすいように、送料こみの値段や届くかどうかも付ける） */
export function present(p, pref) {
  const ship = shippingFee(p, pref);
  return {
    id: p.id,
    name: p.name,
    category: p.category,
    category_name: CATEGORIES[p.category] ?? null,
    brand: p.brand ?? null,
    price: p.price,
    currency: "JPY",
    tax_included: true,
    shipping_fee: ship,
    total_price: ship === null ? null : p.price + ship,
    ships_to_pref: pref ? shipsTo(p, pref) : null,
    stock_status: STOCK.includes(p.stock?.status) ? p.stock.status : "unknown",
    stock_quantity: typeof p.stock?.quantity === "number" ? p.stock.quantity : null,
    delivery_days: p.delivery_days ?? null,
    specs: p.specs ?? {},
    merchant: { id: p.merchant.id, name: p.merchant.name },
    url: p.url,
    updated_at: p.updated_at,
    data_license: p.license?.status ?? "unknown",
  };
}

/** 検索する。query は validateQuery を通したもの */
export function search(products, query) {
  const terms = query.q ? norm(query.q).split(/\s+/).filter(Boolean) : [];
  const pref = query.pref;
  let hits = [];
  for (const p of products) {
    const s = score(p, terms);
    if (s < 0) continue;
    if (query.category && p.category !== query.category) continue;
    if (query.min_price !== undefined && p.price < query.min_price) continue;
    if (query.max_price !== undefined && p.price > query.max_price) continue;
    if (query.in_stock === true && !isInStock(p)) continue;
    if (query.in_stock === false && isInStock(p)) continue;
    if (pref && !shipsTo(p, pref)) continue;
    const item = present(p, pref);
    if (query.max_total !== undefined && (item.total_price === null || item.total_price > query.max_total)) continue;
    hits.push({ item, s });
  }
  const by = {
    relevance: (a, b) => b.s - a.s || a.item.price - b.item.price,
    price_asc: (a, b) => a.item.price - b.item.price,
    price_desc: (a, b) => b.item.price - a.item.price,
    total_asc: (a, b) => (a.item.total_price ?? Infinity) - (b.item.total_price ?? Infinity),
    delivery_asc: (a, b) => (a.item.delivery_days?.max ?? Infinity) - (b.item.delivery_days?.max ?? Infinity),
  }[query.sort ?? "relevance"];
  hits.sort((a, b) => by(a, b) || a.item.id.localeCompare(b.item.id));
  const total = hits.length;
  hits = hits.slice(query.offset ?? 0, (query.offset ?? 0) + (query.limit ?? 10));
  return { total, items: hits.map((h) => h.item) };
}

const ID_RE = /^[a-z0-9-]{1,40}:[A-Za-z0-9-]{1,40}$/;
export const isValidId = (id) => ID_RE.test(id);

export function getProduct(products, id, pref) {
  if (!isValidId(id)) return null;
  const p = products.find((x) => x.id === id);
  return p ? present(p, pref) : null;
}

/** 2〜5件をくらべる。見つからない id は missing に入れる */
export function compare(products, ids, pref) {
  const items = [], missing = [];
  for (const id of ids) {
    const it = getProduct(products, id, pref);
    if (it) items.push(it); else missing.push(id);
  }
  const priced = items.filter((i) => i.total_price !== null);
  const cheapest = priced.length ? priced.reduce((a, b) => (b.total_price < a.total_price ? b : a)).id : null;
  return { items, missing, cheapest_total_id: cheapest };
}
