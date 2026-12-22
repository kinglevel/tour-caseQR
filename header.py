"""CaseQR header codec. The body remains opaque."""
from enum import IntEnum
from typing import NamedTuple

MAGIC = b"CASEQR"
VERSION = 1
HEADER_SIZE = len(MAGIC) + 1


class PayloadType(IntEnum):
    COARSE = 0
    FINE = 1
    ORIENTATION = 2


class UnsupportedVersion(ValueError):
    """Recognizable CaseQR signature with an unsupported format version."""


class Layer(NamedTuple):
    kind: PayloadType
    version: int
    body: bytes


def encode_layer(body: bytes, *, kind: PayloadType) -> bytes:
    tag = (PayloadType(kind) << 6) | VERSION
    return MAGIC + bytes([tag]) + body


def decode_layer(payload: bytes) -> Layer:
    if not payload.startswith(MAGIC):
        raise ValueError("Missing CaseQR signature")
    if len(payload) < HEADER_SIZE:
        raise ValueError("Missing CaseQR type and version")
    tag = payload[len(MAGIC)]
    version = tag & 0x3f
    if version != VERSION:
        raise UnsupportedVersion(f"Unsupported CaseQR version {version}")
    if tag >> 6 == 3:
        raise ValueError("Reserved CaseQR payload type")
    return Layer(PayloadType(tag >> 6), version, payload[HEADER_SIZE:])
