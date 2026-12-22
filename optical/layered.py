"""Experimental three-layer carrier for CaseQR v2 frames. See v2-carrier.md for the mapping.

The far layer uses whole cells and holds the identity frame. The middle layer uses one 2 x 2
block in every cell and the near layer four single atoms. Each layer has its own Reed-Solomon
block, so each one reads or fails on its own.
"""
from zlib import crc32
import cv2 as cv
import numpy as np
from reedsolo import RSCodec, ReedSolomonError

PERIMETER, BAND, CELLS, CELL, PX = 3, 6, 20, 5, 4
EDGE = PERIMETER + BAND
A = CELLS*CELL                 # data atoms per side
T = A + 2*EDGE                 # atoms per side including the perimeter
HEAD = b"CASEQR\x02"
SIZES = {"far": (28, 22), "middle": (35, 15), "near": (132, 68)}      # frame bytes, parity bytes
SEEDS = {"middle": 0x4D49, "near": 0x4E45}
MIDDLE_BLOCK = (0, 0)                                  # top-left atom of the 2 x 2 block in a cell
NEAR_ATOMS = ((0, 4), (4, 0), (4, 4), (4, 2))          # row, column in a cell, in bit order
DEPTH = 40                                             # least reliable positions searched by the soft decoder


def finder():
    """A long L at one corner and paired tabs at the other three, inside the white band."""
    mask = np.zeros((T, T), bool)
    mask[3:6, 3:27] = mask[3:27, 3:6] = True
    for side in range(1, 4):
        face = np.rot90(mask, side)
        face[3:6, 9:18] = face[9:18, 3:6] = True
    return mask


