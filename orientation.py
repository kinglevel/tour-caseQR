"""Universal CaseQR orientation payloads, independent of the optical carrier."""
from enum import IntEnum
from zlib import crc32

from header import HEADER_SIZE, PayloadType, decode_layer, encode_layer


class Face(IntEnum):
    FRONT = 1
    REAR = 2
    LEFT = 3
    RIGHT = 4
    TOP = 5
    BOTTOM = 6


def encode_orientation(face: Face) -> bytes:
    prefix = encode_layer(bytes([Face(face)]), kind=PayloadType.ORIENTATION)
    return prefix + crc32(prefix).to_bytes(4, "big")


def decode_orientation(payload: bytes) -> Face:
    if len(payload) != HEADER_SIZE + 5:
        raise ValueError("Invalid orientation payload length")
    layer = decode_layer(payload)
    if layer.kind != PayloadType.ORIENTATION:
        raise ValueError("Expected orientation marker")
    if crc32(payload[:-4]) != int.from_bytes(payload[-4:], "big"):
        raise ValueError("Orientation checksum mismatch")
    return Face(layer.body[0])


if __name__ == "__main__":
    for face in Face:
        print(face.name, encode_orientation(face).hex(" "))
