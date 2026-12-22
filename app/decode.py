"""One local raster reader for the browser and the npm command."""
import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import sys

os.environ["OPENCV_IO_MAX_IMAGE_PIXELS"] = "25000000"
os.environ["OPENCV_IO_MAX_IMAGE_WIDTH"] = "16384"
os.environ["OPENCV_IO_MAX_IMAGE_HEIGHT"] = "16384"
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "optical")]
import cv2 as cv
import numpy as np
from caseqr import decode_coarse, decode_pair
from caseqr.orientation import decode_orientation
from distance import locate, K
from probe import candidates, read_rect

MAX_BYTES = 16 * 1024 * 1024


def raster(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError("Image exceeds 16 MiB.")
    if not (raw.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")) or
            (raw[:4] == b"RIFF" and raw[8:12] == b"WEBP")):
        raise ValueError("Choose a PNG, JPEG or WebP image.")
    try:
        image = cv.imdecode(np.frombuffer(raw, np.uint8), cv.IMREAD_GRAYSCALE)
    except cv.error:
        image = None
    if image is None or min(image.shape) < 20 or image.size > 25_000_000:
        raise ValueError("Cannot read image. Use a valid raster up to 25 megapixels.")
    if max(image.shape) > 2800:
        scale = 2800 / max(image.shape)
        image = cv.resize(image, None, fx=scale, fy=scale, interpolation=cv.INTER_AREA)
    return image


def record(coarse, fine):
    result = dict(status="coarse", data=decode_coarse(coarse), coarse=coarse.hex())
    if fine is not None:
        data = decode_pair(coarse, fine)
        data["body"] = asdict(data["body"])
        result.update(status="complete", data=data, fine=fine.hex())
    return result


def scan(image, qr_payloads=None):
    found = {}
    if qr_payloads is None:
        import zxingcpp
        qr_payloads = (s.bytes for s in zxingcpp.read_barcodes(
            image, formats=zxingcpp.BarcodeFormat.QRCode))
    for payload in qr_payloads:
        try:
            face = decode_orientation(payload).name
        except ValueError:
            continue
        found[face] = dict(status="orientation", face=face, orientation=payload.hex())
    # Look inside dark surroundings as well as at outer contours. A second
    # pass normalizes slowly varying illumination across the image.
    for normalized in (False, True):
        pixels = image
        if normalized:
            background = cv.blur(image, (51, 51))
            pixels = cv.divide(image, np.maximum(background, 1), scale=128)
        for _, rect in candidates(pixels, nested=True):
            coarse, fine = read_rect(rect, K, locate, retry=True)
            if coarse is None:
                continue
            try:
                entry = record(coarse, fine)
            except ValueError:
                continue
            # Repeated detections are one result. Preserve distinct records
            # even if a copied UUID appears with different data.
            if fine is not None:
                found.pop((coarse, None), None)
            elif any(isinstance(k, tuple) and k[0] == coarse for k in found):
                continue
            found[coarse, fine] = entry
    return list(found.values())


def describe(item):
    if item["status"] == "orientation":
        return "Universal orientation · " + item["face"] + " (no asset UUID)"
    data = item["data"]
    lines = [f'{data["name"]} · {data["department"] or "custom department"} · {data["object_type"]}',
             "UUID  " + data["uuid"]]
    if item["status"] == "coarse":
        lines.append("Identity only. Move closer for physical details.")
    else:
        lines.extend(["Width × depth × height  " + " × ".join(data["axes"]),
                      f'Body  {data["body"]["shape"]} · {data["construction"]}',
                      f'Wheels  {len(data["wheels"])} · Openings  {len(data["openings"])} · Links  {len(data["links"])}'])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", help="PNG, JPEG or WebP file, or - for stdin")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        if args.image == "-":
            raw = sys.stdin.buffer.read(MAX_BYTES + 1)
        else:
            with open(args.image, "rb") as stream:
                raw = stream.read(MAX_BYTES + 1)
        results = scan(raster(raw))
        if not results:
            raise ValueError("No verified CaseQR data. Crop closer, avoid glare and try again.")
    except (ValueError, OSError, cv.error) as error:
        message = "Cannot process this image." if isinstance(error, cv.error) else str(error)
        if args.json:
            print(json.dumps({"error": message}))
        else:
            print(message, file=sys.stderr)
        return 1
    print(json.dumps({"results": results}, ensure_ascii=False) if args.json
          else "\n\n".join(map(describe, results)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
