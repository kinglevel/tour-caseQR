"""Experimental single-frame marker. Synthetic payloads, not an optical standard."""
import argparse
from pathlib import Path
import cv2 as cv
import numpy as np
from reedsolo import RSCodec, ReedSolomonError
from zlib import crc32

N = 37
COARSE, FINE = RSCodec(80), RSCodec(80)


def fixture(seed):
    rng = np.random.default_rng(seed)
    uid = rng.bytes(16)
    def layer(tag, size):
        body = b"CASEQR" + bytes([tag]) + uid + rng.bytes(size - 27)
        return body + crc32(body).to_bytes(4, "big")
    return layer(1, 40), layer(65, 160)


def bits(codec, payload):
    return np.unpackbits(np.frombuffer(codec.encode(payload), dtype=np.uint8))


def marker(pair, k):
    # k=2 gives a quadrant, k=3 gives a single corner dot.
    coarse = bits(COARSE, pair[0])
    fine = bits(FINE, pair[1]).reshape(-1, 2)
    if len(coarse) != 960 or fine.shape != (960, 2):
        raise ValueError("Expected 40 and 160 bytes")
    tiles = np.broadcast_to(coarse[:, None, None], (960, k, k)).copy()
    tiles[np.arange(960), fine[:, 0]*(k-1), fine[:, 1]*(k-1)] ^= 1
    field = np.zeros((961, k, k), np.uint8)
    field[:-1] = tiles
    field = field.reshape(31, 31, k, k).transpose(0, 2, 1, 3).reshape(31*k, 31*k)
    frame = np.zeros((N*k, N*k), np.uint8)
    frame[k:-k, k:-k] = 1
    frame[3*k:-3*k, 3*k:-3*k] = field
    return frame * 255


def refine(src, contour):
    """Fit the four outside edges, ignoring corner pixels distorted by blur."""
    points = contour.reshape(-1, 2)
    lines = []
    for a,b in zip(src,np.roll(src,-1,axis=0)):
        v = (b-a) / np.linalg.norm(b-a)
        n = np.array([v[1],-v[0]])
        t = ((points-a) @ v) / np.linalg.norm(b-a)
        valid = (t > .08) & (t < .92) & (abs((points-a) @ n) < 2)
        if valid.sum() < 5:
            return src
        dx,dy,x,y = cv.fitLine(points[valid],cv.DIST_L2,0,.01,.01).ravel()
        normal = np.array([dy,-dx])
        if n @ normal < 0:
            normal *= -1
        lines.append([*normal,normal @ [x,y]+.5])
    result = []
    for i in range(4):
        pair = np.array([lines[i-1],lines[i]])
        if abs(np.linalg.det(pair[:,:2])) < .1:
            return src
        result.append(np.linalg.solve(pair[:,:2],pair[:,2]))
    return np.float32(result)


def candidates(image, *, nested=False):
    # Locate an isolated dark perimeter without passing render coordinates to the reader.
    _, mask = cv.threshold(image, 0, 255, cv.THRESH_BINARY_INV | cv.THRESH_OTSU)
    mode = cv.RETR_LIST if nested else cv.RETR_EXTERNAL
    contours = cv.findContours(mask, mode, cv.CHAIN_APPROX_NONE)[0]
    for contour in sorted(contours, key=cv.contourArea, reverse=True)[:24 if nested else 3]:
        if cv.contourArea(contour) < 400:
            continue
        hull = cv.convexHull(contour)
        quad = cv.approxPolyDP(hull, 0.02*cv.arcLength(hull, True), True)
        if len(quad) != 4 or not cv.isContourConvex(quad):
            continue
        src = cv.convexHull(quad, clockwise=False).reshape(4, 2).astype(np.float32)
        src = refine(src, contour)
        size = N*12
        dst = np.float32([[0,0],[size,0],[size,size],[0,size]]) - .5
        rect = cv.warpPerspective(image, cv.getPerspectiveTransform(src, dst), (size, size))
        yield src, rect


def sample(image):
    for _, rect in candidates(image):
        yield rect


def recover(stream, codec, tag):
    raw = np.packbits(stream).tobytes()
    # Fast reject rotations via header distance before correction.
    if sum((a ^ b).bit_count() for a,b in zip(raw, b"CASEQR")) > 14:
        return None
    try:
        body = bytes(codec.decode(raw)[0])
    except (ReedSolomonError, IndexError):
        return None
    if body[:7] == b"CASEQR" + bytes([tag]) and crc32(body[:-4]) == int.from_bytes(body[-4:], "big"):
        return body


