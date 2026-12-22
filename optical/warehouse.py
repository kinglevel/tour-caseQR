"""Reproducible, synthetic CaseQR camera trials. Run from the repository root."""
import argparse
import csv
import json
from pathlib import Path
import sys
from uuid import UUID

import cv2 as cv
import numpy as np
from distance import K, locate, marked
from probe import candidates, read

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from caseqr import Body, decode_pair, encode_pair

MODES = ("control", "perspective", "low_resolution", "shadow", "scuffs",
         "obstruction", "multiple", "rotation", "dark_surround")
FIELDS = ("scenes", "markers", "located", "identity_exact", "both_exact", "wrong_accepted")


def asset(rng):
    kind, department, name = [
        ("rack", "audio", "RF BAY"), ("trunk", "lighting", "BEAM SET"),
        ("trunk", "video", "LED TILE"), ("rack", "power", "DISTRO"),
    ][rng.integers(4)]
    return encode_pair(uuid=str(UUID(bytes=rng.bytes(16), version=4)),
                       name=f"{name} {rng.integers(100, 1000)}", department=department,
                       object_type=kind, construction=kind, body=Body("cuboid"),
                       axes=[f"{v} mm" for v in rng.integers([500, 350, 450], [1100, 750, 950])],
                       openings=[(1, 1), (2, 1)] if kind == "rack" else [(5, 2)])


def scene(mode, seed, trial):
    rng = np.random.default_rng([seed, MODES.index(mode), trial])
    count = 3 if mode == "multiple" else 1
    width = 148 if mode == "low_resolution" else 444
    side = width + width // 3
    scale = 2
    plane = np.full((side * scale, count * side * scale),
                    32 if mode == "dark_surround" else 228, np.uint8)
    targets = []
    for i in range(count):
        pair = asset(rng)
        tile = np.pad(marked(pair), 1, constant_values=255)
        if mode == "rotation":
            tile = np.rot90(tile, (trial + 1) % 3 + 1).copy()
        quad = np.float32([[0, 0], [1, 0], [1, 1], [0, 1]]) - .5
        if mode == "perspective":
            quad[:, 0] *= rng.uniform(.52, .78)
            quad /= 1 + .42 * quad[:, 0:1]
        quad *= width
        centre = np.float32([side * (i + .5), side / 2]) + rng.uniform(-3, 3, 2)
        quad += centre
        targets.append((quad, pair))
        src = np.float32([[.5, .5], [111.5, .5], [111.5, 111.5], [.5, 111.5]])
        transform = cv.getPerspectiveTransform(src, quad * scale - .5)
        cv.warpPerspective(tile, transform, plane.shape[::-1], dst=plane,
                           flags=cv.INTER_NEAREST, borderMode=cv.BORDER_TRANSPARENT)
        if mode == "scuffs":
            for _ in range(6):
                a, b = ((centre + rng.uniform(-.45, .45, (2, 2)) * width) * scale).astype(int)
                cv.line(plane, a, b, 240, int(rng.integers(2, 6)) * scale)
        if mode == "obstruction":
            x, y = centre * scale
            w = width * scale
            x += rng.uniform(-.25, .25) * w
            cv.rectangle(plane, (int(x), int(y - .27*w)),
                         (int(x + .14*w), int(y + .27*w)), 192, -1)

    image = cv.resize(plane, (side * count, side), interpolation=cv.INTER_AREA)
    image = cv.GaussianBlur(image, (5, 5), .7).astype(float)
    if mode == "shadow":
        y, x = np.indices(image.shape)
        edge = x + .32*y - rng.uniform(.5, .78)*side
        image *= .25 + .46 / (1 + np.exp(-edge/12))
    image += rng.normal(0, 5, image.shape)
    return np.clip(image, 0, 255).astype(np.uint8), targets


def score(image, targets):
    # Match candidate polygons to target outlines once. Never give these to read().
    remaining = list(range(len(targets)))
    for quad, _ in candidates(image):
        for i in remaining:
            target = targets[i][0]
            overlap = cv.intersectConvexConvex(quad, target)[0]
            union = cv.contourArea(quad) + cv.contourArea(target) - overlap
            if union > 0 and overlap / union >= .8:
                remaining.remove(i)
                break
    expected = [pair for _, pair in targets]
    pair = read(image, K, locate, retry=True)
    identity = pair[0] in [p[0] for p in expected]
    both = pair in expected
    wrong = (pair[0] is not None and not identity) or (pair[1] is not None and not both)
    return (1, len(targets), len(targets) - len(remaining), int(identity), int(both), int(wrong))


def crop_diagnostic(image, targets):
    """Use known target locations for diagnosis only. Never count as detection."""
    hits = 0
    for quad, expected in targets:
        x, y = quad.min(axis=0).round().astype(int)
        right, bottom = quad.max(axis=0).round().astype(int)
        crop = image[max(0, y-2):bottom+2, max(0, x-2):right+2]
        hits += int(read(crop, K, locate, retry=True) == expected)
    return hits


def scanner_score(image, targets):
    from app.decode import scan
    expected = {a.hex(): b.hex() for _, (a, b) in targets}
    identities, complete = set(), set()
    wrong = False
    for hit in scan(image):
        key = hit.get("coarse")
        if key not in expected:
            wrong = True
            continue
        identities.add(key)
        if "fine" in hit:
            if hit["fine"] == expected[key]:
                complete.add(key)
            else:
                wrong = True
    return len(identities), len(complete), int(wrong)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=30)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--export", type=Path, help="Write first trial PNGs and separate answer key")
    parser.add_argument("--diagnose-crops", action="store_true",
                        help="Also test known-location crops separately from blind reads")
    parser.add_argument("--scanner", action="store_true",
                        help="Also compare the application scanner with the single-read baseline")
    args = parser.parse_args()
    if args.trials < 1 or args.seed < 0:
        parser.error("Use positive trials and a nonnegative seed")
    if args.export:
        args.export.mkdir(parents=True, exist_ok=False)
    writer = csv.writer(sys.stdout, lineterminator="\n")
    fields = FIELDS + (("known_crop_both_exact",) if args.diagnose_crops else ())
    if args.scanner:
        fields += ("scanner_identity", "scanner_both", "scanner_wrong")
    writer.writerow(("condition", *fields))
    answers = {}
    for number, mode in enumerate(MODES, 1):
        totals = np.zeros(len(fields), dtype=int)
        for trial in range(args.trials):
            # Include an upside-down example in the first exported trial.
            image, targets = scene(mode, args.seed, trial)
            result = score(image, targets)
            if args.diagnose_crops:
                result += (crop_diagnostic(image, targets),)
            if args.scanner:
                result += scanner_score(image, targets)
            totals += result
            if args.export and trial == 0:
                path = args.export / f"{number}.png"
                if not cv.imwrite(str(path), image):
                    raise OSError(path)
                answers[path.name] = {"condition": mode, "records": [
                    {**decode_pair(*pair), "coarse": pair[0].hex(), "fine": pair[1].hex()}
                    for _, pair in targets]}
        writer.writerow((mode, *totals))
    if args.export:
        from dataclasses import asdict
        (args.export / "answers.json").write_text(json.dumps(answers, default=asdict, indent=2)+"\n")


if __name__ == "__main__":
    main()
