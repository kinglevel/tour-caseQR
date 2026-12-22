"""CaseQR opening records. The fine-layer header carries the count."""
from enum import IntEnum
from caseqr.orientation import Face


class Mechanism(IntEnum):
    UNSPECIFIED = 0
    REMOVABLE_LID = 1
    HINGED_LID = 2
    LIFT_OFF_SHELL = 3
    SLIDING_PANEL = 4
    DRAWER = 5
    FOLDING_DOOR = 6
    CUSTOM = 7


def encode_openings(openings):
    data = bytearray()
    for face, mechanism in openings:
        if len(data) == 255:
            raise ValueError("Opening count exceeds one byte")
        data.append((Face(face) << 3) | Mechanism(mechanism))
    return bytes(data)


def decode_openings(data, count):
    if not 0 <= count <= 255 or len(data) != count:
        raise ValueError("Invalid opening count")
    if any(value & 0xC0 for value in data):
        raise ValueError("Reserved opening bits must be zero")
    return [(Face(value >> 3), Mechanism(value & 7)) for value in data]
