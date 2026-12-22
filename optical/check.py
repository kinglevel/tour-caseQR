"""Smoke tests for the optical experiment. Run in its optional virtual environment."""
from pathlib import Path
import cv2 as cv
import numpy as np
from probe import fixture, marker, read, degrade

pair = fixture(0)
assert read(cv.imread(str(Path(__file__).with_name("sample.png")), 0), 3) == pair
for k in (2, 3):
    for mode in ("flat", "border"):
        frame = np.pad(degrade(marker(pair, k), mode), k*4, constant_values=255)
        image = np.repeat(np.repeat(frame, 6, 0), 6, 1)
        for turn in range(4):
            assert read(np.rot90(image,turn).copy(), k) == pair
    mismatch = marker((pair[0], fixture(1)[1]), k)
    image = cv.resize(np.pad(mismatch,k*4,constant_values=255),None,fx=6,fy=6,
                      interpolation=cv.INTER_NEAREST)
    assert read(image, k) == (pair[0], None)
    assert read(np.full_like(image, 255), k) == (None, None)
print("Optical smoke checks passed")

# Exercise actual v1 frames separately from the randomized optical stress fixtures.
import json
from distance import locate, marked
labels = json.loads((Path(__file__).resolve().parents[1] / "vectors.json").read_text(encoding="utf-8"))
for row in labels["labels"].values():
    pair = tuple(bytes.fromhex(row[key]) for key in ("coarse", "fine"))
    frame = np.pad(marked(pair), 12, constant_values=255)
    image = np.repeat(np.repeat(frame, 5, 0), 5, 1)
    assert read(image, 3, locate) == pair
print("Binary vector optical round trips passed")

# Benchmark sanity checks. Success on harder scenes is measured separately.
from warehouse import MODES, crop_diagnostic, scene, score

for mode in MODES:
    image, targets = scene(mode, 2026, 0)
    scenes, total, located, coarse, both, wrong = score(image, targets)
    assert scenes == 1 and total == (3 if mode == "multiple" else 1)
    assert 0 <= both <= coarse <= total and 0 <= located <= total and not wrong
    if mode == "control":
        assert located == both == 1
        # A correctly read object absent from the answer key must count as wrong.
        other = scene(mode, 2026, 1)[1]
        assert score(image, other)[3:] == (0, 0, 1)
        assert np.array_equal(image, scene(mode, 2026, 0)[0])
    if mode == "multiple":
        assert located == 3 and both >= 1
        assert crop_diagnostic(image, targets) == 3
for trial in range(3):
    assert score(*scene("rotation", 2026, trial))[2:] == (1, 1, 1, 0)
print("Warehouse benchmark controls, scoring and rotations passed.")

# The experimental three-layer carrier with actual v2 frames.
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import layered
from probe import candidates
from caseqr.v2 import decode_label

assert layered.T == 118 and [sum(layered.SIZES[key]) * 8 for key in layered.SIZES] == [400, 400, 1600]
assert not layered.MASKS["far"].any() and 150 < layered.MASKS["middle"].sum() < 250
assert bytes(np.packbits(layered.MASKS["middle"][:16])) == bytes([0x92, 0xA6])
for key, row in labels["v2"].items():
    frames = tuple(bytes.fromhex(row[name]) for name in ("identity", "middle", "near"))
    grid = layered.marker(frames)
    data = grid[layered.EDGE:-layered.EDGE, layered.EDGE:-layered.EDGE]
    # The signature and version are readable from the centre of the first 56 far cells.
    assert np.packbits(data[2::5, 2::5].ravel()[:56] > 0).tobytes() == b"CASEQR\x02"
    # Padding does not print as solid areas.
    assert .35 < (data == 0).mean() < .65
    image = np.pad(grid, 12, constant_values=255).repeat(5, 0).repeat(5, 1)
    for turn in range(4):
        view = np.rot90(image, turn).copy()
        corners = next(candidates(view))[0]
        assert layered.read(view, corners) == frames
        assert layered.read(view, corners, soft=False) == frames
    decode_label(*frames)
    # A strap across the label loses detail before it loses the identity, and never invents data.
    covered = image.copy()
    covered[200:250, 80:-80] = 255
    result = layered.read(covered, next(candidates(covered))[0])
    assert result[0] == frames[0] and all(a in (None, b) for a, b in zip(result, frames))
    # Frames from another label are refused by the chained checksum.
    other = tuple(bytes.fromhex(labels["v2"]["full" if key != "full" else "trunk"][name]) for name in ("identity", "middle", "near"))
    mixed = layered.marker((frames[0], other[1], other[2]))
    view = np.pad(mixed, 12, constant_values=255).repeat(5, 0).repeat(5, 1)
    assert layered.read(view, next(candidates(view))[0]) == (frames[0], None, None)
blank = np.full((700, 700), 255, np.uint8)
blank[100:600, 100:600] = 0
assert layered.read(blank, next(candidates(blank))[0]) == (None, None, None)
assert layered.decode(np.random.default_rng(1).uniform(0, 255, (layered.T, layered.T))) == (None, None, None)
print("Three-layer carrier round trips, signature, damage and mismatch checks passed.")
