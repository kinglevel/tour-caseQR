"""Offline EventNaming reference implementation. No network or third-party packages."""
import argparse
import json
import re
from pathlib import Path

RULES = json.loads(Path(__file__).with_name("naming.json").read_text(encoding="utf-8"))
PROFILE = RULES["profiles"]["caseqr"]
LIMIT = PROFILE["limit"]
ALPHABET = PROFILE["alphabet"]


def validate(name):
    """Check the final operator-approved field without changing it."""
    if not isinstance(name, str) or not name.strip():
        raise ValueError("Equipment name is required")
    if len(name) > LIMIT:
        raise ValueError(f"Name exceeds {LIMIT} characters")
    if any(c not in ALPHABET for c in name):
        raise ValueError("Unsupported character in equipment name")
    return name


def normalize(text):
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Enter a nonempty name")
    if not text.isascii():
        raise ValueError("Non-ASCII input requires an operator spelling")
    text = " ".join(text.upper().split())
    if any(c not in ALPHABET for c in text):
        raise ValueError("Unsupported punctuation requires operator review")
    return text


def measurement(value, unit):
    """Format an explicit quantity without converting, rounding or inferring units."""
    unit = {"meter": "metre", "millimeter": "millimetre", "centimeter": "centimetre",
            "kilometer": "kilometre"}.get(unit, unit)
    rule = RULES["measurements"].get(unit)
    if not rule or not isinstance(value, str) or not re.fullmatch(r"[0-9]+(?:[.,][0-9]+)?", value):
        raise ValueError("Supply a decimal number and a supported unit key")
    value = value.replace(",", ".")
    if "." in value and not rule["fractional"]:
        raise ValueError("Channel counts must be whole numbers")
    return value + rule["suffix"]


def suggest(text, accessory=None, manufacturer=None, measure=None):
    """Return a suggestion for review. Never slice a word to fit."""
    base = normalize(text)
    if measure is not None:
        base += " " + measurement(*measure)
    if accessory is not None and accessory not in RULES["suffixes"]:
        raise ValueError("Unknown accessory")
    suffixes = RULES["suffixes"][accessory] if accessory else ["", ""]
    candidates = [(base, False)]
    if manufacturer is not None:
        prefix = normalize(manufacturer) + " "
        if not base.startswith(prefix):
            raise ValueError("Manufacturer must match the leading words")
        candidates.append((base[len(prefix):], True))

    for body, removed in candidates:
        compact = " ".join(RULES["words"].get(word, word) for word in body.split())
        for stem, suffix in ((body, suffixes[0]), (body, suffixes[1]),
                             (compact, suffixes[0]), (compact, suffixes[1])):
            label = (stem + " " + suffix).rstrip()
            if len(label) <= LIMIT:
                return {"name": validate(label), "manufacturer_removed": removed}
    raise ValueError(f"No suggestion fits {LIMIT} characters. Enter a shorter name manually.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--accessory", choices=RULES["suffixes"])
    parser.add_argument("--manufacturer", help="Allow omission of this exact leading brand")
    parser.add_argument("--measure", nargs=2, metavar=("VALUE", "UNIT"),
                        help="Append a quantity using " + ", ".join(RULES["measurements"]))
    args = parser.parse_args()
    try:
        print(json.dumps(suggest(args.name, args.accessory, args.manufacturer, args.measure)))
    except ValueError as error:
        parser.error(str(error))
