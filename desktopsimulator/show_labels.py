"""Show CaseQR labels full screen at a known physical size, for camera range tests.

A native pygame window. The display reports its own size in millimetres and pixels,
so the labels are drawn to scale and a 100 mm bar lets a ruler confirm it.
caseqr1 and caseqr2 are the carriers the app prints, with demonstration records. The other
names are layouts of the v2 study with synthetic payloads. Not part of the app.
"""
import argparse
import ctypes
import ctypes.util
import csv
from datetime import datetime
import os
from pathlib import Path
import sys
import cv2 as cv
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "optical"))
from v2_study import encode, layouts, payloads
sys.path.insert(0, str(Path(__file__).resolve().parent))
import built

MARGIN = 12                      # white atoms on each side, counted in the label size
SEEDS = {"A": 9000, "B": 9001, "C": 9002}
V2 = ("caseqr2", "spread20", "spread20m", "spread16", "spread17", "spread19", "window20", "window24")
GREY = 120


def display():
    """What macOS reports for the main display: size in mm, drawing size and backing pixels."""
    library = ctypes.util.find_library("CoreGraphics")
    if not library:
        return None

    class Size(ctypes.Structure):
        _fields_ = [("width", ctypes.c_double), ("height", ctypes.c_double)]

    cg = ctypes.CDLL(library)
    cg.CGMainDisplayID.restype = ctypes.c_uint32
    cg.CGDisplayScreenSize.restype = Size
    cg.CGDisplayScreenSize.argtypes = [ctypes.c_uint32]
    cg.CGDisplayCopyDisplayMode.restype = ctypes.c_void_p
    cg.CGDisplayCopyDisplayMode.argtypes = [ctypes.c_uint32]
    names = ("CGDisplayModeGetWidth", "CGDisplayModeGetHeight", "CGDisplayModeGetPixelWidth", "CGDisplayModeGetPixelHeight")
    for name in names:
        getattr(cg, name).restype = ctypes.c_size_t
        getattr(cg, name).argtypes = [ctypes.c_void_p]
    screen = cg.CGMainDisplayID()
    size, mode = cg.CGDisplayScreenSize(screen), cg.CGDisplayCopyDisplayMode(screen)
    if not mode or size.width <= 0:
        return None
    wide, high, pixels_wide, pixels_high = (getattr(cg, name)(mode) for name in names)
    return {"mm": (size.width, size.height), "points": (wide, high), "pixels": (pixels_wide, pixels_high)}


def brightness():
    """The built-in display's brightness as macOS reports it: slider position and light output, each 0 to 1.

    Uses the private DisplayServices framework, so it can stop working after a system update.
    """
    try:
        library = ctypes.CDLL(ctypes.util.find_library("CoreGraphics"))
        library.CGMainDisplayID.restype = ctypes.c_uint32
        services = ctypes.CDLL("/System/Library/PrivateFrameworks/DisplayServices.framework/DisplayServices")
        values = []
        for name in ("DisplayServicesGetBrightness", "DisplayServicesGetLinearBrightness"):
            call, value = getattr(services, name), ctypes.c_float(-1)
            call.argtypes = [ctypes.c_uint32, ctypes.POINTER(ctypes.c_float)]
            call.restype = ctypes.c_int
            if call(library.CGMainDisplayID(), ctypes.byref(value)) or not 0 <= value.value <= 1:
                return None
            values.append(value.value)
        return tuple(values)
    except (OSError, AttributeError, TypeError):
        return None


def label(name, seed, square):
    """One label whose black square is exactly `square` pixels wide, whatever its atom count.

    Layouts have different atom counts, so atoms rarely land on whole pixels. Area
    resampling leaves at most one grey pixel on an atom edge.
    """
    if name in built.NAMES:
        ident = next(key for key, value in SEEDS.items() if value == seed)
        frame, across = built.marker(name, ident), built.ATOMS[name]
    else:
        lay = layouts()[name]
        truth = payloads(lay, seed)
        frame, across = lay.frame({key: encode(lay, key, truth[key]) for key in lay.layers}), lay.T
    frame = np.pad(frame, MARGIN, constant_values=255)
    size = round(square*len(frame)/across)
    fine = np.repeat(np.repeat(frame, 16, 0), 16, 1)
    return cv.resize(fine, (size, size), interpolation=cv.INTER_AREA)


