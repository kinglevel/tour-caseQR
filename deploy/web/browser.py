import sys
sys.path.insert(0, "/site/app")
import labels
import decode
import json
import cv2 as cv
import numpy as np


def generate(request):
    return json.dumps(labels.handle(json.loads(request)), allow_nan=False)


def grey(width, height, rgba):
    pixels = np.frombuffer(rgba.to_py(), np.uint8).reshape(height, width, 4)
    return cv.cvtColor(pixels, cv.COLOR_RGBA2GRAY)


def scan(width, height, rgba, symbols, full_width=0, full_height=0, full=None):
    # `full` is the picture before it was reduced, so distant labels are read from its pixels.
    image = grey(width, height, rgba)
    original = grey(full_width, full_height, full) if full is not None else None
    return json.dumps(decode.scan(image, map(bytes, json.loads(symbols)), original), allow_nan=False)


labels.render(labels.templates()[0])
