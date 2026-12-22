// Reject oversized images before a browser allocates a decoded surface.
// The actual decoder still checks the raster. Headers alone cannot validate a file.
const invalid = () => {
  throw Error("Use a still PNG, JPEG, WebP or exported CaseQR SVG.");
};
export function checkSize(width, height) {
  if (
    !Number.isFinite(width * height) ||
    Math.min(width, height) < 1 ||
    Math.max(width, height) > 16384 ||
    width * height > 24000000
  )
    throw Error(
      "Choose an image up to 24 megapixels and 16384 pixels per side.",
    );
}

function jpeg(view) {
  if (view.getUint16(0) !== 0xffd8) invalid();
  let pos = 2;
  while (pos + 9 <= view.byteLength) {
    if (view.getUint8(pos++) !== 255) invalid();
    while (pos < view.byteLength && view.getUint8(pos) === 255) pos++;
    if (pos + 8 > view.byteLength) invalid();
    const marker = view.getUint8(pos++);
    const length = view.getUint16(pos);
    if (length < 2 || marker === 0xda || marker === 0xd9) invalid();
    if ([0xc0, 0xc1, 0xc2].includes(marker)) {
      if (length < 8) invalid();
      return checkSize(view.getUint16(pos + 5), view.getUint16(pos + 3));
    }
    pos += length;
  }
  invalid();
}

function webp(view) {
  if (view.getUint32(0) !== 0x52494646 || view.getUint32(8) !== 0x57454250)
    invalid();
  let pos = 12,
    canvas;
  while (pos + 8 <= view.byteLength) {
    const type = view.getUint32(pos),
      size = view.getUint32(pos + 4, true);
    pos += 8;
    if (pos + Math.min(size, 10) > view.byteLength) invalid();
    if (type === 0x56503858) {
      // VP8X
      if (pos !== 20 || size !== 10 || view.getUint8(pos) & 2) invalid();
      canvas = [
        1 + (view.getUint32(pos + 4, true) & 0xffffff),
        1 + (view.getUint32(pos + 6, true) >>> 8),
      ];
      checkSize(...canvas);
    } else if (type === 0x56503820 || type === 0x5650384c) {
      let w, h;
      if (type === 0x56503820) {
        if (size < 10) invalid();
        w = view.getUint16(pos + 6, true) & 0x3fff;
        h = view.getUint16(pos + 8, true) & 0x3fff;
      } else {
        if (size < 5 || view.getUint8(pos) !== 47) invalid();
        const bits = view.getUint32(pos + 1, true);
        w = 1 + (bits & 0x3fff);
        h = 1 + ((bits >>> 14) & 0x3fff);
      }
      if (canvas && (w !== canvas[0] || h !== canvas[1])) invalid();
      return checkSize(w, h);
    }
    pos += size + (size & 1);
  }
  invalid();
}

export async function checkImage(blob) {
  if (!blob || !blob.size || blob.size > 16 * 1024 * 1024)
    throw Error("Choose an image up to 16 MiB.");
  if (blob.type === "image/svg+xml") {
    if (blob.size > 512 * 1024) invalid();
    const text = await blob.text();
    if (!text.startsWith("<svg ") || /<!|<\?|url\s*\(/i.test(text)) invalid();
    const doc = new DOMParser().parseFromString(text, "image/svg+xml");
    const root = doc.documentElement;
    if (
      root.localName !== "svg" ||
      root.namespaceURI !== "http://www.w3.org/2000/svg" ||
      root.childElementCount > 16
    )
      invalid();
    for (const node of [root, ...root.children]) {
      if (
        node !== root &&
        (!["rect", "path", "text"].includes(node.localName) ||
          node.childElementCount)
      )
        invalid();
      for (const attr of node.attributes)
        if (
          !/^(xmlns|width|height|viewBox|x|y|fill|d|transform|text-anchor|xml:space|font-family|font-weight|font-size|letter-spacing)$/.test(
            attr.name,
          )
        )
          invalid();
    }
    const dims = ["width", "height"].map((key) => {
      const value = root.getAttribute(key);
      if (!/^\d+(\.\d+)?mm$/.test(value)) invalid();
      return Math.ceil((parseFloat(value) * 96) / 25.4);
    });
    return checkSize(...dims);
  }
  const v = new DataView(await blob.slice(0, 1024 * 1024).arrayBuffer());
  if (v.byteLength < 24) invalid();
  if (blob.type === "image/jpeg") return jpeg(v);
  if (blob.type === "image/webp") return webp(v);
  if (
    blob.type !== "image/png" ||
    v.getUint32(0) !== 0x89504e47 ||
    v.getUint32(4) !== 0x0d0a1a0a ||
    v.getUint32(8) !== 13 ||
    v.getUint32(12) !== 0x49484452
  )
    invalid();
  checkSize(v.getUint32(16), v.getUint32(20));
  for (
    let offset = 33;
    offset + 8 <= v.byteLength;
    offset += 12 + v.getUint32(offset)
  ) {
    const type = v.getUint32(offset + 4);
    if (type === 0x6163544c) invalid(); // acTL, animated PNG
    if (type === 0x49444154) return;
  }
  invalid();
}
