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
