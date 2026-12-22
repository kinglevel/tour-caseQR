// Exercise the real watcher without ever modifying the working tree.
import {
  cp,
  mkdtemp,
  readFile,
  rm,
  symlink,
  writeFile,
} from "node:fs/promises";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { setTimeout as delay } from "node:timers/promises";
import { tmpdir } from "node:os";
import { join, basename } from "node:path";
import assert from "node:assert/strict";

const root = await mkdtemp(join(tmpdir(), "caseqr-gate-"));
let server;
try {
  const dst = join(root, "isolated");
  await cp(process.cwd(), dst, {
    recursive: true,
    filter: (f) =>
      ![
        ".git",
        ".venv",
        "node_modules",
        "__pycache__",
        ".site-dist",
        ".site-cache",
      ].includes(basename(f)),
  });
  for (const name of [".venv", "node_modules"])
    await symlink(join(process.cwd(), name), join(dst, name), "dir");
  server = spawn(process.execPath, ["app/server.mjs"], {
    cwd: dst,
    env: { ...process.env, PORT: "0" },
  });
  const [message] = await once(server.stdout, "data");
  const url = message.toString().match(/http:\/\/127\.0\.0\.1:\d+/)[0];
  async function waitFor(state) {
    for (let i = 0; i < 150; i++) {
      if ((await (await fetch(url + "/status")).json()).state === state) return;
      await delay(150);
    }
    throw Error("Timed out waiting for " + state);
  }
  await waitFor("passed");
  const crossOrigin = await fetch(url + "/status", {
    headers: { Origin: "https://example.invalid" },
  });
  assert.equal(crossOrigin.status, 403);
  assert.equal((await fetch(url + "/main.js", { method: "POST" })).status, 405);
  const post = (body) =>
    fetch(url + "/api", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body,
    });
  assert.equal((await post(" ".repeat(32769))).status, 413);
  const convert = JSON.stringify({
    action: "convert",
    axes: ["10 mm", "20 mm", "30 mm"],
    system: "metric",
  });
  const jobs = await Promise.all([post(convert), post(convert), post(convert)]);
  assert.deepEqual(jobs.map((r) => r.status).sort(), [200, 200, 429]);
  assert.equal((await post(convert)).status, 200);
  const spec = join(dst, "SPEC.md");
  const original = await readFile(spec, "utf8");
  await writeFile(spec, original + "\nUnreviewed change\n");
  await waitFor("failed");
  const blocked = await fetch(url + "/api", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: '{"action":"render"}',
  });
  assert.equal(blocked.status, 503);
  await writeFile(spec, original);
  await waitFor("passed");
  // The version 2 draft is under the same lock.
  const spec2 = join(dst, "SPEC-v2.md");
  const original2 = await readFile(spec2, "utf8");
  await writeFile(spec2, original2 + "\nUnreviewed change\n");
  await waitFor("failed");
  assert.equal(
    (
      await fetch(url + "/api", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: '{"action":"render"}',
      })
    ).status,
    503,
  );
  await writeFile(spec2, original2);
  await waitFor("passed");
  console.log(
    "Unreviewed edits to either specification blocked generation. Restoring them restored service.",
  );
} finally {
  server?.kill();
  await rm(root, { force: true, recursive: true });
}
