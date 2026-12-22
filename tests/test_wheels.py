from fractions import Fraction
import unittest
from caseqr.wheels import encode_geometry, decode_wheels

BOX = ("600 mm", "400 mm", "500 mm")


def wheel(i, diameter="100 mm", swivel=True):
    return (diameter, "32 mm", swivel, f"{i*10} mm", "0 mm", "125 mm", i % 2 == 0)


class WheelTests(unittest.TestCase):
    def test_shared(self):
        for types, size in [(1, 32), (2, 36), (4, 44), (9, 44)]:
            rows = [wheel(i, f"{100+i%types} mm") for i in range(4)]
            box, block = encode_geometry(BOX, rows)
            self.assertEqual(len(block), size)
            self.assertEqual(decode_wheels(box, block, 4),
                             [(100+i%types, 32, True, 10*i, 0, 125, i%2==0) for i in range(4)])

    def test_swivel_and_reference_limit(self):
        rows = [wheel(0), wheel(1, swivel=False)] + [wheel(i, f"{i+101} mm") for i in range(8)]
        box, block = encode_geometry(BOX, rows * 2)
        decoded = decode_wheels(box, block, 20)
        self.assertEqual(decoded[:10], decoded[10:])
        self.assertNotEqual(decoded[0][2], decoded[1][2])
        self.assertEqual(len(block), 12*11+8*7)

    def test_exact_fallback(self):
        row = ("3 1/8 in", "1/3 in", True, "1/7 in", "0 in", "4 in", False)
        box, block = encode_geometry(("20 in",)*3, [row]*2)
        self.assertEqual(box[0], 17)
        self.assertEqual(decode_wheels(box, block, 2),
                         [(Fraction(25,8), Fraction(1,3), True, Fraction(1,7), 0, 4, False)]*2)

    def test_invalid(self):
        box, block = encode_geometry(BOX, [wheel(0)])
        for bad in (block[:-1], block+b"x", bytes([128])+bytes(6)):
            with self.assertRaises(ValueError):
                decode_wheels(box, bad, 1)
        with self.assertRaises(ValueError):
            encode_geometry(BOX, [wheel(0, "0 mm")])

    def test_corner_orders_and_brakes(self):
        from itertools import permutations
        points = [(50, 40), (550, 40), (50, 360), (550, 360)]
        for order in permutations(points):
            for mask in range(16):
                rows = [("100 mm", "32 mm", True, f"{x} mm", f"{y} mm", "125 mm", bool(mask & 1<<i))
                        for i, (x, y) in enumerate(order)]
                box, block = encode_geometry(BOX, rows)
                self.assertEqual(len(block), 12)
                self.assertEqual(decode_wheels(box, block, 4),
                                 [(100, 32, True, x, y, 125, rows[i][-1]) for i,(x,y) in enumerate(order)])

    def test_corner_fallback(self):
        rows = [("4 in", "1 in", False, x, y, "5 in", True)
                for x in ("1/3 in", "19 2/3 in") for y in ("1 in", "19 in")]
        box, block = encode_geometry(("20 in",)*3, rows)
        self.assertEqual(len(block), 16)
        self.assertEqual(decode_wheels(box, block, 4)[2][3], Fraction(59,3))
        for bad in [block[:-1], block[:-1]+b"\xff"]:
            with self.assertRaises(ValueError):
                decode_wheels(box, bad, 4)
        rows[0] = (*rows[0][:3], "0.333 in", *rows[0][4:])
        box, block = encode_geometry(("20 in",)*3, rows)
        self.assertFalse(box[0] & 64)
        self.assertEqual(decode_wheels(box, block, 4)[0][3], Fraction(333,1000))
