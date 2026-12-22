import { execFileSync } from "node:child_process";
import { python } from "./setup.mjs";
import assert from "node:assert/strict";
import { mkdtemp } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";

// Render the actual export, then crop off the two asset bands. No SVG metadata
// or filenames from the generator should reach the observer.
export async function discoveryImage(browser, svg, uuid, save = false) {
  const page = await browser.newPage({ viewport: { width: 452, height: 628 } });
  try {
    await page.setContent(
      "<style>body{margin:0}svg{display:block;width:452px;height:auto}</style>" +
        svg,
    );
    const [name, department, version, url] = await page.locator("svg text").all();
    assert.equal(await page.locator("svg text").count(), 4);
    assert.equal(await version.textContent(), "CASEQR V1");
    assert.equal(await url.textContent(), "github.com/kinglevel/tour-caseQR");
    const box = await version.boundingBox();
    const address = await url.boundingBox();
    assert(box && address && box.y >= 520 && box.y + box.height <= address.y);
    assert(address.x > 0 && address.x + address.width < 452);
    assert(address.y + address.height <= 580);
    const top = await name.boundingBox(),
      bottom = await department.boundingBox();
    assert(top && bottom && top.y + top.height <= 68 && bottom.y >= 580);
    const path = save
      ? join(await mkdtemp(join(tmpdir(), "sample-")), "image.png")
      : undefined;
    if (path)
      await page.screenshot({
        path,
        clip: { x: 0, y: 68, width: 452, height: 452 },
      });
    const full = await page.screenshot();
    const decoded = execFileSync(
      python,
      [
        "-B",
        "-c",
        `
import sys
sys.path.insert(0, "app")
from labels import cv, np, read, K, locate, decode_pair
label = cv.imdecode(np.frombuffer(sys.stdin.buffer.read(), np.uint8), cv.IMREAD_GRAYSCALE)
image = label[68:520]
if not all(np.all(edge == 255) for edge in (image[:4],image[-4:],image[:,:4],image[:,-4:])):
    raise ValueError("Identity perimeter lacks its white margin")
if read(label, K, locate) != read(image, K, locate):
    raise ValueError("Full label and isolated marker disagree")
# Inspect raw pixels before invoking the reference decoder. The upright
# square has a four-pixel margin and 37 cells per side, each 12 pixels wide.
tiles = image[4:-4,4:-4].reshape(37,12,37,12)[3:-3,:,3:-3,:].transpose(0,2,1,3).reshape(-1,12,12)
white = tiles[:,6,6] > 127
dots = (tiles[:,2::8,2::8].reshape(-1,4) > 127) != white[:,None]
if not np.all(dots[:28].sum(axis=1) == 1):
    raise ValueError("Missing header corner dots")
corner = dots[:28].argmax(axis=1)
fine = np.column_stack((corner >> 1, corner & 1))
if np.packbits(white[:56]).tobytes() != b"CASEQR" + bytes([1]):
    raise ValueError("Coarse signature not discoverable")
if np.packbits(fine).tobytes() != b"CASEQR" + bytes([65]):
    raise ValueError("Fine signature not discoverable")
print(decode_pair(*read(image, K, locate))["uuid"])
`,
      ],
      { input: full, encoding: "utf8" },
    );
    assert.equal(decoded.trim(), uuid);
    if (path) console.log(path);
  } finally {
    await page.close();
  }
}
