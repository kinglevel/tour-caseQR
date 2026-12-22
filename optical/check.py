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
