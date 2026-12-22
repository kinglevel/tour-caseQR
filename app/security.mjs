import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { checkImage } from "./public/image-check.js";

const png = await readFile("examples/trunk.png");
const image = (bytes, type = "image/png") => new Blob([bytes], { type });
await checkImage(image(png));
await assert.rejects(checkImage(image(png, "image/jpeg")));
await assert.rejects(checkImage(image(png.subarray(0, 20))));
const oversized = Buffer.from(png);
oversized.writeUInt32BE(16000, 16);
oversized.writeUInt32BE(16000, 20);
await assert.rejects(checkImage(image(oversized)), /megapixels/);
const gif = Buffer.from(png);
gif.write("acTL", 37);
await assert.rejects(checkImage(image(gif)));
await assert.rejects(
  checkImage(image(Buffer.alloc(16 * 1024 * 1024 + 1))),
  /16 MiB/,
);
console.log("Image type, animation, byte and pixel limits passed.");