def compose(names, ident, wide, high, mm, size_mm=None):
    """A white screen image with the labels side by side and a 100 mm bar underneath."""
    across = {**{name: lay.T for name, lay in layouts().items()}, **built.ATOMS}
    gap, foot, top = round(6/mm), round(40/mm), round(8/mm)
    side = min(high - top - foot, (wide - gap*(len(names) + 1)) // len(names))
    if size_mm:
        side = min(side, round(size_mm/mm))
    square = min(side*across[name] // (across[name] + 2*MARGIN) for name in names)
    tiles = [label(name, SEEDS[ident], square) for name in names]
    image = np.full((high, wide), 255, np.uint8)
    x = (wide - sum(len(tile) for tile in tiles) - gap*(len(tiles) - 1)) // 2
    floor = top + (high - top - foot + max(len(tile) for tile in tiles)) // 2
    notes = []
    for name, tile in zip(names, tiles):
        image[floor - len(tile):floor, x:x + len(tile)] = tile
        notes.append((f"{name}  ID {ident}  {len(tile)*mm:.1f} mm", (x + len(tile)//12, floor + round(1/mm))))
        x += len(tile) + gap
    bar, y = round(100/mm), floor + round(11/mm)
    left = (wide - bar) // 2
    image[y:y + max(1, round(.8/mm)), left:left + bar] = GREY
    for tick in range(0, 101, 10):
        column = left + min(round(tick/mm), bar - 1)
        image[y - round((2 if tick % 50 else 4)/mm):y, column:column + max(1, round(.3/mm))] = GREY
    notes.append(("100 mm", (left + bar + round(3/mm), y - round(2/mm))))
    return image, notes, square*mm


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--layouts", nargs="+", default=["caseqr1", "caseqr2"], help="labels shown side by side, left to right")
    parser.add_argument("--id", default="A", choices=list(SEEDS), help="test ID shown first")
    parser.add_argument("--measured", type=float, help="what the 100 mm bar really measured, in mm, to correct the scale")
    parser.add_argument("--screen-mm", type=float, help="visible screen width in mm, if the display does not report it")
    parser.add_argument("--size-mm", type=float, help="largest label width including its white margin")
    parser.add_argument("--reference-mm", type=float, default=200, help="label size the distance targets refer to")
    parser.add_argument("--white", type=int, default=255, help="grey level drawn for white, 0 to 255. Lower it if photos overexpose the screen")
    parser.add_argument("--windowed", type=int, nargs=2, metavar=("W", "H"), help="use a window of this size")
    parser.add_argument("--seconds", type=float, help="close by itself after this long")
    parser.add_argument("--save", type=Path, help="also save the first screen as a PNG")
    parser.add_argument("--log", type=Path, default=Path(__file__).resolve().parent / "tests" / "sessions.csv",
                        help="file that records each run with its screen brightness")
    args = parser.parse_args()
    unknown = [name for name in args.layouts if name not in layouts() and name not in built.NAMES]
    if unknown:
        parser.error(f"Unknown layout {unknown[0]}. Choose from {', '.join((*built.NAMES, *layouts()))}")

    os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
    import pygame
    pygame.init()
    info = display()
    desktop = pygame.display.get_desktop_sizes()[0]
    if args.screen_mm:
        per_mm = desktop[0]/args.screen_mm
    elif info:
        per_mm = info["points"][0]/info["mm"][0]
    else:
        parser.error("The display did not report its size. Pass --screen-mm with the visible screen width.")
    if args.measured:
        per_mm *= 100/args.measured
    mm = 1/per_mm
    surface = pygame.display.set_mode(args.windowed) if args.windowed else pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.display.set_caption("CaseQR desktop simulator")
    pygame.mouse.set_visible(False)
    wide, high = surface.get_size()
    font = pygame.font.Font(None, max(16, round(3.4/mm)))
    names, ident, clean = list(args.layouts), args.id, False
    if info:
        source = (f"Display reports {info['mm'][0]:.1f} x {info['mm'][1]:.1f} mm, drawing size {info['points'][0]} x {info['points'][1]}, "
                  f"backing {info['pixels'][0]} x {info['pixels'][1]} px")
    else:
        source = f"Display width given as {args.screen_mm} mm"
    report = [source, f"This window is {wide} x {high} px at {per_mm:.3f} px per mm{' (corrected by ruler)' if args.measured else ''}"]

    def light():
        level = brightness()
        if level is None:
            return "Screen brightness unknown"
        return f"Screen brightness {100*level[0]:.0f}% on the slider, {100*level[1]:.0f}% of full light output, white drawn at {args.white}/255"

    def record(event, square):
        level = brightness() or ("", "")
        args.log.parent.mkdir(parents=True, exist_ok=True)
        fresh = not args.log.exists()
        with args.log.open("a", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            if fresh:
                writer.writerow("time event layouts test_id slider_brightness light_output white_level px_per_mm square_mm".split())
            writer.writerow((datetime.now().isoformat(timespec="seconds"), event, "+".join(names), ident,
                             *(f"{v:.3f}" if v != "" else "" for v in level), args.white, f"{per_mm:.3f}", f"{square:.1f}"))

    def paint():
        image, notes, square = compose(names, ident, wide, high, mm, args.size_mm)
        ratio = square/(args.reference_mm*37/45)      # the study counts a 200 mm label as a 164.4 mm black square
        lines = report + [f"Black squares are {square:.1f} mm wide. Same as a {args.reference_mm:g} mm label at 5, 10, 15 m: stand at "
                          + ", ".join(f"{ratio*d:.1f}" for d in (5, 10, 15)) + " m",
                          light(),
                          "Left/right: test ID.   Up/down: v2 layout.   H: hide this text.   Esc: quit."]
        shown = (image.astype(np.uint16)*args.white//255).astype(np.uint8)
        surface.blit(pygame.surfarray.make_surface(np.repeat(shown.T[:, :, None], 3, 2)), (0, 0))
        for text, spot in notes:
            surface.blit(font.render(text, True, (GREY,)*3), spot)
        if not clean:
            step = font.get_linesize()
            for row, text in enumerate(lines):
                surface.blit(font.render(text, True, (GREY,)*3), (round(6/mm), high - step*(len(lines) - row) - round(2/mm)))
        pygame.display.flip()
        return image, lines, square

    image, lines, square = paint()
    record("start", square)
    print("\n".join(lines[:-1]))
    print("Measure the grey bar under the labels with a ruler. It should be 100.0 mm. If not, rerun with --measured <mm>.")
    if args.save and not cv.imwrite(str(args.save), image):
        raise OSError("Could not save the image")
    started, seen = pygame.time.get_ticks(), brightness()
    while not (args.seconds and pygame.time.get_ticks() - started > 1000*args.seconds):
        event = pygame.event.wait(100)
        if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_q)):
            break
        if event.type != pygame.KEYDOWN:
            now = brightness()
            if now and seen and abs(now[0] - seen[0]) > .005:      # the brightness keys were used
                seen = now
                square = paint()[2]
                record("brightness", square)
            continue
        if event.key in (pygame.K_RIGHT, pygame.K_LEFT):
            order = list(SEEDS)
            ident = order[(order.index(ident) + (1 if event.key == pygame.K_RIGHT else -1)) % len(order)]
        elif event.key in (pygame.K_UP, pygame.K_DOWN):
            slot = next((i for i, name in enumerate(names) if name not in ("v1", "caseqr1")), None)
            if slot is None:
                continue
            step = 1 if event.key == pygame.K_UP else -1
            names[slot] = V2[(V2.index(names[slot]) + step) % len(V2)] if names[slot] in V2 else V2[0]
        elif event.key == pygame.K_h:
            clean = not clean
        else:
            continue
        square = paint()[2]
        record("change", square)
    record("quit", square)
    pygame.quit()


if __name__ == "__main__":
    main()
