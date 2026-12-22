"""CaseQR draft wheel records. A wheel is (diameter, width, swivel, x, y, z, brake)."""
from itertools import permutations
from caseqr.dimensions import MM, geometry_scale, _parse, encode_dimensions, decode_dimensions, encode_length, decode_length


SYMMETRIC = 0x40
ORDERS = tuple(permutations(range(4)))


def corners(width, depth, x, y, z):
    if 2*x >= width or 2*y >= depth:
        raise ValueError("Corner offsets must be less than half the span")
    return ((x, y, z), (width-x, y, z), (x, depth-y, z), (width-x, depth-y, z))


def corner_order(axes, rows):
    if len(rows) != 4 or any(row[0] != 0 for row in rows[1:]):
        return None
    return mirrored_order(axes, [row[3] for row in rows])


def mirrored_order(axes, positions):
    if len(positions) != 4:
        return None
    width, depth = (_parse(v)[0] for v in axes[:2])
    x, y, z = map(min, zip(*positions))
    if 2*x >= width or 2*y >= depth:
        return None
    expected = corners(width, depth, x, y, z)
    if set(expected) != set(positions):
        return None
    return tuple(expected.index(p) for p in positions)


def encode_geometry(axes, wheels, *, system=None, extra_lengths=()):
    """Return separate bounding and wheel blocks. The enclosing record stores wheel count."""
    rows = []
    definitions = []
    extra_lengths = tuple(extra_lengths)
    lengths = list(extra_lengths)
    wheels = list(wheels)
    axes = tuple(axes)
    bounds = tuple(_parse(text)[0] for text in axes)
    for diameter, width, swivel, x, y, z, brake in wheels:
        if type(swivel) is not bool or type(brake) is not bool:
            raise ValueError("Swivel and brake must be booleans")
        sizes = [_parse(v) for v in (diameter, width)]
        size = tuple(value for value, _ in sizes)
        if system is None:
            lengths.extend("0 " + unit for _, unit in sizes)
        position = tuple(_parse(v, allow_zero=True)[0] for v in (x, y, z))
        if any(v > span for v, span in zip(position, bounds)):
            raise ValueError("Mounting position outside envelope")
        spec = (*size, swivel)
        lengths.extend((x, y, z))
        if spec in definitions:
            ref = definitions.index(spec)
        else:
            ref = None
            if len(definitions) < 8:
                definitions.append(spec)
            lengths.extend((diameter, width))
        rows.append((ref, size, swivel, position, brake))
    if len(rows) > 255:
        raise ValueError("Wheel count exceeds one byte")
    order = corner_order(axes, rows)
    if order is not None:
        # Store only the front-left anchor. Keep brakes in original input order.
        anchor = list(wheels[order.index(0)])
        anchor[-1] = rows[0][-1]
        if system is None:
            # Even omitted positions must obey the mixed-input rule.
            extra_lengths += tuple("0 " + _parse(v, allow_zero=True)[1] for v in lengths)
        box, block = encode_geometry(axes, [anchor], system=system, extra_lengths=extra_lengths)
        mask = sum(int(rows[i][-1]) << (4+i) for i in range(1, 4))
        return bytes([box[0] | SYMMETRIC]) + box[1:], block + bytes([mask | ORDERS.index(order)])
    box = encode_dimensions(*axes, system=system, extra_lengths=lengths)
    scale = geometry_scale(box[0])
    unit = MM["in"] if box[0] & 1 else MM["mm"]
    block = bytearray()
    for ref, size, swivel, position, brake in rows:
        flags = int(brake)
        values = position
        if ref is None:
            flags |= int(swivel) << 6
            values += size
        else:
            flags |= 128 | (ref << 4)
        body = bytearray()
        for bit, value in enumerate(values, 1):
            field = encode_length(value / unit, scale)
            if len(field) == 6:
                flags |= 1 << bit
            body.extend(field)
        block.append(flags)
        block.extend(body)
    return box, bytes(block)


def decode_wheels(box, block, count):
    """Return exact wheel values in the unit indicated by the bounding block."""
    spans = decode_dimensions(box)
    if box[0] & SYMMETRIC:
        if count != 4 or not block or block[-1] & 31 >= len(ORDERS):
            raise ValueError("Invalid symmetric layout")
        plain = bytes([box[0] & ~SYMMETRIC]) + box[1:]
        d, w, swivel, x, y, z, brake = decode_wheels(plain, block[:-1], 1)[0]
        positions = corners(spans[0][0], spans[1][0], x, y, z)
        order = ORDERS[block[-1] & 31]
        brakes = [brake] + [bool(block[-1] & (1 << bit)) for bit in (5, 6, 7)]
        return [(d, w, swivel, *positions[k], brakes[i]) for i, k in enumerate(order)]
    scale = geometry_scale(box[0])
    if not 0 <= count <= 255:
        raise ValueError("Invalid wheel count")
    rows, definitions = [], []
    pos = 0
    for _ in range(count):
        if pos >= len(block):
            raise ValueError("Missing wheel record")
        flags = block[pos]
        pos += 1
        values = []
        for bit in range(1, 4 if flags & 128 else 6):
            end = pos + (6 if flags & (1 << bit) else 2)
            if end > len(block):
                raise ValueError("Incomplete wheel measurement")
            values.append(decode_length(block[pos:end], scale))
            pos = end
        if flags & 128:
            ref = (flags >> 4) & 7
            if ref >= len(definitions):
                raise ValueError("Unknown wheel specification")
            spec = definitions[ref]
        else:
            spec = (values[3], values[4], bool(flags & 64))
            if not all(spec[:2]) or spec in definitions:
                raise ValueError("Invalid or redundant wheel specification")
            if len(definitions) < 8:
                definitions.append(spec)
        if any(v > axis[0] for v, axis in zip(values[:3], spans)):
            raise ValueError("Mounting position outside envelope")
        rows.append((*spec, *values[:3], bool(flags & 1)))
    if pos != len(block):
        raise ValueError("Trailing wheel bytes")
    return rows
