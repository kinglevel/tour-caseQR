import unittest
from fractions import Fraction
from caseqr.geometry import Body, encode_case, decode_body, VARIANTS
from caseqr.wheels import decode_wheels

BOX = ("600 mm", "400 mm", "500 mm")


class PrimitiveTests(unittest.TestCase):
    def test_all_orientations(self):
        for shape, options in VARIANTS.items():
            for direction in options:
                span = "12 in" if shape == "trapezoid" else None
                box, _, data = encode_case(("24 in",)*3, [], Body(shape, direction, top_span=span))
                model = decode_body(box, data)
                self.assertEqual(model["shape"], shape)
                self.assertEqual(len(data), 3 if span else 1)
                if direction:
                    self.assertIn(direction, model.values())
                if shape == "custom":
                    self.assertNotIn("size", model)

    def test_separate_body_and_wheels(self):
        wheels = [("100 mm", "32 mm", True, x, y, "125 mm", True)
                  for x in ("50 mm", "550 mm") for y in ("40 mm", "360 mm")]
        box, block, body = encode_case(BOX, wheels, Body("cuboid", bottom="125 mm"))
        self.assertEqual(decode_body(box, body)["size"], (600, 400, 375))
        self.assertEqual(len(decode_wheels(box, block, 4)), 4)
        self.assertEqual((len(block), len(body)), (12, 3))

    def test_fraction(self):
        box, _, data = encode_case(BOX, [], Body("trapezoid", "x", "1/3 mm", "355.25 mm"))
        model = decode_body(box, data)
        self.assertEqual(model["origin"][2], Fraction(1,3))
        self.assertEqual(model["top_span"], Fraction(1421,4))

    def test_invalid(self):
        for body in (Body("cuboid", bottom="500 mm"), Body("cylinder", "x"),
                     Body("trapezoid","y",top_span="401 mm"), Body("wedge","top")):
            with self.assertRaises(ValueError):
                encode_case(BOX, [], body)
        box, _, _ = encode_case(BOX, [], Body("custom"))
        for bad in (b"", b"\x05", b"\x21", b"\x41", b"\x81", b"\x01\x00"):
            with self.assertRaises(ValueError):
                decode_body(box, bad)
