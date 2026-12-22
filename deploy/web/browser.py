import sys
sys.path.insert(0, "/site/app")
import labels
import decode
import json
import cv2 as cv
import numpy as np


def generate(request):
    return json.dumps(labels.handle(json.loads(request)), allow_nan=False)


def scan(width, height, rgba, symbols):
    pixels = np.frombuffer(rgba.to_py(), np.uint8).reshape(height, width, 4)
    image = cv.cvtColor(pixels, cv.COLOR_RGBA2GRAY)
    return json.dumps(decode.scan(image, map(bytes, json.loads(symbols))), allow_nan=False)


labels.render(labels.templates()[0])
