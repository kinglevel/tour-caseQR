"""Projected-size test for an iPhone 16 Pro profile. Simulates an isolated crop."""
import argparse
import csv
from math import hypot
import sys
import cv2 as cv
import numpy as np
from distance import N, K, MARGIN, locate, marked
from probe import fixture, render, read

# Equivalent focal lengths (mm), assumed full-width still raster sizes.
LENSES = {"0.5x": (13,8064), "1x": (24,8064), "5x": (120,4032)}
MODES = {"video4K":3840,"still12":4032,"still24":5712,"still48":8064}


def active_px(lens, mode, metres=5, mm=200):
    focal, maximum = LENSES[lens]
    width = MODES[mode]
    if width > maximum or (mode == "still24" and lens != "1x"):
        raise ValueError("Unsupported profile combination")
    # 4:3 image diagonal equals 1.25 times its width. Assume 16:9 video crops vertically.
    focal_pixels = focal * 1.25 * width / hypot(36,24)
    return focal_pixels * mm * N / (N+2*MARGIN) / (1000*metres)


def run(trials, retry=True):
    out = csv.writer(sys.stdout,lineterminator="\n")
    out.writerow("lens mode distance_m view active_px trials identity both wrong".split())
    pairs = [fixture(i+5000) for i in range(trials)]
    frames = [marked(pair) for pair in pairs]
    for lens in LENSES:
        for mode in MODES:
            try:
                active_px(lens,mode)
            except ValueError:
                continue
            distances = [15,12,10,8,6,5,4,3,2] if lens != "5x" else [15,10,5]
            for metres in distances:
                width = active_px(lens,mode,metres)
                for view in (["flat","tilted","motion"] if metres in (5,10,15) else ["flat"]):
                    correct = both = wrong = 0
                    for i,pair in enumerate(pairs):
                        rng = np.random.default_rng(i+6000)
                        image = render(frames[i],width,rng,view=="tilted")
                        if view == "motion":
                            image = cv.blur(image,(5,1))
                        result = read(image,K,locate,retry=retry)
                        correct += result[0]==pair[0]
                        both += result==pair
                        wrong += any(r is not None and r!=p for r,p in zip(result,pair))
                    out.writerow([lens,mode,metres,view,round(width,2),trials,correct,both,wrong])
                    sys.stdout.flush()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=30)
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()
    run(args.trials, not args.baseline)
