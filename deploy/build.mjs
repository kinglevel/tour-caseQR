import {
  mkdirSync,
  rmSync,
  readFileSync,
  writeFileSync,
  copyFileSync,
  existsSync,
} from "node:fs";
import { createHash } from "node:crypto";
import { dirname } from "node:path";
import { marked } from "marked";
import { python, run } from "../app/setup.mjs";
import { example, specs } from "../app/active.mjs";

const out = ".site-dist/";
const read = (file) => readFileSync(file, "utf8");
function copy(source, target) {
  mkdirSync(dirname(out + target), { recursive: true });
  copyFileSync(source, out + target);
}
rmSync(out, { recursive: true, force: true });
mkdirSync(out);
mkdirSync(".site-cache", { recursive: true });
run(python, ["deploy/package.py"]);
writeFileSync(
  out + "index.html",
  read("app/public/index.html")
    .replace("<html lang=", "<html data-static lang=")
    .replace(
      '<script defer src="/main.js"',
      '<script defer src="/client.js"></script>\n    <script defer src="/main.js"',
    ),
);
writeFileSync(
  out + "spec.json",
  JSON.stringify({
    html: specs.map((file) => marked.parse(read(file))).join("<hr>"),
  }),
);
for (const file of ["main.js", "style.css", "scanner.js", "image-check.js"])
  copy("app/public/" + file, file);
for (const file of ["viewer.js", "model.js"])
  writeFileSync(
    out + file,
    read("app/public/" + file).replace("../../node_modules/three/build/", "./"),
  );
for (const file of ["client.js", "worker.js"]) copy("deploy/web/" + file, file);
for (const file of ["vectors.json", "SPEC.md", "SPEC-v2.md", "llms.txt", "LICENSE"])
  copy(file, file);
copy(example, "example.png");
copy("node_modules/lucide/dist/umd/lucide.min.js", "icons.js");
copy(
  "node_modules/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2",
  "inter.woff2",
);
for (const file of ["three.module.js", "three.core.js"])
  copy("node_modules/three/build/" + file, file);
for (const pkg of [
  "three",
  "lucide",
  "@fontsource-variable/inter",
  "zxing-wasm",
])
  copy("node_modules/" + pkg + "/LICENSE", "licenses/" + pkg + ".txt");
for (const file of ["share.js", "reader/index.js"])
  copy("node_modules/zxing-wasm/dist/es/" + file, "zxing/" + file);
copy(
  "node_modules/zxing-wasm/dist/reader/zxing_reader.wasm",
  "zxing/zxing_reader.wasm",
);
const runtime = "node_modules/pyodide/";
for (const file of [
  "pyodide.js",
  "pyodide.asm.js",
  "pyodide.asm.wasm",
  "python_stdlib.zip",
  "pyodide-lock.json",
])
  copy(runtime + file, "runtime/" + file);
const lock = JSON.parse(read(runtime + "pyodide-lock.json"));
for (const pkg of ["numpy", "opencv-python"]) {
  const { file_name, sha256 } = lock.packages[pkg];
  const cache = ".site-cache/" + file_name;
  if (!existsSync(cache))
    run("curl", [
      "-fsS",
      "--retry",
      "3",
      "-o",
      cache,
      "https://cdn.jsdelivr.net/pyodide/v" +
        JSON.parse(read(runtime + "package.json")).version +
        "/full/" +
        file_name,
    ]);
  if (
    createHash("sha256").update(readFileSync(cache)).digest("hex") !== sha256
  ) {
    rmSync(cache);
    throw Error("Wheel integrity failure: " + pkg);
  }
  copy(cache, "runtime/" + file_name);
}
for (const name of ["pyodide", "python", "sources"])
  copy("deploy/licenses/" + name + ".txt", "licenses/" + name + ".txt");