def _owners():
    cell = np.arange(CELLS*CELLS).reshape(CELLS, CELLS).repeat(CELL, 0).repeat(CELL, 1)
    y, x = np.mgrid[:A, :A] % CELL
    far, middle, near = cell.copy(), np.full((A, A), -1), np.full((A, A), -1)
    top, left = MIDDLE_BLOCK
    block = (y >= top) & (y < top + 2) & (x >= left) & (x < left + 2)
    middle[block] = cell[block]
    far[block] = -1
    for index, (row, column) in enumerate(NEAR_ATOMS):
        atom = (y == row) & (x == column)
        near[atom] = cell[atom]*len(NEAR_ATOMS) + index
        far[atom] = -1
    core = np.where((y == CELL//2) & (x == CELL//2), cell, -1)
    return {"far": far, "middle": middle, "near": near, "core": core}


OWNERS = _owners()
FINDER = finder()
ELEMENTS = {"far": CELLS*CELLS, "core": CELLS*CELLS, "middle": CELLS*CELLS, "near": CELLS*CELLS*len(NEAR_ATOMS)}


def whitening(key):
    """Fixed pseudo-random bits that keep padded frames from printing as solid areas.

    A 16-bit Galois shift register: output the low bit, shift right, then XOR 0xB400 if the
    output was one. The far layer is not whitened, so its signature stays readable in the cells.
    """
    if key not in SEEDS:
        return np.zeros(ELEMENTS[key], np.uint8)
    state, out = SEEDS[key], np.empty(ELEMENTS[key], np.uint8)
    for index in range(len(out)):
        out[index] = state & 1
        state >>= 1
        if out[index]:
            state ^= 0xB400
    return out


MASKS = {key: whitening(key) for key in SIZES}


def codeword(key, frame):
    size, parity = SIZES[key]
    if len(frame) != size:
        raise ValueError(f"The {key} frame must be {size} bytes")
    return np.unpackbits(np.frombuffer(bytes(RSCodec(parity).encode(frame)), np.uint8)) ^ MASKS[key]


def marker(frames):
    """Black and white atoms, 0 and 255, for the identity, middle and near frames."""
    field = np.ones((A, A), np.uint8)
    for key, frame in zip(SIZES, frames):
        own = OWNERS[key]
        field[own >= 0] = codeword(key, frame)[own[own >= 0]]
    full = np.zeros((T, T), np.uint8)
    full[PERIMETER:-PERIMETER, PERIMETER:-PERIMETER] = 1
    full[FINDER] = 0
    full[EDGE:-EDGE, EDGE:-EDGE] = field
    return full*255


# Reading.

_TOUCH, _GENERATORS = {}, {}


def _soft(data, key):
    own = OWNERS[key]
    used = own >= 0
    count = np.bincount(own[used], minlength=ELEMENTS[key])
    return np.bincount(own[used], data[used], ELEMENTS[key]) / count


def _centred(values):
    low, high = np.percentile(values, (10, 90))
    return values - (low + high)/2


def _sharpened(values):
    """Cell values as measured, then with two strengths of neighbour suppression."""
    grid = np.pad(values.reshape(CELLS, CELLS), 1)
    near = grid[:-2, 1:-1] + grid[2:, 1:-1] + grid[1:-1, :-2] + grid[1:-1, 2:]
    return [values - strength*near.ravel() for strength in (0, .1, .21)]


def _crisp(data):
    level = data - data.mean()
    pad = np.pad(level, 1)
    near = pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:]
    return [level - strength*near for strength in (0, .1, .21)]


def _split(values):
    """Log-likelihood ratio of white against black from two clusters fitted to the values.

    Overexposure clips white, so the clusters have unequal spread and a midpoint misreads.
    """
    low, high = np.percentile(values, (10, 90))
    if high - low < 1e-9:
        return np.zeros_like(values)
    white = values > (low + high)/2
    for _ in range(6):
        white = values > (low + high)/2
        if white.all() or not white.any():
            break
        low, high = values[~white].mean(), values[white].mean()
    floor = .03*(high - low) + 1e-9
    dark = max(values[~white].std(), floor) if (~white).any() else floor
    light = max(values[white].std(), floor) if white.any() else floor
    ratio = ((values - low)/dark)**2/2 - ((values - high)/light)**2/2 + np.log(dark/light)
    return np.clip(ratio, -30, 30)


def _surround(key, known, bins=5):
    """Class of each element by the share of white among the decoded atoms that touch it."""
    size = ELEMENTS[key]
    white, count = np.zeros(size), np.zeros(size)
    for other, bits in known.items():
        if (key, other) not in _TOUCH:
            near, own = np.pad(OWNERS[other], 1, constant_values=-1), OWNERS[key]
            pairs = [(own[m], side[m]) for side in (near[:-2, 1:-1], near[2:, 1:-1], near[1:-1, :-2], near[1:-1, 2:])
                     for m in [(own >= 0) & (side >= 0)]]
            _TOUCH[key, other] = np.concatenate([a for a, _ in pairs]), np.concatenate([b for _, b in pairs])
        element, source = _TOUCH[key, other]
        white += np.bincount(element, bits[source], size)
        count += np.bincount(element, minlength=size)
    share = white / np.maximum(count, 1)
    return np.where(count > 0, np.minimum((share*bins).astype(int), bins - 1), bins//2)


def _levelled(values, classes):
    out = _split(values)
    for label in np.unique(classes):
        member = classes == label
        if member.sum() >= 40:
            out[member] = _split(values[member])
    return out


def _generator(key):
    """Binary generator matrix of the Reed-Solomon code, one row per message bit."""
    if key not in _GENERATORS:
        size, parity = SIZES[key]
        codec, message = RSCodec(parity), bytearray(size)
        rows = np.zeros((8*size, 8*(size + parity)), np.uint8)
        for index in range(8*size):
            message[index//8] = 0x80 >> (index % 8)
            rows[index] = np.unpackbits(np.frombuffer(bytes(codec.encode(message)), np.uint8))
            message[index//8] = 0
        _GENERATORS[key] = rows
    return _GENERATORS[key]


def _hard(key, llr):
    size, parity = SIZES[key]
    try:
        return bytes(RSCodec(parity).decode(np.packbits(llr > 0).tobytes())[0])
    except (ReedSolomonError, IndexError, ZeroDivisionError):
        return None


def _ordered(key, llr):
    """Ordered-statistics decoding. Returns the single most likely codeword, never a choice by CRC."""
    size, _ = SIZES[key]
    order = np.argsort(-np.abs(llr), kind="stable")
    rows = _generator(key)[:, order].copy()
    guess = (llr[order] > 0).astype(np.uint8)
    weight = np.abs(llr[order])
    pivots, row = [], 0
    for column in range(rows.shape[1]):
        hits = np.flatnonzero(rows[row:, column])
        if not len(hits):
            continue
        swap = hits[0] + row
        if swap != row:
            rows[[row, swap]] = rows[[swap, row]]
        others = rows[:, column].astype(bool)
        others[row] = False
        rows[others] ^= rows[row]
        pivots.append(column)
        row += 1
        if row == len(rows):
            break
    else:
        return None
    base = np.bitwise_xor.reduce(rows[guess[pivots] == 1], axis=0) if guess[pivots].any() else np.zeros_like(guess)
    differs = base ^ guess
    tail = rows[-DEPTH:]
    one = differs ^ tail
    two = one[:, None, :] ^ tail[None, :, :]
    costs = np.concatenate(([differs @ weight], one @ weight, (two @ weight).ravel()))
    best = int(costs.argmin())
    if best:
        differs = one[best - 1] if best <= len(tail) else two.reshape(-1, two.shape[-1])[best - 1 - len(tail)]
    word = np.empty_like(guess)
    word[order] = differs ^ guess
    return np.packbits(word[:8*size]).tobytes()


def _checked(frame, before=b""):
    return frame is not None and crc32(before + frame[:-4]) == int.from_bytes(frame[-4:], "big")


def _layer(key, data, known, before, soft):
    """Read one finer layer against the layers already decoded."""
    sign = 1 - 2*MASKS[key].astype(float)
    tries = [_levelled(_soft(atom, key), _surround(key, known)) for atom in _crisp(data)]
    if key == "middle":
        tries = [_centred(_soft(atom, key)) for atom in _crisp(data)] + tries
    for method in ((_hard, _ordered) if soft and key == "middle" else (_hard,)):
        for values in tries:
            frame = method(key, values*sign)
            if _checked(frame, before):
                return frame
    return None


def atoms(image, corners):
    """Mean brightness of every atom after rectifying the quadrilateral."""
    size = T*PX
    target = np.float32([[0, 0], [size, 0], [size, size], [0, size]]) - .5
    flat = cv.warpPerspective(image, cv.getPerspectiveTransform(np.float32(corners), target), (size, size))
    return flat.reshape(T, PX, T, PX).mean((1, 3))


def plausible(grid):
    """Cheap test before decoding: the finder must be darker than the rest of the white band.

    Returns the quarter turns, most likely first, or None. The perimeter is not tested, because
    at the smallest readable sizes it blurs into the white outside it.
    """
    band = np.ones((T, T), bool)
    band[EDGE:-EDGE, EDGE:-EDGE] = False
    band[:PERIMETER] = band[-PERIMETER:] = band[:, :PERIMETER] = band[:, -PERIMETER:] = False
    scores = [np.rot90(grid, turn)[FINDER].mean() for turn in range(4)]
    return np.argsort(scores) if grid[band].mean() - min(scores) > 15 else None


def decode(grid, soft=True):
    """Identity, middle and near frames from a T x T grid of atom values. Missing frames are None.

    Nothing is returned without a matching CRC. The middle frame needs the identity and the near
    frame needs both, because their checksums cover the frames before them.
    """
    turns = plausible(grid)
    if turns is None:
        return None, None, None
    pin = np.unpackbits(np.frombuffer(HEAD, np.uint8)).astype(float)*2 - 1
    for method, limit in ((_hard, 4), (_ordered, 2)) if soft else ((_hard, 4),):
        for turn in turns[:limit]:
            data = np.rot90(grid, turn)[EDGE:-EDGE, EDGE:-EDGE]
            for values in (v for source in ("far", "core") for v in _sharpened(_centred(_soft(data, source)))):
                values = values.copy()
                values[:len(pin)] = pin*1e6          # every v2 reader expects the signature and tag
                identity = method("far", values)
                if not _checked(identity) or not identity.startswith(HEAD):
                    continue
                known = {"far": np.unpackbits(np.frombuffer(bytes(RSCodec(SIZES["far"][1]).encode(identity)), np.uint8))}
                middle = _layer("middle", data, known, identity[:-4], soft)
                near = None
                if middle is not None:
                    known["middle"] = codeword("middle", middle)
                    near = _layer("near", data, known, identity[:-4] + middle[:-4], soft)
                return identity, middle, near
    return None, None, None


def read(image, corners, soft=True):
    return decode(atoms(image, corners), soft)


def squares(image, limit=200):
    """Corner sets of square-looking dark outlines of any size, largest first.

    A global and three local thresholds find labels that are small in a large photograph or sit
    in uneven light. Each is refined on its contour. The decoder rejects those without a finder.
    """
    from probe import refine
    masks = [cv.threshold(image, 0, 255, cv.THRESH_BINARY_INV | cv.THRESH_OTSU)[1]]
    masks += [cv.adaptiveThreshold(image, 255, cv.ADAPTIVE_THRESH_MEAN_C, cv.THRESH_BINARY_INV, block, 10)
              for block in (31, 101, 301) if block < min(image.shape)]
    found = []
    for mask in masks:
        for contour in cv.findContours(mask, cv.RETR_LIST, cv.CHAIN_APPROX_NONE)[0]:
            if cv.contourArea(contour) < 400:
                continue
            hull = cv.convexHull(contour)
            quad = cv.approxPolyDP(hull, .02*cv.arcLength(hull, True), True)
            if len(quad) != 4 or not cv.isContourConvex(quad):
                continue
            corners = cv.convexHull(quad, clockwise=False).reshape(4, 2).astype(np.float32)
            sides = np.linalg.norm(corners - np.roll(corners, -1, 0), axis=1)
            if sides.min() < .5*sides.max():
                continue
            found.append((float(sides.mean()), refine(corners, contour)))
    found.sort(key=lambda item: -item[0])
    kept = []
    for size, corners in found:
        centre = corners.mean(0)
        if any(abs(size - other) < .02*size and np.linalg.norm(centre - c.mean(0)) < .02*size for other, c in kept):
            continue
        kept.append((size, corners))
        if len(kept) == limit:
            break
    return [corners for _, corners in kept]