def sharpened_signs(rect, turn):
    """Retry coarse decoding with centre samples and local neighbour suppression."""
    grid = np.rot90(rect,turn).reshape(N,12,N,12).transpose(0,2,1,3)
    v = grid[:,:,4:8,4:8].mean((2,3)) - 127
    near = sum(np.roll(v,shift,axis) for axis in (0,1) for shift in (-1,1))
    return (v - .21*near)[3:-3,3:-3].ravel()[:-1] > 0


def read(image, k, finder=None, retry=False):
    for rect in sample(image):
        result = read_rect(rect, k, finder, retry)
        if result[0] is not None:
            return result
    return None, None


def read_rect(rect, k, finder=None, retry=False, *, fine_mask=None):
    """Read one rectified candidate. Only the optical lab supplies a mask."""
    field = rect[36:-36,36:-36]
    for turn in (finder(rect) if finder else range(4)):
        tiles = np.rot90(field, turn).reshape(31,12,31,12).transpose(0,2,1,3).reshape(961,12,12)[:-1]
        sign = tiles.mean((1,2)) > 127
        identity = recover(sign, COARSE, 1)
        if identity is None and retry:
            sign = sharpened_signs(rect,turn)
            identity = recover(sign, COARSE, 1)
        if identity is None:
            continue
        edge = 12//k
        corners = np.stack([tiles[:,y:y+edge,x:x+edge].mean((1,2))
                            for y in (0,12-edge) for x in (0,12-edge)], axis=1)
        index = np.where(sign[:,None], -corners, corners).argmax(1)
        if fine_mask is not None:
            index ^= fine_mask
        detail = recover(np.column_stack((index//2,index%2)).ravel(), FINE, 65)
        if detail and detail[7:23] != identity[7:23]:
            detail = None
        return identity, detail
    return None, None


def render(frame, width, rng, oblique):
    # Supersample before sensor blur and noise. Width excludes the white margin.
    angle = rng.uniform(-np.pi, np.pi)
    c, s = np.cos(angle), np.sin(angle)
    pts = np.float32([[-.5,-.5],[.5,-.5],[.5,.5],[-.5,.5]])
    if oblique:
        pts[:,0] *= .65
        pts /= 1 + .25*pts[:,0:1]
    pts = pts @ np.array([[c,s],[-s,c]]) * width
    size = int(width*1.7 + 16)
    pts += size/2 + rng.uniform(-.5,.5,2)
    src = np.float32([[0,0],[1,0],[1,1],[0,1]])*len(frame) - .5
    warp = cv.getPerspectiveTransform(src, np.float32(pts*3-.5))
    high = cv.warpPerspective(frame, warp, (3*size,3*size), flags=cv.INTER_NEAREST, borderValue=255)
    image = cv.resize(high, (size,size), interpolation=cv.INTER_AREA)
    image = cv.GaussianBlur(image, (5,5), .7)
    return np.clip(image + rng.normal(0, 5, image.shape),0,255).astype(np.uint8)


def degrade(frame, mode):
    if mode == "scuffed":
        frame = frame.copy()
        side = len(frame)
        frame[side//4:3*side//4, side//2:side//2+side//20] = 255
    if mode == "border":
        frame = frame.copy()
        side = len(frame)
        frame[:side//10, side//3:side//2] = 255
    return frame


def benchmark(count):
    print("pattern,view,nominal_px,trials,identity_exact,both_exact,wrong_accepted")
    for k in (2,3):
        for mode in ("flat","tilted","motion","scuffed","border"):
            for width in (74,111,148,222,296,444):
                found = both = wrong = 0
                for seed in range(count):
                    rng = np.random.default_rng(seed+1000)
                    pair = fixture(seed)
                    frame = degrade(marker(pair,k), mode)
                    image = render(frame, width, rng, mode == "tilted")
                    if mode == "motion":
                        image = cv.blur(image, (5,1))
                    result = read(image, k)
                    found += result[0] == pair[0]
                    both += result == pair
                    wrong += any(r is not None and r != p for r,p in zip(result,pair))
                print(k, mode, width, count, found, both, wrong, sep=",", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=20)
    parser.add_argument("--sample", type=Path)
    args = parser.parse_args()
    if args.sample:
        frame = np.pad(marker(fixture(0),3),12,constant_values=255)
        if not cv.imwrite(str(args.sample), np.repeat(np.repeat(frame,8,axis=0),8,axis=1)):
            raise OSError("Could not save sample")
    benchmark(args.trials)
