import unittest
from caseqr.dimensions import external_mm, encode_dimensions, decode_dimensions, MM, display_mm


class Dimensions(unittest.TestCase):
    def test_exact(self):
        for text, expected in [("5 in", 127), ("1 ft", "304.8"), ("1 yd", "914.4"),
                               ("19 1/2 IN", "495.3"), ("1/8 in", "3.175"), ("0,6 m", 600),
                               ("12.7 cm", 127), ("600 mm", 600), ("1 ft 3 in", 381),
                               ("2 ft 1 1/2 in", "647.7")]:
            with self.subTest(text=text):
                self.assertEqual(display_mm(external_mm(text)), str(expected))

    def test_wire_precision(self):
        for axes, size in [(("600 mm", "1 m", "2 cm"), 7),
                           (("19 1/2 in", "2 ft", "2 ft 1 1/2 in"), 7),
                           (("1/3 in", "0.001 in", "2,5 in"), 15)]:
            data = encode_dimensions(*axes)
            self.assertEqual(len(data), size)
            spans = decode_dimensions(data)
            self.assertEqual([v*MM[u] for v,u in spans], list(map(external_mm, axes)))
            self.assertEqual(encode_dimensions(*(f"{v} {u}" for v,u in spans)), data)
        self.assertEqual([u for v,u in spans], ["in"] * 3)
        with self.assertRaises(ValueError):
            encode_dimensions("1/65536 in", "1 in", "1 in")
        for data in [b"", b"\xff", bytes(7), bytes(6), bytes(20)]:
            with self.assertRaises(ValueError):
                decode_dimensions(data)

    def test_shared_system(self):
        axes = ("19 1/2 in", "600 mm", "2 ft 1 1/2 in")
        with self.assertRaises(ValueError):
            encode_dimensions(*axes)
        for system, unit, size in [("metric", "mm", 7), ("imperial", "in", 11)]:
            data = encode_dimensions(*axes, system=system)
            self.assertEqual(len(data), size)
            spans = decode_dimensions(data)
            self.assertEqual([u for _, u in spans], [unit] * 3)
            self.assertEqual([v*MM[u] for v,u in spans], list(map(external_mm, axes)))

    def test_invalid(self):
        for text in ("", "19", "0 mm", "-5 in", "1/0 in", "2 4 in", "12 lb", "1 m 5 in"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                external_mm(text)

    def test_scale_selection(self):
        for axes, mode, size in [
            (("25.75", "21.5", "13"), 1, 7),
            (("24.75", "25.75", "31.75"), 1, 7),
            (("32.58", "18.40", "11.02"), 2, 7),
            (("19.125", "18.40", "11.02"), 2, 11),
            (("1/3", "1/7", "1/9"), 0, 19)]:
            data = encode_dimensions(*(x + " in" for x in axes))
            self.assertEqual((data[0] >> 4, len(data)), (mode, size))
            self.assertEqual([v*MM[u] for v,u in decode_dimensions(data)],
                             [external_mm(x + " in") for x in axes])

    def test_wheel_changes_shared_scale(self):
        axes = ("20 in", "24 in", "32 in")
        raw = encode_dimensions(*axes)
        combined = encode_dimensions(*axes, extra_lengths=["3 1/8 in", "0 in"])
        self.assertEqual((raw[0], combined[0]), (1, 17))
        self.assertEqual(decode_dimensions(raw), decode_dimensions(combined))
        with self.assertRaises(ValueError):
            decode_dimensions(bytes([0x30]) + raw[1:])
