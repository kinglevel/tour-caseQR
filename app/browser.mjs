import { discoveryImage } from "./discovery.mjs";
import { chromium } from "playwright-core";
import { spawn, spawnSync } from "node:child_process";
import { readFile } from "node:fs/promises";
import { once } from "node:events";
import assert from "node:assert/strict";
import { setTimeout as sleep } from "node:timers/promises";

const port = Number(process.env.CASEQR_SITE_PORT);
const server = port
  ? null
  : spawn(process.execPath, ["app/server.mjs"], {
      env: { ...process.env, PORT: "0" },
      stdio: ["ignore", "pipe", "inherit"],
    });
let browser;
try {
  const [message] = port ? [] : await once(server.stdout, "data");
  const url = port
    ? "http://127.0.0.1:" + port
    : message.toString().match(/http:\/\/127\.0\.0\.1:\d+/)[0];
  for (let i = 0; !port && i < 120; i++) {
    const { state } = await (await fetch(url + "/status")).json();
    assert.notEqual(state, "failed");
    if (state === "passed") break;
    await sleep(500);
  }
  const cli = spawnSync(
    process.execPath,
    ["app/decode.mjs", "examples/trunk.png", "--json"],
    { encoding: "utf8" },
  );
  assert.equal(cli.status, 0, cli.stderr);
  const reference = JSON.parse(await readFile("vectors.json", "utf8")).labels
    .trunk;
  const [decoded] = JSON.parse(cli.stdout).results;
  assert.equal(decoded.fine, reference.fine);
  assert.equal(decoded.coarse, reference.coarse);
  const invalid = spawnSync(
    process.execPath,
    ["app/decode.mjs", "-", "--json"],
    { input: "not an image", encoding: "utf8" },
  );
  assert.equal(invalid.status, 1);
  assert(JSON.parse(invalid.stdout).error);
  browser = await chromium.launch({ channel: "chrome" });
  const page = await browser.newPage({
    viewport: { width: 1366, height: 900 },
  });
  const errors = [];
  page.on("pageerror", (err) => errors.push(err.message));
  if (port) {
    page.on("console", (msg) => {
      if (msg.type() === "error") console.error(msg.text());
    });
    page.on("request", (req) => {
      const target = new URL(req.url());
      if (["blob:", "data:"].includes(target.protocol)) return;
      if (target.origin !== url || target.search || req.method() !== "GET")
        errors.push("Unexpected network request " + target.origin);
    });
  }
  page.setDefaultTimeout(port ? 30000 : 12000);
  const ready = () => page.waitForSelector("#download:enabled");
  await page.goto(url);
  await page.waitForSelector("#camera");
  assert.equal(
    await page.getAttribute('nav a:first-child[aria-current="page"]', "href"),
    "#scanner",
  );
  await page.click('nav a:nth-child(2)[href="#generator"]');
  await ready();
  if (port) await page.context().setOffline(true);
  // Version 2 is the default format. The version 1 workflow follows first.
  assert((await page.textContent("#bytes")).includes("Identity 28 B"));
  await page.click('[data-version="1"]');
  await ready();
  const uuid = await page.inputValue("#uuid");
  await page.fill("#name", "Test 125A");
  await page.selectOption("#department", "power");
  await ready();
  const pending = page.waitForEvent("download");
  await page.click("#download");
  const svg = await readFile(await (await pending).path(), "utf8");
  await discoveryImage(browser, svg, uuid, process.argv.includes("--blind"));
  assert(
    svg.includes("TEST 125A") &&
      svg.includes("POWER &amp; DATA") &&
      !svg.includes(uuid),
  );
  await page.click('a[href="#scanner"]');
  await page.setInputFiles("#scan-file", {
    name: "tag.svg",
    mimeType: "image/svg+xml",
    buffer: Buffer.from(svg),
  });
  await page.waitForSelector(".edit-scan");
  assert((await page.textContent("#scan-results")).includes(uuid));
  if (port) {
    const [front] = JSON.parse(await readFile(".site-dist/faces.json", "utf8"));
    await page.setInputFiles("#scan-file", {
      name: "front.svg",
      mimeType: "image/svg+xml",
      buffer: Buffer.from(front.svg),
    });
    await page.waitForSelector("#scan-results h2:text-is('FRONT')");
    await page.setInputFiles("#scan-file", {
      name: "tag.svg",
      mimeType: "image/svg+xml",
      buffer: Buffer.from(svg),
    });
    await page.waitForSelector(".edit-scan");
    await page.context().setOffline(false);
  }
  page.once("dialog", (dialog) => dialog.accept());
  await page.click(".edit-scan");
  await ready();
  assert.equal(await page.inputValue("#uuid"), uuid);
  // A distant version 2 label in a large photograph is read from the full-size pixels.
  const far = spawnSync(
    ".venv/bin/python",
    [
      "-B",
      "-c",
      `import sys
sys.path[:0] = ["app", "optical"]
import cv2 as cv, numpy as np, layered
from labels import render, templates
tag = render(templates()[0], 100, 2)
grid = np.pad(layered.marker(tuple(bytes.fromhex(tag[k]) for k in ("identity", "middle", "near"))), 4, constant_values=255)
photo = np.full((2160, 3840), 255, np.uint8)
small = cv.resize(grid.repeat(8, 0).repeat(8, 1), (40, 40), interpolation=cv.INTER_AREA)
photo[1000:1040, 900:940] = cv.GaussianBlur(small, (0, 0), .6)
sys.stdout.buffer.write(cv.imencode(".png", photo)[1].tobytes())`,
    ],
    { maxBuffer: 1 << 26 },
  );
  assert.equal(far.status, 0, String(far.stderr));
  await page.click('a[href="#scanner"]');
  await page.setInputFiles("#scan-file", {
    name: "far.png",
    mimeType: "image/png",
    buffer: far.stdout,
  });
  await page.waitForSelector("#scan-results .badge:text-is('Identity only')");
  assert(
    (await page.textContent("#scan-results")).includes(
      "550e8400-e29b-41d4-a716-446655440000",
    ),
  );
  await page.click('a[href="#generator"]');
  await ready();
  // The same record as a version 2 label: generate, export, scan and reopen it.
  await page.click('[data-version="2"]');
  await ready();
  assert((await page.textContent("#bytes")).includes("Identity 28 B"));
  assert((await page.textContent("#lab")).includes("v2 · Three-layer"));
  await page.click("#inspect");
  assert((await page.textContent("dialog")).includes("132 bytes"));
  await page.click("#close");
  const pending2 = page.waitForEvent("download");
  await page.click("#download");
  const svg2 = await readFile(await (await pending2).path(), "utf8");
  assert(
    svg2.includes("CASEQR V2") &&
      svg2.includes('viewBox="0 0 120 168"') &&
      !svg2.includes(uuid),
  );
  await page.click('[data-version="1"]');
  await ready();
  await page.click('a[href="#scanner"]');
  await page.setInputFiles("#scan-file", {
    name: "tag2.svg",
    mimeType: "image/svg+xml",
    buffer: Buffer.from(svg2),
  });
  await page.waitForSelector(".edit-scan");
  const scanned = await page.textContent("#scan-results");
  assert(scanned.includes(uuid) && scanned.includes("All three layers"));
  page.once("dialog", (dialog) => dialog.accept());
  await page.click(".edit-scan");
  await ready();
  assert.equal(await page.inputValue("#uuid"), uuid);
  // A scanned version 2 label reopens as version 2.
  assert((await page.textContent("#bytes")).includes("Identity 28 B"));
  await page.click('[data-version="1"]');
  await ready();
  assert((await page.textContent("#bytes")).includes("Coarse 40 B"));
  await page.click("#imperial");
  await page.waitForFunction(
    () => document.querySelector("#dim0").value === "3000/127",
  );
  await ready();
  await page.click("#metric");
  await page.waitForFunction(
    () => document.querySelector("#dim0").value === "600",
  );
  await ready();
  await page.fill("#name", "ABCDEFGHIJKLMNOPQ");
  await page.waitForSelector("#error:not(:empty)");
  assert(await page.isDisabled("#download"));
  await page.fill("#name", "TEST");
  await ready();
  await page.waitForSelector(".preview .label img");
  await page.waitForSelector('.preview canvas[data-type="trunk"]');
  await page.selectOption("#kind", "rack");
  await page.waitForSelector('.preview canvas[data-type="rack"]');
  await page.click('[data-width="200"]');
  await ready();
  assert.equal(await page.inputValue("#width-slider"), "200");
  await page.locator("#width-slider").press("ArrowLeft");
  await ready();
  assert.equal(await page.inputValue("#mm"), "199");
  await page.fill("#mm", "100");
  await ready();
  assert.equal(await page.inputValue("#width-slider"), "100");
  const model = ".preview .model canvas";
  await page.waitForSelector(model + '[data-label="loaded"]');
  const pose = () => page.getAttribute(model, "data-pose");
  const initial = await pose();
  await page.locator(model).press("ArrowRight");
  assert.notEqual(await pose(), initial);
  await page.click("[data-tool=in]");
  await page.click("[data-tool=bounds]");
  assert.equal(
    await page.getAttribute("[data-tool=bounds]", "aria-pressed"),
    "true",
  );
  await page.click("[data-tool=reset]");
  assert.equal(await pose(), initial);
  await page.locator(model).press("ArrowLeft");
  const rotated = await pose();
  await page.click('[data-size="0"]');
  await page.waitForSelector('[data-size="0"][aria-pressed=true]');
  const mount = (row, axis) =>
    page.locator(".wheel").nth(row).locator("input").nth(axis).inputValue();
  assert.equal(await mount(3, 2), "750 mm");
  assert.equal(await mount(3, 3), "560 mm");
  assert.equal(await page.inputValue("#dim2"), "500");
  await page.fill("#dim0", "1200");
  await ready();
  assert.equal(await mount(3, 2), "1150 mm");
  assert.equal(await mount(3, 3), "560 mm");
  assert((await page.textContent(".model-meta")).includes("1200"));
  await page.fill("#dim0", "620");
  await ready();
  await page.waitForSelector(model + '[data-label="loaded"]');
  assert.equal(await pose(), rotated);
  assert((await page.textContent(".model-meta")).includes("620"));
  await page.click("#expand");
  await page.waitForSelector("dialog canvas");
  await page.click("#close");
  await page.click("#inspect");
  assert((await page.textContent("dialog")).includes("160 bytes"));
  await page.click("#close");
  await page.click('a[href="#showroom"]');
  await page.waitForSelector(".gallery article");
  assert.equal(await page.locator(".gallery article").count(), 12);
  await page.click('[data-model="8"]');
  await page.waitForSelector("dialog canvas");
  assert.equal(await page.textContent("dialog .model-note"), "Envelope only");

  await page.waitForSelector("dialog img");
  await page.click("#close");
  await page.fill("#search", "led panels");
  assert.equal(await page.locator(".gallery article").count(), 1);
  await page.click("[data-use]");
  await ready();
  assert.equal(await page.inputValue("#name"), "LED PANELS");
  assert.notEqual(await page.inputValue("#uuid"), uuid);
  await page.click("#new");
  await page.click("#confirm");
  await page.fill("#name", "small case");
  await page.selectOption("#department", "audio");
  for (const id of ["#dim0", "#dim1", "#dim2"]) await page.fill(id, "450");
  await ready();
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForSelector(model);
  await page.waitForSelector(".preview .label img");
  for (const [path, key] of [
    ["generator", "#download"],
    ["scanner", "#camera"],
    ["orientation", ".gallery article"],
    ["spec", ".doc h1"],
    ["showroom", ".gallery article"],
  ]) {
    await page.click('nav a[href="#' + path + '"]');
    await page.waitForSelector(key);
    assert(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
      path + " overflows",
    );
    for (const [width, height] of [
      [320, 568],
      [375, 812],
      [768, 1024],
      [844, 390],
      [1024, 768],
      [1440, 900],
      [390, 844],
    ]) {
      await page.setViewportSize({ width, height });
      assert(
        await page.evaluate(() => {
          const nav = document.querySelector("nav");
          return (
            document.documentElement.scrollWidth <= innerWidth &&
            nav.scrollWidth <= nav.clientWidth + 1
          );
        }),
        path + " overflow at " + width,
      );
    }
    if (path === "scanner") {
      await page.evaluate(async () => {
        const { checkImage } = await import("/image-check.js");
        const canvas = document.createElement("canvas");
        for (const type of ["image/webp", "image/jpeg"]) {
          const blob = await new Promise((resolve) =>
            canvas.toBlob(resolve, type),
          );
          if (blob.type !== type) throw Error("Missing image encoder");
          await checkImage(blob);
        }
        const svg = new Blob(
          [
            '<svg xmlns="http://www.w3.org/2000/svg" width="100mm" height="100mm"><image/></svg>',
          ],
          { type: "image/svg+xml" },
        );
        let rejected = false;
        try {
          await checkImage(svg);
        } catch {
          rejected = true;
        }
        if (!rejected) throw Error("Expected non-label SVG rejection");
      });
      await page.click("#try-scan");
      await page.waitForSelector(".edit-scan");
      assert((await page.textContent("#scan-results")).includes("MAC AURA"));
      // The example is a label of the active version.
      assert(
        (await page.textContent("#scan-results")).includes("All three layers"),
      );
      assert(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= innerWidth,
        ),
      );
      await page.setInputFiles("#scan-file", {
        name: "bad.png",
        mimeType: "image/png",
        buffer: Buffer.from("bad"),
      });
      await page.waitForSelector("#scan-status.danger");
      assert.equal(await page.locator(".edit-scan").count(), 0);
      await page.evaluate(() => {
        const canvas = document.createElement("canvas");
        const ctx = canvas.getContext("2d");
        const img = new Image();
        img.src = "/example.png";
        return img.decode().then(() => {
          // The example follows the active version, so take its own size.
          canvas.width = img.naturalWidth;
          canvas.height = img.naturalHeight;
          ctx.drawImage(img, 0, 0);
          navigator.mediaDevices.getUserMedia = async () => {
            const stream = canvas.captureStream(10);
            window.testTrack = stream.getVideoTracks()[0];
            ctx.drawImage(img, 0, 0);
            return stream;
          };
        });
      });
      await page.click("#camera");
      await page.waitForSelector("#camera:has-text('Capture and read')");
      await page.click("#camera");
      await page.waitForSelector(".edit-scan");
      assert.equal(
        await page.evaluate(() => window.testTrack.readyState),
        "ended",
      );
      await page.click("#clear-scan");
      assert.equal(await page.locator(".edit-scan").count(), 0);
    }
    if (path === "orientation")
      assert.equal(await page.locator("article").count(), 6);
  }
  assert.deepEqual(errors, []);
  console.log(
    "CLI and Chrome passed scanning, camera simulation, 3D interaction, generation, validation, SVG, units, templates, orientation, specification and mobile checks.",
  );
} finally {
  await browser?.close();
  server?.kill();
}
