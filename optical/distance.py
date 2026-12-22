"""15 m test, 200 mm square including four cells of white margin per side."""
import argparse
from math import radians, tan
from pathlib import Path
import cv2 as cv
import numpy as np
from probe import N, fixture, marker, render, read

K = 3
MARGIN = 4


def projected_px(horizontal, fov, mm=200, distance_mm=15000):
    return horizontal * mm * N / (N+2*MARGIN) / (2*distance_mm*tan(radians(fov)/2))


def finder_mask():
    # One long L and three pairs of short tabs entirely inside the perimeter.
    mask = np.zeros((N,N), bool)
    mask[1,1:9] = mask[1:9,1] = True
    for side in range(1,4):
        face = np.rot90(mask,side)
        face[1,3:6] = face[3:6,1] = True
    return mask


def marked(pair):
    frame = marker(pair,K)
    frame[np.repeat(np.repeat(finder_mask(), K, 0), K, 1)] = 0
    return frame


def locate(rect):
    means = rect.reshape(N,12,N,12).mean((1,3))
    mask = finder_mask()
    scores = [np.rot90(means,t)[mask].mean() for t in range(4)]
    return np.argsort(scores)


def printable(path):
    frame = np.pad(marked(fixture(0)),K*MARGIN,constant_values=255)
    size = len(frame)
    pixels = ''.join(f'M{x} {y}h1v1h-1z' for y,x in zip(*np.where(frame==0)))
    path.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="200mm" height="200mm" viewBox="0 0 {size} {size}"><title>CaseQR synthetic optical test only</title><rect width="100%" height="100%" fill="white"/><path fill="black" d="{pixels}"/></svg>\n')
    if not cv.imwrite(str(path.with_suffix(".png")),np.repeat(np.repeat(frame,6,0),6,1)):
        raise OSError("Preview failed")


def run(trials):
    print("horizontal_px,hfov_deg,active_px,view,frame,trials,identity,both,wrong")
    for horizontal, fov in [(3840,60),(3840,30),(3840,25),(3840,20),(3840,16),(3840,12),(7680,60)]:
        width = projected_px(horizontal, fov)
        for mode in ("flat","tilted","motion"):
            for enhanced in (False,True):
                correct = both = wrong = 0
                for seed in range(trials):
                    pair = fixture(seed)
                    rng = np.random.default_rng(seed+3000)
                    frame = marked(pair) if enhanced else marker(pair,K)
                    image = render(frame,width,rng,mode=="tilted")
                    if mode == "motion":
                        image = cv.blur(image,(5,1))
                    result = read(image,K,locate if enhanced else None)
                    correct += result[0]==pair[0]
                    both += result==pair
                    wrong += any(v is not None and v!=p for v,p in zip(result,pair))
                print(horizontal,fov,round(width,2),mode,"tabs" if enhanced else "plain",
                      trials,correct,both,wrong,sep=",",flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=30)
    parser.add_argument("--print-test",type=Path)
    args = parser.parse_args()
    if args.print_test:
        printable(args.print_test)
    if args.trials:
        run(args.trials)
