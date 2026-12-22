"""Raw bit error rates of each layer in photographs of the simulator screen, before error correction.

Compare these with the same measure on simulated captures to tune the camera model in optical/v2_study.py.
"""
import argparse
import csv
from pathlib import Path
import sys
import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "optical"))
from v2_study import EDGE, PX, centred, crisp, decode, encode, finder, layouts, levelled, payloads, sharpened  # noqa: E402
from read_photos import SEEDS, SHOWN, framed, quads  # noqa: E402


def errors(lay, atoms, truth):
    """Share of wrong raw bits per layer, taking the best preprocessing the reader would try."""
    bits = {key: encode(lay, key, truth[key]) for key in lay.layers}
    data = atoms[EDGE:-EDGE, EDGE:-EDGE]
    out, known = {}, {}
    for key, (size, parity, _) in lay.layers.items():
        used = 8*(size + parity)
        if key == "far":
            tries = [v for source in ("far", "core") for v in sharpened(lay, centred(lay.soft(data, source)))]
        else:
            tries = [centred(lay.soft(atom, key, bits["far"])) for atom in crisp(data)]
            if lay.name != "v1":
                classes = lay.surround(key, known)
                level = [levelled(lay.soft(atom, key, bits["far"]), classes) for atom in crisp(data)]
                tries = tries + level if key == "mid" else level
        known[key] = bits[key]
        out[key] = min(float(((v[:used] > 0) != bits[key][:used]).mean()) for v in tries)
    return out


def measure(image):
    """Every label whose far layer verifies: layout, test ID, width and raw error rates."""
    table, seen = layouts(), []
    for corners, sides in quads(image)[:400]:
        centre = corners.mean(0)
        if any(np.linalg.norm(centre - other) < .25*sides.mean() for other in seen) or not framed(image, corners):
            continue
        for name in SHOWN:
            lay = table[name]
            size = lay.T*PX
            target = np.float32([[0, 0], [size, 0], [size, size], [0, size]]) - .5
            flat = cv.warpPerspective(image, cv.getPerspectiveTransform(corners, target), (size, size))
            atoms = flat.reshape(lay.T, PX, lay.T, PX).mean((1, 3))
            result = decode(lay, atoms, True)
            if not result:
                continue
            truth = next((t for t in (payloads(lay, seed) for seed in SEEDS) if t["far"] == result["far"]), None)
            if truth is None:
                continue
            seen.append(centre)
            mask = finder(lay.T)
            turn = int(np.argmin([np.rot90(atoms, t)[mask].mean() for t in range(4)]))
            yield name, round(float(sides.mean()), 1), errors(lay, np.rot90(atoms, turn), truth), "+".join(result)
            break


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("photos", nargs="+")
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("photo layout square_px far_errors mid_errors near_errors layers".split())
    for path in args.photos:
        image = cv.imread(path, cv.IMREAD_GRAYSCALE)
        for name, width, rate, layers in measure(image):
            writer.writerow((Path(path).name, name, width, *(f"{rate[k]:.3f}" if k in rate else "" for k in ("far", "mid", "near")), layers))
            sys.stdout.flush()


if __name__ == "__main__":
    main()
