// Run against the local, conformance-gated showroom. Only use fixture identities.
import { chromium } from "playwright-core";
import { writeFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
const browser = await chromium.launch({ channel: "chrome" });
try {
  const page = await browser.newPage({
    viewport: { width: 1366, height: 840 },
  });
  await page.goto(
    "http://127.0.0.1:" + (process.env.PORT || 4173) + "/#showroom",
  );
  await page
    .getByRole("button", { name: "Preview MAC AURA", exact: true })
    .click();
  await page.waitForSelector('dialog canvas[data-label="loaded"]');
  const preview = await page.locator("dialog .preview-pair").screenshot();
  await page.click("#close");
  const tags = await page
    .locator(".gallery article .stage img")
    .evaluateAll((images) => images.slice(0, 3).map((img) => img.src));
  await page.click('a[href="#scanner"]');
  await page.click("#try-scan");
  await page.waitForSelector(".edit-scan");
  await page.evaluate(() => document.fonts.ready);
  const scanner = await page.locator("main").screenshot();
  const strip = await browser.newPage({
    viewport: { width: 1200, height: 514 },
  });
  await strip.setContent(
    "<style>body{margin:0;display:flex;justify-content:space-evenly;align-items:center;height:100vh;background:#e3e7ed}img{width:339px}</style>" +
      tags.map((src) => '<img src="' + src + '">').join(""),
  );
  const examples = await strip.screenshot();
  for (const [name, bytes] of [
    ["trunk", preview],
    ["scanner", scanner],
    ["departments", examples],
  ])
    await writeFile(
      fileURLToPath(
        new URL("../docs/images/" + name + ".png", import.meta.url),
      ),
      bytes,
    );
} finally {
  await browser.close();
}
