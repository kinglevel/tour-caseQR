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
from caseqr.v2 import decode_identity, decode_label, decode_middle
from caseqr.orientation import decode_orientation
from distance import locate, K
from probe import N, candidates, read_rect
import layered

MAX_BYTES = 16 * 1024 * 1024


def raster(raw, original=False):
    """The image the scanner searches. With original, also the picture before it was reduced."""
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
    full = image
    if max(image.shape) > 2800:
        scale = 2800 / max(image.shape)
        image = cv.resize(image, None, fx=scale, fy=scale, interpolation=cv.INTER_AREA)
    return (image, full) if original else image


def record(coarse, fine):
    result = dict(status="coarse", data=decode_coarse(coarse), coarse=coarse.hex())
    if fine is not None:
        data = decode_pair(coarse, fine)
        data["body"] = asdict(data["body"])
        result.update(status="complete", data=data, fine=fine.hex())
    return result


def record_v2(identity, middle, near):
    """A version 2 read. The status names how far the reader got: identity, summary or complete."""
    result = dict(status="identity", version=2, data=decode_identity(identity), identity=identity.hex())
    if middle is not None:
        result.update(status="summary", data=decode_middle(identity, middle), middle=middle.hex())
    if near is not None:
        data = decode_label(identity, middle, near)
        data["body"] = asdict(data["body"])
        result.update(status="complete", data=data, near=near.hex())
    return result


def scan(image, qr_payloads=None, original=None):
    """Every distinct verified record in the image.

    `original` is the picture before it was reduced for speed. Squares that are small in it are
    read there at full resolution, which is where distant labels are.
    """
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
    newer = {}

    def second(pixels, corners):
        """Try the version 2 carrier on one square. Keep the most complete read of each identity."""
        frames = layered.read(pixels, corners)
        if frames[0] is None:
            return False
        try:
            entry = record_v2(*frames)
        except ValueError:
            return False
        kept = newer.get(frames[0])
        if kept is None or len(entry) > len(kept):
            newer[frames[0]] = entry
        return True

    def first(pixels, corners, rect):
        """Try the version 1 carrier on one square, then version 2."""
        coarse, fine = read_rect(rect, K, locate, retry=True)
        if coarse is None:
            return second(pixels, corners)
        try:
            entry = record(coarse, fine)
        except ValueError:
            return False
        # Repeated detections are one result. Preserve distinct records
        # even if a copied UUID appears with different data.
        if fine is not None:
            found.pop((coarse, None), None)
        elif any(isinstance(k, tuple) and k[0] == coarse for k in found):
            return True
        found[coarse, fine] = entry
        return True

    size = N*12
    target = np.float32([[0, 0], [size, 0], [size, size], [0, size]]) - .5
    for normalized in (False, True):
        pixels = image
        if normalized:
            background = cv.blur(image, (51, 51))
            pixels = cv.divide(image, np.maximum(background, 1), scale=128)
        squares = [(corners, rect) for corners, rect in candidates(pixels, nested=True)]
        if not normalized:
            # Smaller and unevenly lit squares that the first search skips.
            centres = [corners.mean(0) for corners, _ in squares]
            for corners in layered.squares(pixels):
                side = np.linalg.norm(corners[0] - corners[1])
                if any(np.linalg.norm(corners.mean(0) - c) < .02*side for c in centres):
                    continue
                squares.append((corners, None))
        for corners, rect in squares:
            if rect is None:
                rect = cv.warpPerspective(pixels, cv.getPerspectiveTransform(corners, target), (size, size))
            first(pixels, corners, rect)
    if original is not None and original.shape != image.shape:
        ratio = original.shape[0] / image.shape[0]
        for corners in layered.squares(original):
            if np.linalg.norm(corners[0] - corners[1]) > 200*ratio:
                continue                    # large enough to have been read in the reduced image
            rect = cv.warpPerspective(original, cv.getPerspectiveTransform(corners, target), (size, size))
            first(original, corners, rect)
    return list(found.values()) + list(newer.values())


def describe(item):
    if item["status"] == "orientation":
        return "Universal orientation · " + item["face"] + " (no asset UUID)"
    data = item["data"]
    title = [data["name"]] if "name" in data else []
    lines = [" · ".join(title + [data["department"] or "custom department", data["object_type"]]),
             "UUID  " + data["uuid"]]
    if item["status"] == "coarse":
        lines.append("Identity only. Move closer for physical details.")
    elif item["status"] == "identity":
        lines.append("Version 2 identity only. Move closer for the name and dimensions.")
    elif item["status"] == "summary":
        lines.extend(["Width × depth × height  " + " × ".join(data["axes"]),
                      "Version 2 identity and dimensions. Move closer for physical details."])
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
        image, full = raster(raw, original=True)
        results = scan(image, original=full)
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
