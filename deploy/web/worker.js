importScripts("/runtime/pyodide.js");

async function asset(path) {
  const res = await fetch(path);
  if (!res.ok) throw Error("Missing browser runtime");
  return res;
}
let generate, scan, readBarcodes;
async function start() {
  const py = await loadPyodide({ indexURL: location.origin + "/runtime/" });
  await py.loadPackage(["numpy", "opencv-python"]);
  py.unpackArchive(await (await asset("/codec.zip")).arrayBuffer(), "zip", {
    extractDir: "/site",
  });
  py.runPython(
    "import sys; sys.path.insert(0, '/site'); from browser import generate, scan",
  );
  generate = py.globals.get("generate");
  scan = py.globals.get("scan");
  const reader = await import("/zxing/reader/index.js");
  const wasmBinary = await (
    await asset("/zxing/zxing_reader.wasm")
  ).arrayBuffer();
  reader.prepareZXingModule({ overrides: { wasmBinary } });
  readBarcodes = reader.readBarcodes;
  return { state: "passed" };
}

async function decode(blob) {
  const bitmap = await createImageBitmap(blob);
  const { width, height } = bitmap;
  try {
    if (width * height > 24000000) throw Error("Image too large");
    const scale = Math.min(1, 2800 / Math.max(width, height));
    const canvas = new OffscreenCanvas(
      Math.round(width * scale),
      Math.round(height * scale),
    );
    const ctx = canvas.getContext("2d", { alpha: false });
    ctx.fillStyle = "white";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    const image = ctx.getImageData(0, 0, canvas.width, canvas.height);
    const symbols = await readBarcodes(image, { formats: ["QRCode"] });
    const args = [
      image.width,
      image.height,
      new Uint8Array(image.data.buffer),
      JSON.stringify(symbols.map((s) => Array.from(s.bytes))),
    ];
    if (scale < 1) {
      // Also hand over the picture at full size, where distant labels are still readable.
      // If the device cannot hold it, the reduced picture is read alone.
      try {
        const large = new OffscreenCanvas(width, height);
        const all = large.getContext("2d", { alpha: false });
        all.fillStyle = "white";
        all.fillRect(0, 0, width, height);
        all.drawImage(bitmap, 0, 0);
        const full = all.getImageData(0, 0, width, height);
        return JSON.parse(
          scan(...args, width, height, new Uint8Array(full.data.buffer)),
        );
      } catch {}
    }
    return JSON.parse(scan(...args));
  } finally {
    bitmap.close();
  }
}

self.onmessage = async ({ data: { id, data } }) => {
  try {
    let result;
    switch (data.action) {
      case "start":
        result = await start();
        break;
      case "scan":
        result = await decode(data.blob);
        break;
      case "faces":
        result = await (await asset("/faces.json")).json();
        break;
      default:
        result = JSON.parse(generate(JSON.stringify(data)));
    }
    self.postMessage({ id, result });
  } catch (error) {
    if (data.action === "start") console.error(error);
    self.postMessage({
      id,
      error: String(error.message).trim().split("\n").at(-1),
    });
  }
};
