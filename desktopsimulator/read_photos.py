"""Read photographs of the desktop simulator screen.

Reports which layout and test ID each square carries and which layers verified. caseqr1 and
caseqr2 are the carriers the app prints. The other names are v2 study layouts with the
payloads of seeds 9000 to 9002.
"""
import argparse
import csv
from pathlib import Path
import sys
import cv2 as cv
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "optical"))
from probe import refine
from v2_study import PX, decode, layouts, payloads
sys.path.insert(0, str(Path(__file__).resolve().parent))
import built

SHOWN = ("v1", "spread20", "spread20m", "spread16", "window24")
SEEDS = (9000, 9001, 9002)


def quads(image):
    """Square-looking dark outlines, largest first, from a global and three local thresholds."""
    found = []
    masks = [cv.threshold(image, 0, 255, cv.THRESH_BINARY_INV | cv.THRESH_OTSU)[1]]
    masks += [cv.adaptiveThreshold(image, 255, cv.ADAPTIVE_THRESH_MEAN_C, cv.THRESH_BINARY_INV, block, 10)
              for block in (31, 101, 301)]
    for mask in masks:
        for contour in cv.findContours(mask, cv.RETR_LIST, cv.CHAIN_APPROX_NONE)[0]:
            if cv.contourArea(contour) < 400:
                continue
            hull = cv.convexHull(contour)
            quad = cv.approxPolyDP(hull, 0.02*cv.arcLength(hull, True), True)
            if len(quad) != 4 or not cv.isContourConvex(quad):
                continue
            corners = cv.convexHull(quad, clockwise=False).reshape(4, 2).astype(np.float32)
            sides = np.linalg.norm(corners - np.roll(corners, -1, 0), axis=1)
            if sides.min() < 20 or sides.max() > 3*sides.min():
                continue
            centre = corners.mean(0)
            # Drop repeats of one outline only. The inside edge of a perimeter is 5% smaller and must stay separate.
            if any(np.linalg.norm(centre - c.mean(0)) < .02*sides.mean() and abs(s.mean() - sides.mean()) < .02*sides.mean()
                   for c, s in found):
                continue
            found.append((refine(corners, contour), sides))
    return sorted(found, key=lambda item: -item[1].mean())


def framed(image, corners):
    """Cheap test before decoding: a dark perimeter with a brighter band just inside it."""
    target = np.float32([[0, 0], [74, 0], [74, 74], [0, 74]]) - .5
    flat = cv.warpPerspective(image, cv.getPerspectiveTransform(corners, target), (74, 74)).astype(float)
    edge = np.mean([np.rot90(flat, turn)[0:2, 24:50].mean() for turn in range(4)])
    band = np.mean([np.rot90(flat, turn)[3:6, 24:50].mean() for turn in range(4)])
    return band - edge > 20


def read(image, limit=400):
    table = layouts()
    truth = {name: [payloads(table[name], seed) for seed in SEEDS] for name in SHOWN}
    seen = []
    for corners, sides in quads(image)[:limit]:
        centre = corners.mean(0)
        if any(np.linalg.norm(centre - other) < .25*sides.mean() for other in seen):
            continue                      # the inside edge of a square that already read
        if not framed(image, corners):
            continue
        printed = built.read(image, corners)
        if printed:
            name, ident, layers, wrong = printed
            seen.append(centre)
            yield (name, ident, round(float(sides.mean()), 1), "+".join(layers), int(wrong),
                   *np.round(corners.mean(0)).astype(int))
            continue
        best = None
        for name in SHOWN:                # layouts can share a far grid, so keep the one that verifies most layers
            lay = table[name]
            size = lay.T*PX
            target = np.float32([[0, 0], [size, 0], [size, size], [0, size]]) - .5
            flat = cv.warpPerspective(image, cv.getPerspectiveTransform(corners, target), (size, size))
            result = decode(lay, flat.reshape(lay.T, PX, lay.T, PX).mean((1, 3)), True)
            if result and (best is None or len(result) > len(best[1])):
                best = name, result
        if best is None:
            continue
        name, result = best
        lay = table[name]
        seen.append(centre)
        ident = next((i for i, record in enumerate(truth[name]) if record["far"] == result["far"]), None)
        layers = [key for key in lay.layers if key in result]
        wrong = ident is None or any(result[key] != truth[name][ident][key] for key in layers)
        yield (name, "unknown" if ident is None else "ABC"[ident], round(float(sides.mean()), 1),
               "+".join(layers), int(wrong), *np.round(corners.mean(0)).astype(int))


def scan(image):
    """Read at full size, and for video-sized frames also at double size, where the finder sees smaller squares."""
    best = {}
    for scale in (1, 2) if min(image.shape) < 2500 else (1,):
        view = image if scale == 1 else cv.resize(image, None, fx=scale, fy=scale, interpolation=cv.INTER_CUBIC)
        for name, ident, width, layers, wrong, x, y in read(view):
            row = (name, ident, round(width/scale, 1), layers, wrong, round(x/scale), round(y/scale))
            if wrong:
                best[name, ident, scale] = row            # never hide a wrong read
            elif (name, ident) not in best or len(layers) > len(best[name, ident][3]):
                best[name, ident] = row
    return list(best.values())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photos", nargs="+")
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("photo layout test_id square_px layers wrong x y".split())
    for path in args.photos:
        image = cv.imread(path, cv.IMREAD_GRAYSCALE)
        if image is None:
            writer.writerow((path, "unreadable file"))
            continue
        rows = scan(image)
        writer.writerows((path, *row) for row in rows)
        if not rows:
            writer.writerow((path, "none"))
        sys.stdout.flush()


if __name__ == "__main__":
    main()
