"""Draft CaseQR body primitives inside the closed transport envelope."""
from dataclasses import dataclass
from caseqr.dimensions import MM, _parse, geometry_scale, encode_length, decode_length, decode_dimensions
from caseqr.wheels import encode_geometry

SHAPES = ("custom", "cuboid", "cylinder", "trapezoid", "wedge")
VARIANTS = {
    "custom": (None,), "cuboid": (None,), "cylinder": ("x", "y", "z"),
    "trapezoid": ("x", "y"), "wedge": ("left", "right", "front", "rear")
}


@dataclass(frozen=True)
class Body:
    shape: str
    direction: str = None
    bottom: str = None
    top_span: str = None


def encode_case(axes, wheels, body, *, system=None, extra_lengths=()):
    """Return bounding, wheel and body blocks sharing a single scale."""
    if body.direction not in VARIANTS.get(body.shape, ()):
        raise ValueError("Invalid shape or direction")
    if (body.shape == "trapezoid") != (body.top_span is not None):
        raise ValueError("Only a trapezoid requires a top span")
    if body.shape == "custom" and body.bottom is not None:
        raise ValueError("Custom describes the complete bounding envelope")
    params = [v for v in (body.bottom, body.top_span) if v is not None]
    box, wheel_block = encode_geometry(axes, wheels, system=system,
                                       extra_lengths=(*extra_lengths, *params))
    unit = MM["in"] if box[0] & 1 else MM["mm"]
    header = SHAPES.index(body.shape) | (VARIANTS[body.shape].index(body.direction) << 3)
    if body.bottom is not None:
        header |= 32
    fields = bytearray()
    for bit, text in ((6, body.bottom), (7, body.top_span)):
        if text is not None:
            value = _parse(text)[0] / unit
            field = encode_length(value, geometry_scale(box[0]))
            header |= (len(field) == 6) << bit
            fields.extend(field)
    block = bytes([header]) + fields
    decode_body(box, block)
    return box, wheel_block, block


def decode_body(box, block):
    """Return analytic model parameters as exact values in the shared unit."""
    axes = decode_dimensions(box)
    w, d, h = (value for value, _ in axes)
    if not block or (block[0] & 7) >= len(SHAPES):
        raise ValueError("Missing or reserved primitive")
    flags = block[0]
    shape = SHAPES[flags & 7]
    variant = (flags >> 3) & 3
    if variant >= len(VARIANTS[shape]) or (shape == "custom" and flags):
        raise ValueError("Invalid orientation or custom geometry")
    direction = VARIANTS[shape][variant]
    pos = 1

    def read(present, bit):
        nonlocal pos
        extended = flags & (1 << bit)
        if not present:
            if extended:
                raise ValueError("Extended flag without field")
            return None
        end = pos + (6 if extended else 2)
        if end > len(block):
            raise ValueError("Truncated geometry")
        value = decode_length(block[pos:end], geometry_scale(box[0]))
        if not value:
            raise ValueError("Expected positive length")
        pos = end
        return value

    bottom = read(flags & 32, 6) or 0
    span = read(shape == "trapezoid", 7)
    if pos != len(block) or bottom >= h:
        raise ValueError("Invalid body extent or extra bytes")
    result = dict(shape=shape, unit=axes[0][1], envelope=(w, d, h))
    if shape == "custom":
        return result
    result.update(origin=(0, 0, bottom), size=(w, d, h-bottom))
    if shape == "cylinder":
        cross = [length for axis, length in zip("xyz", result["size"]) if axis != direction]
        if cross[0] != cross[1]:
            raise ValueError("Cylinder requires equal transverse spans")
        result.update(axis=direction, diameter=cross[0])
    elif shape == "trapezoid":
        if span >= (w if direction == "x" else d):
            raise ValueError("Top must be narrower than base")
        result.update(taper_axis=direction, top_span=span)
    elif shape == "wedge":
        result.update(high_edge=direction)
    return result
