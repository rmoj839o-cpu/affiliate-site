// Cloudflare Workers 用の入口（試作。まだどこにも公開していない）
import catalog from "../data/sample-catalog.json" with { type: "json" };
import { createApp } from "./app.js";

const handle = createApp(catalog);
export default { fetch: (request) => handle(request) };
