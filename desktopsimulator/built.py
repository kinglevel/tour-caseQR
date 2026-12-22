"""The carriers the app prints, with three demonstration records, for the desktop simulator.

`caseqr1` is the version 1 carrier and `caseqr2` the three-layer version 2 carrier. Test IDs
A, B and C are the published trunk, full and custom example records.
"""
from pathlib import Path
import sys
import cv2 as cv
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "optical")]
from caseqr import encode_pair
from caseqr.v2 import encode_label
from distance import K, locate, marked
import layered
from probe import N, read_rect
from tools.vectors import examples

NAMES = ("caseqr1", "caseqr2")
ATOMS = {"caseqr1": N*K, "caseqr2": layered.T}
LAYERS = {"caseqr1": ("far", "near"), "caseqr2": ("far", "mid", "near")}
KEYS = {"A": "trunk", "B": "full", "C": "custom"}


def frames(name, ident):
    fields = examples()[KEYS[ident]]
    return encode_pair(**fields) if name == "caseqr1" else encode_label(**fields)


def marker(name, ident):
    return marked(frames(name, ident)) if name == "caseqr1" else layered.marker(frames(name, ident))


def read(image, corners):
    """Layout, test ID, verified layers and whether anything read differs from what was shown."""
    size = N*12
    target = np.float32([[0, 0], [size, 0], [size, size], [0, size]]) - .5
    rect = cv.warpPerspective(image, cv.getPerspectiveTransform(corners, target), (size, size))
    for name, result in (("caseqr1", read_rect(rect, K, locate, retry=True)), ("caseqr2", layered.read(image, corners))):
        if result[0] is None:
            continue
        ident = next((i for i in KEYS if frames(name, i)[0] == result[0]), None)
        truth = frames(name, ident) if ident else (None,)*len(result)
        layers = [layer for layer, frame in zip(LAYERS[name], result) if frame is not None]
        wrong = any(frame is not None and frame != expected for frame, expected in zip(result, truth))
        return name, ident or "unknown", layers, wrong
    return None
