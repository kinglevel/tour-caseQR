"""Paired simulations of candidate v2 layer structures. Synthetic payloads only.

These layouts are never issued by the app. See v2-study.md for the method and limits.
"""
import argparse
import csv
from multiprocessing import Pool
import sys
from zlib import crc32
import cv2 as cv
import numpy as np
from reedsolo import RSCodec, ReedSolomonError
from probe import candidates

P, BAND, PX = 3, 6, 4          # perimeter atoms, white band atoms, rectified pixels per atom
EDGE = P + BAND
FRAMES = 8                     # frames combined by the multi-frame reader
DEPTH = 40                     # least reliable basis positions searched by the soft decoder
WIDTHS = (22, 26, 30, 34, 38, 43.78, 45.97, 50, 58, 65.13, 76, 87.57, 100, 120, 148, 180, 222, 260, 296, 350, 444)
VIEWS = ("flat", "tilted", "motion", "strap")
# A 48 MP phone still, fitted to photographs of the desktop simulator: its pixels are about half
# as sharp as the video pixels above. Glare adds overexposure, which widens white into black.
PHONE = {"still": (1.4, 1), "glare": (1.4, 4)}
STILL_WIDTHS = (100, 120, 148, 180, 222, 260, 296, 350, 444, 560, 700)


def finder(T):
    """The v1 L and tabs, drawn in the white band. Three atoms equal one v1 cell."""
    mask = np.zeros((T, T), bool)
    mask[3:6, 3:27] = mask[3:27, 3:6] = True
    for side in range(1, 4):
        face = np.rot90(mask, side)
        face[3:6, 9:18] = face[9:18, 3:6] = True
    return mask


