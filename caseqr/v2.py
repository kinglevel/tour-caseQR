"""CaseQR binary draft v2. The same fields as v1, split into three frames by reading distance.

The identity frame stands alone. The middle and near frames carry no header. Their checksums
also cover the frames before them, so a frame cannot be combined with another object's identity.
"""
from zlib import crc32

from caseqr import (_identity, detail_parts, pack_name, parse_detail,
                    unpack_name, _prefix)
from caseqr.dimensions import decode_dimensions
from caseqr.header import PayloadType, decode_layer, encode_layer

VERSION = 2
IDENTITY_SIZE, MIDDLE_SIZE, NEAR_SIZE = 28, 35, 132


def _sealed(data, size, kind, before=b""):
    if len(data) + 4 > size:
        raise ValueError(f"{kind} requires {len(data)+4} bytes, limit {size}")
    data = data.ljust(size-4, b"\x00")
    return data + crc32(before + data).to_bytes(4, "big")


def _opened(frame, size, before=b""):
    if len(frame) != size:
        raise ValueError("Incorrect frame length")
    if crc32(before + frame[:-4]) != int.from_bytes(frame[-4:], "big"):
        raise ValueError("Wrong frame or CRC")
    return frame[:-4]


def encode_identity(uuid, department, object_type):
    body = _prefix(uuid, department, object_type)
    return _sealed(encode_layer(body, kind=PayloadType.COARSE, version=VERSION), IDENTITY_SIZE, "Identity")


def decode_identity(frame):
    """UUID, object type and department. A custom department is None until the near frame is read."""
    layer = decode_layer(_opened(frame, IDENTITY_SIZE) + frame[-4:], versions=(VERSION,))
    if layer.kind != PayloadType.COARSE:
        raise ValueError("Version 2 defines the identity frame only")
    return _identity(layer.body[:-4])


def encode_label(*, name, **detail):
    """Return the identity, middle and near frames of one label."""
    identity, custom, box, rest = detail_parts(**detail)
    far = encode_identity(detail["uuid"], detail["department"], detail["object_type"])
    if far[7:24] != identity:
        raise ValueError("Identity mismatch")
    middle = _sealed(pack_name(name) + box, MIDDLE_SIZE, "Middle", far[:-4])
    near = _sealed(custom + rest, NEAR_SIZE, "Near", far[:-4] + middle[:-4])
    return far, middle, near


def decode_middle(identity, middle):
    """Name and external dimensions. Requires the identity frame of the same label."""
    record = decode_identity(identity)
    body = _opened(middle, MIDDLE_SIZE, identity[:-4])
    record["name"] = unpack_name(body[:12])
    flags = body[12]
    size = 7 + 4*(flags & 14).bit_count()
    if any(body[12+size:]):
        raise ValueError("Nonzero middle padding")
    axes = decode_dimensions(body[12:12+size])
    unit = axes[0][1]
    record.update(system="imperial" if unit == "in" else "metric", axes=[f"{v} {unit}" for v, _ in axes])
    return record


def decode_label(identity, middle, near):
    """The complete record. Rejects frames from different labels and noncanonical bytes."""
    summary = decode_middle(identity, middle)
    head, body = identity[:-4], middle[:-4]
    rest = _opened(near, NEAR_SIZE, head + body)
    size = 7 + 4*(body[12] & 14).bit_count()
    custom = rest[:1+rest[0]] if head[23] >> 4 == 15 else b""
    record = parse_detail(head[7:] + custom + body[12:12+size] + rest[len(custom):])
    record["name"] = summary["name"]
    if encode_label(**record) != (identity, middle, near):
        raise ValueError("Noncanonical label")
    return record
