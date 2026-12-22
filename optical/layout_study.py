"""Paired simulations only. These alternate layouts are never issued by the app."""
import argparse
import csv
import json
from pathlib import Path
import sys
import cv2 as cv
import numpy as np
from distance import K, finder_mask, marked
from probe import N, sample, read_rect, render

# Two bits per corner. Keep all seven header bytes visible in both streams.
MASK = np.random.default_rng(746).integers(0, 4, 960, dtype=np.int64)
MASK[:28] = 0


def layout(pair, whiten, longer):
    grid = marked(pair)
    finder = finder_mask()
    if longer:
        finder[1, 1:15] = finder[1:15, 1] = True
        grid[finder.repeat(K, 0).repeat(K, 1)] = 0
    if whiten:
        # Flip tile axes to XOR its two corner bits, preserving the centre.
        tiles = grid[9:-9, 9:-9].reshape(31, 3, 31, 3).transpose(0, 2, 1, 3)
        mask = np.append(MASK, 0).reshape(31, 31)
        for code in (1, 2, 3):
            selected = tiles[mask == code]
            if code & 1:
                selected = selected[:, :, ::-1]
            if code & 2:
                selected = selected[:, ::-1, :]
            tiles[mask == code] = selected
    return grid, finder


def trial(image, finder, whiten, pair):
    first = coarse = both = bad = 0
    for rect in sample(image):
        means = rect.reshape(N, 12, N, 12).mean((1, 3))
        order = np.argsort([np.rot90(means, i)[finder].mean() for i in range(4)])
        for rank, turn in enumerate(order):
            decoded = read_rect(rect, K, lambda _: [turn], True,
                                fine_mask=MASK if whiten else None)
            if decoded[0] is None:
                continue
            coarse = int(decoded[0] == pair[0])
            first = int(rank == 0 and coarse)
            both = int(decoded == pair)
            bad = int(not coarse or (decoded[1] is not None and not both))
            return first, coarse, both, bad
    return first, coarse, both, bad


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=100)
    args = parser.parse_args()
    if args.trials < 1:
        parser.error("Use positive trials")
    rows = json.loads((Path(__file__).resolve().parents[1] / "vectors.json").read_text())["labels"]
    pairs = [tuple(bytes.fromhex(r[k]) for k in ("coarse", "fine")) for r in rows.values()]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("condition", "width", "whitening", "long_L", "trials",
                     "first_rotation_exact", "coarse_exact", "both_exact", "wrong",
                     "both_gained", "both_lost"))
    for mode, width in [("flat", 148), ("flat", 166), ("flat", 185), ("flat", 222), ("oblique", 185), ("oblique", 205), ("oblique", 222),
                        ("oblique", 296), ("ink_spread", 185), ("ink_spread", 296), ("worn_finder", 222)]:
        for whiten, longer in [(False, False), (True, False), (False, True), (True, True)]:
            scores = []
            for i in range(args.trials):
                pair = pairs[i % len(pairs)]
                grid, finder = layout(pair, whiten, longer)
                if mode == "worn_finder":
                    grid[3:6, 3:27] = grid[3:27, 3:6] = 255
                image = render(grid, width, np.random.default_rng(i + 510),
                               mode == "oblique")
                if mode == "ink_spread":
                    image = cv.erode(image, np.ones((2, 2), np.uint8))
                scores.append(trial(image, finder, whiten, pair))
            hits = np.array(scores)[:, 2].astype(bool)
            if not (whiten or longer):
                baseline = hits
            writer.writerow((mode, width, int(whiten), int(longer), args.trials,
                             *np.sum(scores, axis=0), sum(hits & ~baseline), sum(baseline & ~hits)))


if __name__ == "__main__":
    main()
