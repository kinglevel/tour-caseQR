"""CaseQR binary draft v1. Independent of optical acquisition and rendering."""
from uuid import UUID
from zlib import crc32

from caseqr.dimensions import decode_dimensions, geometry_scale, encode_length, decode_length, external_mm, MM
from caseqr.eventnaming.eventnaming import ALPHABET, validate
from caseqr.geometry import Body, encode_case, decode_body
from caseqr.header import PayloadType, encode_layer, decode_layer
from caseqr.openings import encode_openings, decode_openings
from caseqr.wheels import decode_wheels

# The version that generators and every web page use unless a person chooses another.
# Readers accept every version. Change it only with the owner's decision. See AGENTS.md.
ACTIVE_VERSION = 2

DEPARTMENTS = "UNSPECIFIED lighting audio video rigging power staging sfx scenic site backline broadcast automation wardrobe catering".split()
OBJECTS = "unspecified roadcase rack trunk drawer wheelboard dolly lid pallet cart softbag".split()
CONSTRUCTIONS = "unspecified trunk rack drawer clamshell lift_off".split()
RELATIONS = "wheelboard dolly lid parent companion".split()
COARSE_SIZE, FINE_SIZE = 40, 160


def department_code(key):
    if not isinstance(key, str) or not key.strip() or not key.isprintable():
        raise ValueError("A printable home department is required")
    if len(key.encode("utf-8")) > 255:
        raise ValueError("Department exceeds one-byte length")
    return DEPARTMENTS.index(key) if key in DEPARTMENTS else 15


def _uuid(value):
    uid = UUID(str(value))
    if uid.int in (0, 2**128-1):
        raise ValueError("Reserved UUID")
    return uid.bytes


def _code(key, table):
    return 15 if key == "custom" else table.index(key)


def _key(code, table):
    if code == 15:
        return "custom"
    if code >= len(table):
        raise ValueError("Reserved code")
    return table[code]


def _prefix(uuid, department, object_type):
    return _uuid(uuid) + bytes([(department_code(department) << 4) | _code(object_type, OBJECTS)])


def _frame(kind, body, size):
    raw = encode_layer(body, kind=kind)
    if len(raw) + 4 > size:
        raise ValueError(f"{kind.name} requires {len(raw)+4} bytes, limit {size}")
    raw = raw.ljust(size-4, b"\x00")
    return raw + crc32(raw).to_bytes(4, "big")


def _check(data, kind, size):
    if len(data) != size:
        raise ValueError("Incorrect frame length")
    layer = decode_layer(data)
    if layer.kind != kind or crc32(data[:-4]) != int.from_bytes(data[-4:], "big"):
        raise ValueError("Wrong layer or CRC")
    return layer.body[:-4]


def _identity(body):
    uid = UUID(bytes=body[:16])
    _uuid(uid)
    dept = body[16] >> 4
    return dict(uuid=str(uid), department=DEPARTMENTS[dept] if dept < 15 else None,
                object_type=_key(body[16] & 15, OBJECTS))


def pack_name(name):
    """Sixteen six-bit codes in twelve bytes, zero padded on the right."""
    number = 0
    for c in validate(name):
        number = (number << 6) | (ALPHABET.index(c)+1)
    return (number << (6*(16-len(name)))).to_bytes(12, "big")


def unpack_name(packed):
    number = int.from_bytes(packed, "big")
    codes = [(number >> shift) & 63 for shift in range(90, -1, -6)]
    if 0 in codes:
        end = codes.index(0)
        if any(codes[end:]):
            raise ValueError("Nonzero character after name padding")
        codes = codes[:end]
    return validate("".join(ALPHABET[c-1] for c in codes))


def encode_coarse(uuid, department, object_type, name):
    return _frame(PayloadType.COARSE, _prefix(uuid, department, object_type)+pack_name(name), COARSE_SIZE)


def decode_coarse(data):
    body = _check(data, PayloadType.COARSE, COARSE_SIZE)
    return dict(_identity(body), name=unpack_name(body[17:]))


