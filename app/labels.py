"""One path for the showroom, live editor, print and exported SVG."""
import json
import sys
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "optical")]

import cv2 as cv
import numpy as np
import qrcode
from caseqr import (Body, CONSTRUCTIONS, DEPARTMENTS, OBJECTS, RELATIONS, ACTIVE_VERSION,
                    decode_pair, encode_pair)
from caseqr.dimensions import external_mm, display_mm, MM, _parse
from distance import K, locate, marked
from caseqr.geometry import VARIANTS
from caseqr.openings import Mechanism
from caseqr.orientation import Face, encode_orientation, decode_orientation
from probe import candidates, read
from caseqr.v2 import decode_label, encode_label
import layered
from caseqr.wheels import corners, mirrored_order

COLOURS = json.loads((ROOT / "caseqr" / "department-sets.json").read_text())["departmentSets"][0]["colours"]
VECTORS = json.loads((ROOT / "vectors.json").read_text())["labels"]
CATALOG = {
    "departments": DEPARTMENTS, "types": OBJECTS + ["custom"],
    "constructions": CONSTRUCTIONS + ["custom"], "shapes": VARIANTS,
    "faces": [f.name for f in Face], "mechanisms": [m.name for m in Mechanism],
    "relations": RELATIONS, "colours": COLOURS
}


def templates():
    items = [VECTORS["trunk"]["input"]]
    for i, (name, dept, kind, axes, face) in enumerate([
        ("AMP RACK", "audio", "rack", (600, 800, 900), 1),
        ("LED PANELS", "video", "trunk", (1200, 600, 780), 5),
        ("CHAIN HOIST 1T", "rigging", "roadcase", (640, 480, 550), 5),
        ("PWR DIST 125A", "power", "rack", (560, 610, 700), 1),
        ("STAGE TOOLS", "staging", "drawer", (800, 600, 950), 1),
        ("HAZE MACHINE", "sfx", "roadcase", (700, 500, 450), 5),
        ("GUITAR TECH", "backline", "trunk", (1200, 500, 600), 5),
    ], 1):
        items.append(dict(name=name, department=dept, object_type=kind,
                          uuid=f"ca5e0000-0000-4000-8000-{i:012d}",
                          axes=[f"{v} mm" for v in axes], body=dict(shape="cuboid"),
                          construction=kind if kind in CONSTRUCTIONS else "unspecified",
                          openings=[(face, 5 if kind=="drawer" else 1)]))
    return items + [VECTORS[k]["input"] for k in ("custom","board","untagged","full")]


def svg_path(frame):
    # Combine adjacent dark squares into one horizontal vector run.
    runs = []
    for y, row in enumerate(frame):
        edges = np.flatnonzero(np.diff(np.r_[False, row == 0, False])).reshape(-1, 2)
        runs.extend(f"M{a} {y}h{b-a}v1H{a}z" for a,b in edges)
    return "".join(runs)


def render_svg(frame, mm, name=None, department=None, colour=None, version=1):
    n = len(frame)
    label = name is not None
    h = n+48 if label else n
    top = 17 if label else 0
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{mm}mm" height="{mm*h/n:.4f}mm" viewBox="0 0 {n} {h}">',
           f'<rect width="{n}" height="{h}" fill="white"/>',
           f'<path transform="translate(0 {top})" d="{svg_path(frame)}" fill="#000"/>']
    if label:
        # Keep both label fields outside the optical quiet zone.
        bar = colour or "#23262b"
        ink = "#101113" if bar in ("#F2C200","#F07C00","#1FA35B") else "#fff"
        svg.append(f'<rect width="{n}" y="{h-16}" height="16" fill="{bar}"/>')
        for text, y, colour, maximum in [(name,13.5,"#101113",15),(department,h-4,ink,12)]:
            size = min(maximum, (n-10)/len(text))
            svg.append(f'<text x="{n/2}" y="{y}" text-anchor="middle" xml:space="preserve" font-family="Arial, sans-serif" font-weight="900" font-size="{size}" fill="{colour}">{escape(text)}</text>')
        svg.append(f'<text x="{n/2}" y="{top+n+6}" text-anchor="middle" font-family="Arial, sans-serif" font-weight="700" font-size="6.5" letter-spacing="0.8" fill="#101113">CASEQR V{version}</text>')
        svg.append(f'<text x="{n/2}" y="{top+n+12.5}" text-anchor="middle" font-family="Arial, sans-serif" font-weight="600" font-size="5.4" fill="#101113">github.com/kinglevel/tour-caseQR</text>')
    return "".join(svg) + "</svg>"


def model_data(decoded, mm):
    """Render-only coordinates from verified bytes. Keep exact strings in the codec."""
    body = decoded["body"]
    def length(text):
        return float(_parse(text, allow_zero=True)[0])
    wheels = [dict(diameter=length(d), width=length(w), swivel=swivel,
                   mount=list(map(length, (x, y, z))), brake=brake)
              for d, w, swivel, x, y, z, brake in decoded["wheels"]]
    return dict(axes=list(map(length, decoded["axes"])), shape=body.shape,
                exactMM=[display_mm(external_mm(v)) for v in decoded["axes"]],
                direction=body.direction, bottom=length(body.bottom) if body.bottom else 0,
                top=length(body.top_span) if body.top_span else None, wheels=wheels,
                objectType=decoded["object_type"], construction=decoded["construction"],
                openings=decoded["openings"], labelWidth=mm)


