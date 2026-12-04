// 手元で試すための小さなサーバー（127.0.0.1 だけで待ち受け。外からはつながらない）
//   node src/local-server.js  →  http://127.0.0.1:8787/v1/products/search?q=パネルヒーター
import { createServer } from "node:http";
import worker from "./worker.js";

const port = Number(process.env.PORT ?? 8787);
createServer(async (req, res) => {
  const response = await worker.fetch(new Request(`http://127.0.0.1:${port}${req.url}`, { method: req.method, headers: req.headers }));
  res.writeHead(response.status, Object.fromEntries(response.headers));
  res.end(req.method === "HEAD" ? undefined : Buffer.from(await response.arrayBuffer()));
}).listen(port, "127.0.0.1", () => console.log(`http://127.0.0.1:${port}/v1/health`));
