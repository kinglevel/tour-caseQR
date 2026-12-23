import { python, setup, run } from "./setup.mjs";
import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";

setup();
for (const file of [
  "app/public/main.js",
  "app/public/scanner.js",
  "app/decode.mjs",
  "app/public/viewer.js",
  "app/server.mjs",
  "app/browser.mjs",
  "app/discovery.mjs",
  "app/gate.mjs",
])
  run(process.execPath, ["--check", file]);
const digest = createHash("sha256")
  .update(readFileSync("SPEC.md"))
  .digest("hex");
if (digest !== readFileSync("app/spec.sha256", "utf8").trim())
  throw Error(
    "SPEC.md changed. Review the codec, fixtures and showroom before updating app/spec.sha256. See CONTRIBUTING.md.",
  );
const digest2 = createHash("sha256")
  .update(readFileSync("SPEC-v2.md"))
  .digest("hex");
if (digest2 !== readFileSync("app/spec-v2.sha256", "utf8").trim())
  throw Error(
    "SPEC-v2.md changed. Review the codec, fixtures and showroom before updating app/spec-v2.sha256. See CONTRIBUTING.md.",
  );
run(process.execPath, ["app/security.mjs"]);
run(process.execPath, ["tests/check_privacy.mjs"]);
run(python, ["-B", "-m", "unittest"]);
run(process.execPath, ["tests/check_vectors.mjs"]);
run(python, ["-B", "optical/check.py"]);
run(python, ["-B", "-m", "tools.recognition"]);
run(python, ["-B", "app/check_labels.py"]);
run(process.execPath, ["app/check-model.mjs"]);
console.log("CaseQR v1 and v2 conformance checks passed.");