def render(fields, mm=100, version=ACTIVE_VERSION):
    if not isinstance(mm,int) or not 1 <= mm <= 5000:
        raise ValueError("Enter a marker width in whole millimetres from 1 to 5000.")
    if version not in (1, 2):
        raise ValueError("Choose label version 1 or 2.")
    values = dict(fields)
    values["body"] = Body(**values.get("body",{"shape":"custom"}))
    if len(values["axes"]) != 3:
        raise ValueError("Supply all three dimensions.")
    if version == 2:
        return render_v2(fields, values, mm)
    pair = encode_pair(**values)
    decoded = decode_pair(*pair)
    if encode_pair(**decoded) != pair:
        raise ValueError("Non-reproducible binary record")
    # One fine module separates the identity perimeter from the cut edge.
    frame = np.pad(marked(pair), 1, constant_values=255)
    scan = np.repeat(np.repeat(frame,5,0),5,1)
    if read(scan,K,locate) != pair:
        raise ValueError("Optical verification failed.")
    key = decoded["department"]
    display = ("POWER & DATA" if key=="power" else key.upper()) if key in DEPARTMENTS else key
    return dict(input=fields, version=1, model=model_data(decoded, mm), coarse=pair[0].hex(),fine=pair[1].hex(),
                display=display,colour=COLOURS.get(key),
                svg=render_svg(frame,mm,decoded["name"],display,COLOURS.get(key)))


def render_v2(fields, values, mm):
    """The same record on the three-layer carrier. Encode, decode, re-encode and read it optically."""
    frames = encode_label(**values)
    decoded = decode_label(*frames)
    if encode_label(**decoded) != frames:
        raise ValueError("Non-reproducible binary record")
    frame = np.pad(layered.marker(frames), 1, constant_values=255)
    scan = np.repeat(np.repeat(frame,5,0),5,1)
    corners = next((c for c, _ in candidates(scan)), None)
    if corners is None or layered.read(scan, corners) != frames:
        raise ValueError("Optical verification failed.")
    key = decoded["department"]
    display = ("POWER & DATA" if key=="power" else key.upper()) if key in DEPARTMENTS else key
    return dict(input=fields, version=2, model=model_data(decoded, mm),
                identity=frames[0].hex(), middle=frames[1].hex(), near=frames[2].hex(),
                display=display, colour=COLOURS.get(key),
                svg=render_svg(frame,mm,decoded["name"],display,COLOURS.get(key),2))


def orientation(face, mm=80):
    payload = encode_orientation(Face[face])
    code = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_Q, border=4)
    code.add_data(payload, optimize=0)
    frame = np.where(code.get_matrix(),0,255).astype(np.uint8)
    import zxingcpp
    scanned = zxingcpp.read_barcode(cv.resize(frame,None,fx=8,fy=8,interpolation=cv.INTER_NEAREST))
    if not scanned or scanned.bytes != payload or decode_orientation(payload).name != face:
        raise ValueError("Orientation verification failed")
    return dict(face=face, orientation=payload.hex(), svg=render_svg(frame,mm))


def resize_mounts(fields, previous):
    """Keep mirrored mounts inset from their respective edges in the editor."""
    wheels = fields.get("wheels", [])
    axes = fields["axes"]
    if not previous or not all(previous[:2]) or previous[:2] == axes[:2] or len(wheels) != 4:
        return fields
    positions = [tuple(_parse(v, allow_zero=True)[0] for v in row[3:6]) for row in wheels]
    order = mirrored_order(previous, positions)
    if order is None:
        return fields
    targets = corners(*map(external_mm, axes[:2]), *map(min, zip(*positions)))
    updated = []
    for row, old, index in zip(wheels, positions, order):
        row = list(row)
        for i, value in enumerate(targets[index][:2]):
            if value != old[i]:
                unit = _parse(row[3+i], allow_zero=True)[1]
                row[3+i] = display_mm(value / MM[unit]) + " " + unit
        updated.append(row)
    return dict(fields, wheels=updated)


def handle(request):
    action = request["action"]
    if action=="convert":
        unit = "mm" if request["system"]=="metric" else "in"
        return [display_mm(external_mm(v)/MM[unit]) if v else "" for v in request["axes"]]
    if action=="catalog":
        return dict(**CATALOG, examples=templates(), active=ACTIVE_VERSION)
    if action=="showroom":
        return [render(f) for f in templates()]
    if action=="faces":
        return [orientation(f.name) for f in Face]
    if action=="render":
        fields = resize_mounts(request["input"], request.get("mountAxes"))
        return render(fields, request.get("mm",100), request.get("version",ACTIVE_VERSION))
    raise ValueError("Unknown request")


if __name__ == "__main__":
    try:
        result = handle(json.load(sys.stdin))
        print(json.dumps(result,allow_nan=False))
    except (ValueError,TypeError,KeyError,AttributeError,OverflowError,IndexError) as error:
        print(json.dumps(dict(error=str(error))))
