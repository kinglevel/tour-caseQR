"""Convert closed external case dimensions to exact millimetres offline."""
import argparse
from fractions import Fraction
import re

MM = {"mm": 1, "cm": 10, "m": 1000, "in": Fraction(127, 5),
      "ft": Fraction(1524, 5), "yd": Fraction(4572, 5)}


def _parse(text, allow_zero=False):
    """Return the exact span in millimetres as a rational number."""
    parts = str(text).strip().lower().replace(",", ".")
    total = Fraction(0)
    previous = None
    while parts:
        match = re.match(r"(?:(\d+)\s+)?(\d+/\d+|\d+(?:\.\d+)?)\s*(mm|cm|m|in|ft|yd)\b", parts)
        if not match:
            raise ValueError("Supply a dimension with units, e.g. 19 1/2 in")
        whole, amount, unit = match.groups()
        if previous and (previous, unit) != ("ft", "in"):
            raise ValueError("Only feet followed by inches may be combined")
        try:
            value = Fraction(amount)
        except ZeroDivisionError as exc:
            raise ValueError("Invalid fraction") from exc
        if whole and ("/" not in amount or value >= 1):
            raise ValueError("Expected a proper fraction after the whole number")
        total += (int(whole or 0) + value) * MM[unit]
        previous = unit
        parts = parts[match.end():].strip()
    if previous is None or (not allow_zero and total <= 0):
        raise ValueError("External dimensions must be positive")
    return total, previous


def external_mm(text):
    return _parse(text)[0]


SCALES = (1, 64, 100)


def compact(value, scale):
    ticks = value * scale
    return ticks.denominator == 1 and 0 <= ticks <= 65535


def select_scale(values):
    """Use all unsigned fine-layer lengths in the same base unit, including zeros."""
    values = tuple(values)
    return min(SCALES, key=lambda scale: sum(not compact(v, scale) for v in values))


def encode_length(value, scale):
    """Encode an exact nonnegative base-unit value. Six bytes means extended."""
    if value < 0:
        raise ValueError("Negative length")
    if compact(value, scale):
        return int(value * scale).to_bytes(2, "big")
    if value.numerator > 0xffffffff or value.denominator > 65535:
        raise ValueError(f"Outside exact length field range: {value}")
    return value.numerator.to_bytes(4, "big") + value.denominator.to_bytes(2, "big")


def decode_length(data, scale):
    if len(data) == 2:
        return Fraction(int.from_bytes(data, "big"), scale)
    if len(data) != 6:
        raise ValueError("Invalid length field size")
    n = int.from_bytes(data[:4], "big")
    d = int.from_bytes(data[4:], "big")
    if not d:
        raise ValueError("Invalid denominator")
    value = Fraction(n, d)
    if value.denominator != d or compact(value, scale):
        raise ValueError("Noncanonical length")
    return value


def encode_dimensions(width, depth, height, *, system=None, extra_lengths=()):
    """Return the bounding block. Other fine-layer lengths influence its shared scale."""
    parsed = [_parse(text) for text in (width, depth, height)]
    for text in extra_lengths:
        parsed.append(_parse(text, allow_zero=True))
    systems = {"imperial" if u in ("in", "ft", "yd") else "metric" for _, u in parsed}
    if system is None:
        if len(systems) != 1:
            raise ValueError("Mixed inputs require --system metric or --system imperial")
        system = systems.pop()
    if system not in ("metric", "imperial"):
        raise ValueError("Unknown fine-layer unit system")
    unit = "in" if system == "imperial" else "mm"
    values = [value / MM[unit] for value, _ in parsed]
    scale = select_scale(values)
    flags = int(system == "imperial") | (SCALES.index(scale) << 4)
    data = bytearray()
    for i, value in enumerate(values):
        field = encode_length(value, scale)
        if i < 3:
            data.extend(field)
            if len(field) == 6:
                flags |= 1 << (i + 1)
    return bytes([flags]) + data


def geometry_scale(flags):
    index = (flags >> 4) & 3
    if flags & 128 or index == 3:
        raise ValueError("Invalid dimension flags")
    return SCALES[index]


def decode_dimensions(data):
    if not data:
        raise ValueError("Invalid dimension flags")
    scale = geometry_scale(data[0])
    result = []
    pos = 1
    for i in range(3):
        wide = data[0] & (1 << (i + 1))
        end = pos + (6 if wide else 2)
        if end > len(data):
            raise ValueError("Incomplete dimension field")
        value = decode_length(data[pos:end], scale)
        if not value:
            raise ValueError("Nonpositive dimension")
        result.append((value, "in" if data[0] & 1 else "mm"))
        pos = end
    if pos != len(data):
        raise ValueError("Unexpected trailing bytes")
    return result


def display_mm(value):
    """Use a decimal when terminating, otherwise keep the exact fraction."""
    denominator = value.denominator
    for factor in (2, 5):
        while denominator % factor == 0:
            denominator //= factor
    if denominator != 1:
        return str(value)
    whole, remainder = divmod(value.numerator, value.denominator)
    digits = ""
    while remainder:
        digit, remainder = divmod(remainder * 10, value.denominator)
        digits += str(digit)
    return str(whole) + ("." + digits if digits else "")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for axis in ("width", "depth", "height"):
        parser.add_argument(axis)
    parser.add_argument("--system", choices=("metric", "imperial"))
    args = parser.parse_args()
    try:
        data = encode_dimensions(args.width, args.depth, args.height, system=args.system)
    except ValueError as exc:
        parser.error(str(exc))
    spans = decode_dimensions(data)
    print(" × ".join(f"{display_mm(v)} {u}" for v, u in spans))
    print(" × ".join(display_mm(v * MM[u]) for v, u in spans) + " mm")
    print(f"{len(data)} bytes: {data.hex()}")
