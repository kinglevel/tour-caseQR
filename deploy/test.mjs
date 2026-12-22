import { createServer } from "node:http";
import { readFileSync } from "node:fs";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { extname } from "node:path";
const policy = readFileSync("deploy/Caddyfile", "utf8").match(
  /Content-Security-Policy "(.+)"/,
)[1];
const types = {
  ".js": "text/javascript",
  ".html": "text/html",
  ".css": "text/css",
  ".wasm": "application/wasm",
  ".png": "image/png",
  ".woff2": "font/woff2",
  ".json": "application/json",
};
const invalid = [];
const server = createServer((req, res) => {
  const path = req.url === "/" ? "/index.html" : req.url;
  if (
    req.method === "GET" &&
    /^\/[\w./-]+$/.test(path) &&
    !path.includes("..")
  ) {
    try {
      const file = readFileSync(".site-dist" + path);
      res.setHeader(
        "Content-Type",
        types[extname(path)] || "application/octet-stream",
      );
      res.setHeader("Content-Security-Policy", policy);
      return res.end(file);
    } catch {}
  }
  invalid.push(req.method + " " + path);
  res.writeHead(404).end();
});
server.listen(0, "127.0.0.1");
await once(server, "listening");
const child = spawn(process.execPath, ["app/browser.mjs"], {
  stdio: "inherit",
  env: { ...process.env, CASEQR_SITE_PORT: String(server.address().port) },
});
const [code] = await once(child, "exit");
server.close();
if (invalid.length) throw Error(invalid.join(", "));
process.exitCode = code ?? 1;
