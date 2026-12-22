"""Generate or check the public examples using the reference carrier and codec."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

from caseqr import decode_pair
from caseqr.v2 import decode_label

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "examples"
sys.path.insert(0, str(ROOT / "optical"))
from distance import K, locate, marked
from probe import candidates, read
import layered


def decoded(image):
    pair = read(image, K, locate, retry=True)
    if pair[0] is None:
        # Not a version 1 marker. Try the three-layer carrier of version 2.
        pair = next((frames for frames in (layered.read(image, corners) for corners, _ in candidates(image))
                     if frames[0] is not None), pair)
    if None in pair:
        raise ValueError("Every layer is required for a complete example")
    record = decode_label(*pair) if len(pair) == 3 else decode_pair(*pair)
    record["body"] = asdict(record["body"])
    return pair, json.dumps(record, ensure_ascii=False, indent=2) + "\n"


def diagram(frame):
    # Extract the eight distinct symbols from a real vector, including the dot.
    cells = frame[9:-9, 9:-9].reshape(31, 3, 31, 3).transpose(0, 2, 1, 3)
    symbols = {}
    for tile in cells.reshape(-1, 3, 3)[:-1]:
        row, col = np.argwhere(tile != tile[1, 1])[0]
        symbols[int(tile[1, 1] > 0), int(row + col // 2)] = tile
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 366" role="img" aria-labelledby="title">',
        '<title id="title">CaseQR cells by coarse bit and fine corner bits</title>',
        '<rect width="760" height="366" rx="14" fill="#19212b"/>',
        '<g font-family="Arial, sans-serif" fill="#f3f6fa" font-size="18" text-anchor="middle">',
        '<text x="88" y="46" fill="#ffcf42" font-weight="bold">COARSE</text>',
    ]
    for bit, label in enumerate(["Black · 0", "White · 1"]):
        y = 93 + bit * 142
        lines.append(f'<text x="88" y="{y+51}">{label}</text>')
        for corner, position in enumerate(["Top left", "Top right", "Bottom left", "Bottom right"]):
            x = 186 + corner * 150
            if bit == 0:
                lines += [f'<text x="{x+45}" y="38" fill="#ffcf42" font-weight="bold">FINE {corner:02b}</text>',
                          f'<text x="{x+45}" y="64">{position}</text>']
            lines.append(f'<rect x="{x-1}" y="{y-1}" width="92" height="92" fill="#8394a6"/>')
            for (i, j), value in np.ndenumerate(symbols[bit, corner]):
                fill = "#fff" if value else "#000"
                lines.append(f'<rect x="{x+j*30}" y="{y+i*30}" width="30" height="30" fill="{fill}"/>')
    return "\n".join(lines + ["</g>", "</svg>", ""])


def check(write):
    labels = json.loads((ROOT / "vectors.json").read_text(encoding="utf-8"))["labels"]
    for key in ("trunk", "custom", "board"):
        expected = tuple(bytes.fromhex(labels[key][k]) for k in ("coarse", "fine"))
        frame = marked(expected)
        pixels = np.pad(frame, 1, constant_values=255).repeat(8, 0).repeat(8, 1)
        png = OUT / (key + ".png")
        if write and not cv.imwrite(str(png), pixels):
            raise OSError(png)
        image = cv.imread(str(png), cv.IMREAD_GRAYSCALE)
        if not np.array_equal(image, pixels):
            raise ValueError(f"{png} differs from the reference carrier")
        for turn in range(4):
            pair, record = decoded(np.rot90(image, turn).copy())
            if pair != expected:
                raise ValueError(f"{key} frame mismatch at turn {turn}")
        files = {OUT / (key + ".json"): record}
        if key == "trunk":
            files[OUT / "cells.svg"] = diagram(frame)
        for path, content in files.items():
            if write:
                path.write_text(content, encoding="utf-8")
            if path.read_text(encoding="utf-8") != content:
                raise ValueError(f"Stale {path}. Review before regenerating.")
    # The trunk again as a version 2 label. It must decode to the same record.
    row = json.loads((ROOT / "vectors.json").read_text(encoding="utf-8"))["v2"]["trunk"]
    expected = tuple(bytes.fromhex(row[k]) for k in ("identity", "middle", "near"))
    pixels = np.pad(layered.marker(expected), 1, constant_values=255).repeat(8, 0).repeat(8, 1)
    png = OUT / "trunk-v2.png"
    if write and not cv.imwrite(str(png), pixels):
        raise OSError(png)
    image = cv.imread(str(png), cv.IMREAD_GRAYSCALE)
    if not np.array_equal(image, pixels):
        raise ValueError(f"{png} differs from the reference carrier")
    for turn in range(4):
        frames, record = decoded(np.rot90(image, turn).copy())
        if frames != expected or record != (OUT / "trunk.json").read_text(encoding="utf-8"):
            raise ValueError(f"trunk-v2 mismatch at turn {turn}")
    print("Recognition examples match every frame in all four rotations, in both versions.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="Regenerate demonstration assets")
    mode.add_argument("--read", type=Path, help="Decode one complete identity image")
    args = parser.parse_args()
    if args.read:
        image = cv.imread(str(args.read), cv.IMREAD_GRAYSCALE)
        if image is None:
            parser.error("Cannot load image")
        try:
            print(decoded(image)[1], end="")
        except ValueError as exc:
            parser.exit(1, str(exc) + "\n")
    else:
        check(args.write)