class Layout:
    """A data square of A x A atoms. Each layer owns atoms and maps them to its elements."""

    def __init__(self, name, A, owners, data, grid):
        self.name, self.A, self.T = name, A, A + 2*EDGE
        self.owners, self.grid, self.touch = owners, grid, {}
        self.prefix, self.assist = b"", False      # bytes printed before the far tag, and whether the reader pins them
        # Far atoms nearest each cell centre, least affected by neighbouring cells.
        far, c = owners["far"], A/len(grid)
        y, x = np.abs(np.mgrid[:A, :A] % c - (c - 1)/2)
        self.core = np.where(np.maximum(y, x) <= c/6, far, -1)
        self.layers = {}
        for key, own in owners.items():
            elements = int(own.max()) + 1
            parity = elements//8 - data[key]
            if parity < 2:
                raise ValueError(f"{name} {key} has no room for parity")
            self.layers[key] = (data[key], parity, elements)

    def field(self, bits):
        image = np.ones((self.A, self.A), np.uint8)
        for key, own in self.owners.items():
            used = own >= 0
            image[used] = bits[key][own[used]]
        return image

    def frame(self, bits):
        full = np.zeros((self.T, self.T), np.uint8)
        full[P:-P, P:-P] = 1
        full[finder(self.T)] = 0
        full[EDGE:-EDGE, EDGE:-EDGE] = self.field(bits)
        return full * 255

    def soft(self, atoms, key, far_bits=None):
        own, key = (self.core, "far") if key == "core" else (self.owners[key], key)
        used = own >= 0
        count = np.bincount(own[used], minlength=self.layers[key][2])
        return np.bincount(own[used], atoms[used], self.layers[key][2]) / count

    def surround(self, key, known, bins=5):
        """Class of each element by the share of white among the decoded atoms that touch it.

        Blur and overexposure shift a small mark toward its surroundings. Judging each class
        on its own removes that shift. `known` maps the layers already decoded to their bits.
        """
        size = self.layers[key][2]
        white, count = np.zeros(size), np.zeros(size)
        for other, bits in known.items():
            if (key, other) not in self.touch:
                near, own = np.pad(self.owners[other], 1, constant_values=-1), self.owners[key]
                pairs = [(own[m], side[m]) for side in (near[:-2, 1:-1], near[2:, 1:-1], near[1:-1, :-2], near[1:-1, 2:])
                         for m in [(own >= 0) & (side >= 0)]]
                self.touch[key, other] = np.concatenate([a for a, _ in pairs]), np.concatenate([b for _, b in pairs])
            element, source = self.touch[key, other]
            white += np.bincount(element, bits[source], size)
            count += np.bincount(element, minlength=size)
        share = white / np.maximum(count, 1)
        return np.where(count > 0, np.minimum((share*bins).astype(int), bins - 1), bins//2)


class V1(Layout):
    """The printed v1 carrier. One coarse bit per cell and a corner dot for two fine bits."""

    def __init__(self):
        self.name, self.A, self.T = "v1", 93, 93 + 2*EDGE
        self.prefix, self.assist = b"", False
        self.layers = {"far": (40, 80, 960), "near": (160, 80, 1920)}
        self.grid = np.append(np.arange(960), -1).reshape(31, 31)

    def field(self, bits):
        tiles = np.broadcast_to(bits["far"][:, None, None], (960, 3, 3)).copy()
        fine = bits["near"].reshape(-1, 2)
        tiles[np.arange(960), fine[:, 0]*2, fine[:, 1]*2] ^= 1
        cells = np.zeros((961, 3, 3), np.uint8)
        cells[:-1] = tiles
        return cells.reshape(31, 31, 3, 3).transpose(0, 2, 1, 3).reshape(93, 93)

    def soft(self, atoms, key, far_bits=None):
        tiles = atoms.reshape(31, 3, 31, 3).transpose(0, 2, 1, 3).reshape(961, 3, 3)[:-1]
        if key == "core":
            return tiles[:, 1, 1]
        if key == "far":
            return (tiles[:, 0, 1] + tiles[:, 1].sum(1) + tiles[:, 2, 1]) / 5
        corner = tiles[:, [0, 0, 2, 2], [0, 2, 0, 2]]
        level = corner - corner.mean()
        dot = np.where(far_bits[:, None] == 1, -level, level)
        row = dot[:, 2:].max(1) - dot[:, :2].max(1)
        column = dot[:, [1, 3]].max(1) - dot[:, [0, 2]].max(1)
        return np.column_stack((row, column)).ravel()


def compact(far):
    """Renumber the far cells that remain and return the cell grid for sharpening."""
    ids = np.unique(far[far >= 0])
    lookup = np.full(int(far.max()) + 1, -1)
    lookup[ids] = np.arange(len(ids))
    return np.where(far >= 0, lookup[far], -1)


def spread(name, n, c, mid_blocks, near_atoms, data):
    """Every far cell keeps fixed atoms and gives up a few for the finer layers."""
    A = n*c
    cell = np.arange(n*n).reshape(n, n).repeat(c, 0).repeat(c, 1)
    y, x = np.mgrid[:A, :A] % c
    far, mid, near = cell.copy(), np.full((A, A), -1), np.full((A, A), -1)
    for j, (top, left) in enumerate(mid_blocks):
        block = (y >= top) & (y < top + 2) & (x >= left) & (x < left + 2)
        mid[block] = cell[block]*len(mid_blocks) + j
        far[block] = -1
    for j, (top, left) in enumerate(near_atoms):
        atom = (y == top) & (x == left)
        near[atom] = cell[atom]*len(near_atoms) + j
        far[atom] = -1
    owners = {"far": far}
    if mid_blocks:
        owners["mid"] = mid
    if near_atoms:
        owners["near"] = near
    return Layout(name, A, owners, data, np.arange(n*n).reshape(n, n))


def windows(name, n, c, near_cells, mid_cells, data):
    """Far cells stay solid. Finer layers sit in two nested windows in opposite corners."""
    A = n*c
    far = np.arange(n*n).reshape(n, n).repeat(c, 0).repeat(c, 1)
    mid, near = np.full((A, A), -1), np.full((A, A), -1)
    side = near_cells*c
    near[:side, :side] = np.arange(side*side).reshape(side, side)
    far[:side, :side] = -1
    side = mid_cells*c
    e = side//2
    mid[A-side:A-side+2*e, A-side:A-side+2*e] = np.arange(e*e).reshape(e, e).repeat(2, 0).repeat(2, 1)
    far[A-side:, A-side:] = -1
    far = compact(far)
    return Layout(name, A, {"far": far, "mid": mid, "near": near}, data, far[::c, ::c])


V2 = {"far": 22, "mid": 36, "near": 120}
SIGNATURE = b"CASEQR"


def signed(lay, name, assist):
    """The same layout with the signature printed in plain bytes at the start of the far layer."""
    lay.name, lay.prefix, lay.assist = name, SIGNATURE, assist
    return lay


def layouts():
    six = dict(mid_blocks=[(0, 0), (4, 4)], near_atoms=[(0, 4), (0, 5), (1, 5), (4, 0), (5, 0), (5, 1)])
    five = dict(mid_blocks=[(0, 0)], near_atoms=[(0, 4), (4, 0), (4, 4), (4, 2)])
    out = [V1(),
           spread("spread16", 16, 6, data=V2, **six),
           spread("spread17", 17, 6, data=V2, **six),
           spread("spread19", 19, 5, data=V2, **five),
           spread("spread20", 20, 5, data=V2, **five),
           spread("spread20m", 20, 5, data=V2, mid_blocks=[(0, 0), (2, 3)], near_atoms=five["near_atoms"]),
           signed(spread("", 20, 5, data={**V2, "far": 28}, **five), "spread20sig", True),
           signed(spread("", 20, 5, data={**V2, "far": 28}, **five), "spread20blind", False),
           spread("spread20midsig", 20, 5, data={**V2, "mid": 42}, **five),
           windows("window20", 20, 5, 8, 9, V2),
           windows("window24", 24, 4, 10, 11, V2)]
    for n, c in ((14, 7), (15, 6), (16, 6), (17, 6), (18, 5), (19, 5), (20, 5), (22, 4), (24, 4)):
        out.append(spread(f"faronly{n}", n, c, [], [], V2))
    return {item.name: item for item in out}


def payloads(lay, seed):
    """Random frames. The far CRC stands alone. Finer CRCs also cover the far UUID."""
    rng = np.random.default_rng(seed)
    uuid = rng.bytes(16)
    out = {}
    for key, (size, _, _) in lay.layers.items():
        if key == "far":
            body = lay.prefix + b"\x02" + uuid + rng.bytes(size - 21 - len(lay.prefix))
            out[key] = body + crc32(body).to_bytes(4, "big")
        else:
            body = rng.bytes(size - 4)
            out[key] = body + crc32(uuid + body).to_bytes(4, "big")
    return out


def verified(lay, key, data, far):
    if key == "far" and not data.startswith(lay.prefix):
        return False
    start = len(lay.prefix) + 1
    seed = b"" if key == "far" else far[start:start + 16]
    return crc32(seed + data[:-4]) == int.from_bytes(data[-4:], "big")


def encode(lay, key, data):
    size, parity, elements = lay.layers[key]
    word = np.unpackbits(np.frombuffer(bytes(RSCodec(parity).encode(data)), np.uint8))
    return np.append(word, np.arange(elements - len(word)) % 2).astype(np.uint8)


GENERATORS = {}


def generator(size, parity):
    """Binary generator matrix of the Reed-Solomon code, one row per message bit."""
    if (size, parity) not in GENERATORS:
        codec, message = RSCodec(parity), bytearray(size)
        rows = np.zeros((8*size, 8*(size + parity)), np.uint8)
        for i in range(8*size):
            message[i//8] = 0x80 >> (i % 8)
            rows[i] = np.unpackbits(np.frombuffer(bytes(codec.encode(message)), np.uint8))
            message[i//8] = 0
        GENERATORS[size, parity] = rows
    return GENERATORS[size, parity]


def hard(lay, key, llr, far):
    size, parity, _ = lay.layers[key]
    raw = np.packbits(llr[:8*(size + parity)] > 0).tobytes()
    try:
        data = bytes(RSCodec(parity).decode(raw)[0])
    except (ReedSolomonError, IndexError, ZeroDivisionError):
        return None
    return data if verified(lay, key, data, far) else None


def ordered(lay, key, llr, far):
    """Ordered-statistics decoding. Return only the single best word, then check its CRC."""
    size, parity, _ = lay.layers[key]
    llr = llr[:8*(size + parity)]
    order = np.argsort(-np.abs(llr), kind="stable")
    rows = generator(size, parity)[:, order].copy()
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
    data = np.packbits(word[:8*size]).tobytes()
    return data if verified(lay, key, data, far) else None


def centred(values):
    low, high = np.percentile(values, (10, 90))
    return values - (low + high)/2


def split(values):
    """Log-likelihood ratio of white against black from two clusters fitted to the values.

    Overexposure clips white, so the two clusters have unequal spread and a midpoint misreads.
    """
    low, high = np.percentile(values, (10, 90))
    if high - low < 1e-9:
        return np.zeros_like(values)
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


def levelled(values, classes):
    """Judge each class of elements against its own two clusters. Small classes share the overall fit."""
    out = split(values)
    for label in np.unique(classes):
        member = classes == label
        if member.sum() >= 40:
            out[member] = split(values[member])
    return out


def pinned(lay, values):
    """A reader that expects the signature fixes those bits, so they can no longer be in error."""
    if not lay.assist:
        return values
    known = np.unpackbits(np.frombuffer(lay.prefix, np.uint8)).astype(float)*2 - 1
    out = values.copy()
    out[:len(known)] = known*1e6
    return out


def sharpened(lay, values):
    """Raw cell values, then two strengths of neighbour suppression on the far grid."""
    present = lay.grid >= 0
    grid = np.zeros(lay.grid.shape)
    grid[present] = values[lay.grid[present]]
    pad = np.pad(grid, 1)
    near = pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:]
    for strength in (0, .1, .21):
        out = np.empty_like(values)
        out[lay.grid[present]] = (grid - strength*near)[present]
        yield out


def crisp(data):
    """Atom values as measured, then with two strengths of neighbour suppression."""
    level = data - data.mean()
    pad = np.pad(level, 1)
    near = pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:]
    return [level - strength*near for strength in (0, .1, .21)]


def strapped(frame, seed):
    """Cover a band 8% of the square wide, inside the perimeter, as tape or a strap would.

    The black perimeter stays whole so the test measures the layers, not the detector.
    """
    rng = np.random.default_rng(seed)
    frame = frame.copy()
    width = round(.08*len(frame))
    start = rng.integers(EDGE, len(frame) - EDGE - width)
    view = frame.T if rng.integers(2) else frame
    view[start:start + width, P:-P] = 255
    return frame


def rectified(image, lay):
    size = lay.T*PX
    target = np.float32([[0, 0], [size, 0], [size, size], [0, size]]) - .5
    for corners, _ in candidates(image):
        flat = cv.warpPerspective(image, cv.getPerspectiveTransform(corners, target), (size, size))
        yield flat.reshape(lay.T, PX, lay.T, PX).mean((1, 3))


def decode(lay, atoms, soft):
    """Read one rectified square. Far first, then the finer layers bound to its UUID."""
    mask = finder(lay.T)
    turns = np.argsort([np.rot90(atoms, turn)[mask].mean() for turn in range(4)])
    for method in ((hard, ordered) if soft else (hard,)):
        for turn in turns:
            data = np.rot90(atoms, turn)[EDGE:-EDGE, EDGE:-EDGE]
            for values in (v for source in ("far", "core") for v in sharpened(lay, centred(lay.soft(data, source)))):
                far = method(lay, "far", pinned(lay, values), None)
                if far is None:
                    continue
                out = {"far": far}
                bits = encode(lay, "far", far)
                known = {"far": bits}
                for key in lay.layers:
                    if key == "far":
                        continue
                    tries = [centred(lay.soft(atom, key, bits)) for atom in crisp(data)]
                    if lay.name != "v1":
                        classes = lay.surround(key, known)
                        level = [levelled(lay.soft(atom, key, bits), classes) for atom in crisp(data)]
                        tries = tries + level if key == "mid" else level
                    found = next((d for d in (hard(lay, key, v, far) for v in tries) if d), None)
                    if found is None and soft and key == "mid":
                        found = next((d for d in (ordered(lay, key, v, far) for v in tries) if d), None)
                    if found is not None:
                        out[key] = found
                        known[key] = encode(lay, key, found)
                return out
    return {}


def render(frame, width, rng, oblique, blur=.7, gain=None):
    """The probe camera model with enough supersampling to cover every atom."""
    scale = max(3, int(np.ceil(3*len(frame)/width)))
    angle = rng.uniform(-np.pi, np.pi)
    c, s = np.cos(angle), np.sin(angle)
    points = np.float32([[-.5, -.5], [.5, -.5], [.5, .5], [-.5, .5]])
    if oblique:
        points[:, 0] *= .65
        points /= 1 + .25*points[:, 0:1]
    points = points @ np.array([[c, s], [-s, c]]) * width
    size = int(width*1.7 + 16)
    points += size/2 + rng.uniform(-.5, .5, 2)
    source = np.float32([[0, 0], [1, 0], [1, 1], [0, 1]])*len(frame) - .5
    warp = cv.getPerspectiveTransform(source, np.float32(points*scale - .5))
    high = cv.warpPerspective(frame, warp, (scale*size, scale*size), flags=cv.INTER_NEAREST, borderValue=255)
    image = cv.resize(high, (size, size), interpolation=cv.INTER_AREA)
    if gain is None:
        image = cv.GaussianBlur(image, (5, 5), blur)
    else:                              # blur in linear light, expose, clip, then encode
        light = cv.GaussianBlur(image.astype(np.float32)/255*.97 + .03, (0, 0), blur)
        image = np.clip(gain*light, 0, 1)**(1/2.2)*255
    return np.clip(image + rng.normal(0, 5, image.shape), 0, 255).astype(np.uint8)


def capture(frame, width, rng, view):
    if view in PHONE:
        return render(frame, width, rng, False, *PHONE[view])
    image = render(frame, width, rng, view == "tilted")
    return cv.blur(image, (5, 1)) if view == "motion" else image


def combined(lay, frame, width, seed, view):
    """Average the rectified squares of several frames after aligning their quarter turns."""
    total, count = None, 0
    for index in range(FRAMES):
        rng = np.random.default_rng(seed*100 + index + 1)
        atoms = next(rectified(capture(frame, width, rng, view), lay), None)
        if atoms is None:
            continue
        if total is None:
            total = atoms.copy()
        else:
            base = total - total.mean()
            turn = np.argmax([(base*(np.rot90(atoms, t) - atoms.mean())).sum() for t in range(4)])
            total += np.rot90(atoms, turn)
        count += 1
    return None if total is None else total/count


def job(task):
    name, view, width, trials = task
    lay = layouts()[name]
    keys = ("far", "mid", "near")
    readers = ("hard", "soft", "multi") if width <= 100 else ("hard", "soft")
    score = {reader: dict.fromkeys(("located", "wrong", *keys), 0) for reader in readers}
    for trial in range(trials):
        truth = payloads(lay, 9000 + trial)
        frame = lay.frame({key: encode(lay, key, truth[key]) for key in lay.layers})
        if view == "strap":
            frame = strapped(frame, 8000 + trial)
        squares = list(rectified(capture(frame, width, np.random.default_rng(7000 + trial), view), lay))
        for reader in readers:
            if reader == "multi":
                merged = combined(lay, frame, width, 7000 + trial, view)
                attempt = [] if merged is None else [merged]
            else:
                attempt = squares
            result = {}
            for atoms in attempt:
                result = decode(lay, atoms, reader != "hard")
                if result:
                    break
            tally = score[reader]
            tally["located"] += bool(attempt)
            tally["wrong"] += any(result[key] != truth[key] for key in result)
            for key in keys:
                tally[key] += result.get(key) == truth.get(key, b"")
    return [(name, view, width, reader, trials, *(score[reader][k] for k in ("located", *keys, "wrong")))
            for reader in readers]


def budget():
    print("layout,atoms,far_cells,far_bytes,far_parity,far_fixed,mid_bytes,mid_parity,near_bytes,near_parity")
    for lay in layouts().values():
        row = [lay.name, lay.A, int((lay.grid >= 0).sum())]
        for key in ("far", "mid", "near"):
            size, parity, _ = lay.layers.get(key, (0, 0, 0))
            row += [size, parity]
            if key == "far":
                cell = lay.A/len(lay.grid)
                kept = 7/9 if lay.name == "v1" else (lay.owners["far"] >= 0).sum()/((lay.grid >= 0).sum()*cell*cell)
                row.append(round(float(kept), 2))
        print(*row, sep=",")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trials", type=int, default=30)
    parser.add_argument("--layouts", nargs="*")
    parser.add_argument("--widths", nargs="*", type=float)
    parser.add_argument("--views", nargs="*", default=VIEWS, help="also still and glare, the fitted phone views")
    parser.add_argument("--workers", type=int)
    parser.add_argument("--budget", action="store_true")
    args = parser.parse_args()
    if args.budget:
        return budget()
    names = args.layouts or list(layouts())
    tasks = [(name, view, width, args.trials) for name in names for view in args.views
             for width in (args.widths or (STILL_WIDTHS if view in PHONE else WIDTHS))
             if width <= 100 or not name.startswith("faronly")]
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("layout view active_px reader trials located far mid near wrong".split())
    with Pool(args.workers) as pool:
        for rows in pool.imap(job, tasks):
            writer.writerows(rows)
            sys.stdout.flush()


if __name__ == "__main__":
    main()
