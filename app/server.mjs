import { createServer } from "node:http";
import { readFileSync, watch } from "node:fs";
import { execFile } from "node:child_process";
import { marked } from "marked";
import { python } from "./setup.mjs";

const port = Number(process.env.PORT || 4173);
const files = {
  "/": ["app/public/index.html", "text/html"],
  "/example.png": ["examples/trunk.png", "image/png"],
  "/image-check.js": ["app/public/image-check.js", "text/javascript"],
  "/scanner.js": ["app/public/scanner.js", "text/javascript"],
  "/style.css": ["app/public/style.css", "text/css"],
  "/main.js": ["app/public/main.js", "text/javascript"],
  "/icons.js": [
    "node_modules/lucide/dist/umd/lucide.min.js",
    "text/javascript",
  ],
  "/inter.woff2": [
    "node_modules/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2",
    "font/woff2",
  ],
  "/vectors.json": ["vectors.json", "application/json"],
};
for (const path of ["model.js", "viewer.js"])
  files["/" + path] = ["app/public/" + path, "text/javascript"];
for (const file of ["three.module.js", "three.core.js"]) {
  const path = "node_modules/three/build/" + file;
  files["/" + path] = [path, "text/javascript"];
}
const cache = new Map();
let revision = 0,
  checking = false,
  timer;
let status = { state: "checking" };
function verify() {
  if (checking) return;
  checking = true;
  const started = revision;
  const proc = execFile(process.execPath, ["app/test.mjs"], (err, out, log) => {
    checking = false;
    if (revision !== started) return verify();
    status = {
      state: err ? "failed" : "passed",
      checked: new Date(),
      revision,
    };
    if (err) console.error(log);
    else console.log(out, log);
  });
  proc.on("error", console.error);
}
watch(".", { recursive: true }, (_, path) => {
  if (
    !path ||
    /(^|\/)(\.|node_modules|__pycache__)/.test(path) ||
    !/\.(py|mjs|js|json|html|css|sha256|txt|svg|png)$|^SPEC(-v2)?\.md$/.test(path)
  )
    return;
  revision++;
  status = { state: "checking", revision };
  cache.clear();
  clearTimeout(timer);
  timer = setTimeout(verify, 300);
});
verify();
let activeScans = 0,
  activeGenerators = 0;
function generate(body, scan = false) {
  return new Promise((resolve, reject) => {
    const child = execFile(
      python,
      scan ? ["-B", "app/decode.py", "-", "--json"] : ["-B", "app/labels.py"],
      { maxBuffer: 8000000, timeout: 30000 },
      (error, text) => {
        if (error && !(scan && error.code === 1 && text)) return reject(error);
        try {
          resolve(JSON.parse(text));
        } catch (e) {
          reject(e);
        }
      },
    );
    child.stdin.on("error", reject);
    child.stdin.end(scan ? body : JSON.stringify(body));
  });
}
const server = createServer(async (req, res) => {
  res.setHeader("Referrer-Policy", "no-referrer");
  res.setHeader(
    "Permissions-Policy",
    "camera=(self), microphone=(), geolocation=()",
  );
  res.setHeader("Cross-Origin-Resource-Policy", "same-origin");
  res.setHeader("Cache-Control", "no-store");
  res.setHeader("X-Content-Type-Options", "nosniff");
  res.setHeader(
    "Content-Security-Policy",
    "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'none'",
  );
  function json(data, code = 200) {
    res.writeHead(code, { "Content-Type": "application/json; charset=utf-8" });
    res.end(JSON.stringify(data));
  }
  try {
    const host = req.headers.host;
    if (
      !["localhost", "127.0.0.1"].includes(host?.split(":")[0]) ||
      (req.headers.origin && req.headers.origin !== "http://" + host)
    )
      return json({ error: "Local requests only" }, 403);
    const path = req.url.split("?")[0];
    if (
      path !== "/api" &&
      path !== "/decode" &&
      !["GET", "HEAD"].includes(req.method)
    )
      return json({ error: "Method not allowed" }, 405);
    if (Object.hasOwn(files, path)) {
      const [file, type] = files[path];
      res.setHeader("Content-Type", type);
      return res.end(readFileSync(file));
    }
    if (path === "/decode" && req.method === "POST") {
      if (status.state !== "passed")
        return json({ error: "Waiting for passing checks" }, 503);
      if (
        !["image/jpeg", "image/png", "image/webp"].includes(
          req.headers["content-type"],
        )
      )
        return json({ error: "Use PNG, JPEG or WebP." }, 415);
      if (activeScans >= 2)
        return json({ error: "Scanner busy. Try again shortly." }, 429);
      const current = revision;
      activeScans++;
      try {
        const chunks = [];
        let size = 0;
        for await (const part of req) {
          size += part.length;
          if (size > 16 * 1024 * 1024)
            return json({ error: "Image exceeds 16 MiB." }, 413);
          chunks.push(part);
        }
        const output = await generate(Buffer.concat(chunks), true);
        if (current !== revision || status.state !== "passed")
          return json({ error: "Source changed. Try again." }, 503);
        return json(output, output.error ? 422 : 200);
      } catch {
        return json(
          { error: "Scan could not finish. Try a smaller crop." },
          422,
        );
      } finally {
        activeScans--;
      }
    }
    if (path === "/status") return json(status);
    if (path === "/spec")
      return json({
        html:
          marked.parse(readFileSync("SPEC.md", "utf8")) +
          "<hr>" +
          marked.parse(readFileSync("SPEC-v2.md", "utf8")),
      });
    if (
      path !== "/api" ||
      req.method !== "POST" ||
      req.headers["content-type"] !== "application/json"
    )
      return json({ error: "Not found" }, 404);
    let raw = "";
    req.setEncoding("utf8");
    for await (const part of req) {
      raw += part;
      if (raw.length > 32768) return json({ error: "Input too large" }, 413);
    }
    const body = JSON.parse(raw);
    const allowed = ["catalog", "showroom", "faces", "render", "convert"];
    if (!allowed.includes(body?.action))
      return json({ error: "Invalid action" }, 400);
    if (status.state !== "passed")
      return json({ error: "Waiting for passing checks" }, 503);
    const current = revision;
    const key = body.action;
    let task = cache.get(key);
    if (!task) {
      if (activeGenerators >= 2)
        return json({ error: "Generator busy. Try again shortly." }, 429);
      activeGenerators++;
      task = generate(body).finally(() => {
        activeGenerators--;
      });
      if (!["render", "convert"].includes(key)) {
        cache.set(key, task);
        task.catch(() => {
          if (cache.get(key) === task) cache.delete(key);
        });
      }
    }
    const response = await task;
    if (current !== revision)
      return json({ error: "Source changed. Rechecking." }, 503);
    json(response, response.error ? 422 : 200);
  } catch (error) {
    if (error instanceof SyntaxError)
      return json({ error: "Invalid JSON" }, 400);
    console.error("Request failed", error.code || error.name);
    json({ error: "Generation failed. See the app terminal." }, 500);
  }
});
server.requestTimeout = 30000;
server.headersTimeout = 10000;
server.listen(port, "127.0.0.1", () =>
  console.log("CaseQR listening at http://127.0.0.1:" + server.address().port),
);