def detail_parts(uuid, department, object_type, axes, *, body=Body("custom"),
                 construction="unspecified", system=None, wheels=(), openings=(),
                 group=None, links=(), wheelboard=False, added_height=None):
    """The fine fields in wire order as (identity, custom department, dimensions, remainder).

    Version 1 concatenates them in one frame. Later versions place them in separate frames.
    """
    identity = _prefix(uuid, department, object_type)
    custom = b""
    if identity[-1] >> 4 == 15:
        key = department.encode("utf-8")
        custom = bytes([len(key)]) + key
    raw = bytearray()
    if not isinstance(wheelboard, bool) or (added_height is not None and not wheelboard):
        raise ValueError("Board height requires an explicit wheelboard declaration")
    wheels, links = list(wheels), list(links)
    extra = () if added_height is None else (added_height,)
    box, records, shape = encode_case(axes, wheels, body, system=system, extra_lengths=extra)
    unit = "in" if box[0] & 1 else "mm"
    height = 0 if added_height is None else external_mm(added_height) / MM[unit]
    board = encode_length(height, geometry_scale(box[0]))
    flags = (_code(construction, CONSTRUCTIONS) | ((group is not None) << 4)
             | (wheelboard << 5) | ((len(board) == 6) << 6))
    doors = encode_openings(openings)
    raw.extend(shape + bytes([flags, len(doors), len(wheels), len(links)]))
    raw.extend(board + doors + records)
    asset = _uuid(uuid)
    gid = None
    if group is not None:
        gid = _uuid(group)
        if gid == asset:
            raise ValueError("Group cannot be the asset")
        raw.extend(gid)
    seen = set()
    for relation, target in links:
        other = _uuid(target)
        if other in (asset, gid) or (relation, other) in seen:
            raise ValueError("Invalid relationship target or duplicate")
        if relation == "wheelboard" and not wheelboard:
            raise ValueError("Wheelboard link requires declaration")
        seen.add((relation, other))
        raw.append(RELATIONS.index(relation)+1)
        raw.extend(other)
    return identity, custom, box, bytes(raw)


def encode_fine(uuid, department, object_type, axes, **detail):
    return _frame(PayloadType.FINE, b"".join(detail_parts(uuid, department, object_type, axes, **detail)), FINE_SIZE)


class _Reader:
    def __init__(self, data):
        self.data = data

    def take(self, n):
        if len(self.data) < n:
            raise ValueError("Truncated fine record")
        result, self.data = self.data[:n], self.data[n:]
        return result

    def byte(self):
        return self.take(1)[0]


def decode_fine(data):
    """Return exact quantities as input-compatible strings, including fractions."""
    result = parse_detail(_check(data, PayloadType.FINE, FINE_SIZE))
    if encode_fine(**result) != data:
        raise ValueError("Noncanonical fine payload")
    return result


def parse_detail(raw):
    """Parse identity, custom department, dimensions and the remaining fine fields.

    Trailing bytes are not inspected. The caller re-encodes the result to reject them.
    """
    r = _Reader(raw)
    result = _identity(r.take(17))
    if result["department"] is None:
        key = r.take(r.byte()).decode("utf-8")
        if department_code(key) != 15:
            raise ValueError("Noncanonical custom department")
        result["department"] = key
    flags = r.byte()
    box = bytes([flags]) + r.take(6 + 4*(flags & 14).bit_count())
    axes = decode_dimensions(box)
    unit = axes[0][1]
    result["system"] = "imperial" if unit == "in" else "metric"

    def quantity(v):
        return f"{v} {unit}" if v else None

    result["axes"] = [quantity(v) for v,_ in axes]
    tag = r.byte()
    length = (2 if tag & 32 else 0) + (2 if tag & 7 == 3 else 0) + 4*(tag >> 6).bit_count()
    model = decode_body(box, bytes([tag])+r.take(length))
    direction = model.get("axis") or model.get("taper_axis") or model.get("high_edge")
    result["body"] = Body(model["shape"], direction, quantity(model.get("origin", (0,0,0))[2]),
                          quantity(model.get("top_span")))
    config, n_open, n_wheel, n_link = r.take(4)
    if config & 128:
        raise ValueError("Reserved construction flag")
    result["construction"] = _key(config & 15, CONSTRUCTIONS)
    result["wheelboard"] = bool(config & 32)
    result["added_height"] = quantity(decode_length(r.take(6 if config & 64 else 2), geometry_scale(flags)))
    result["openings"] = decode_openings(r.take(n_open), n_open)
    block = bytearray()
    for _ in range(1 if flags & 64 else n_wheel):
        tag = r.byte()
        block.append(tag)
        base, mask = (6, 14) if tag & 128 else (10, 62)
        block.extend(r.take(base + 4*(tag & mask).bit_count()))
    if flags & 64:
        block.extend(r.take(1))
    mounts = decode_wheels(box, block, n_wheel)
    result["wheels"] = [(quantity(d), quantity(w), swivel, f"{x} {unit}", f"{y} {unit}",
                         f"{z} {unit}", brake) for d,w,swivel,x,y,z,brake in mounts]
    result["group"] = str(UUID(bytes=r.take(16))) if config & 16 else None
    result["links"] = []
    for _ in range(n_link):
        code = r.byte()
        if not 1 <= code <= len(RELATIONS):
            raise ValueError("Unknown relationship")
        result["links"].append((RELATIONS[code-1], str(UUID(bytes=r.take(16)))))
    return result


def encode_pair(*, name, **detail):
    coarse = encode_coarse(detail["uuid"], detail["department"], detail["object_type"], name)
    return coarse, encode_fine(**detail)


def decode_pair(coarse, fine):
    identity, detail = decode_coarse(coarse), decode_fine(fine)
    if coarse[7:24] != fine[7:24]:
        raise ValueError("Identity conflict between layers")
    return dict(detail, name=identity["name"])
