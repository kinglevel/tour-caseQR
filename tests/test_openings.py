from itertools import product
import unittest
from caseqr.openings import Face, Mechanism, encode_openings, decode_openings
from tools.capacity import fine_bytes


class OpeningTests(unittest.TestCase):
    def test_all_bytes(self):
        pairs = list(product(Face, Mechanism))
        data = encode_openings(pairs)
        self.assertEqual(len(set(data)), 48)
        self.assertEqual(decode_openings(data, 48), pairs)
        for value in set(range(256)) - set(data):
            with self.assertRaises(ValueError):
                decode_openings(bytes([value]), 1)

    def test_rack(self):
        rack = [(Face.FRONT, Mechanism.REMOVABLE_LID),
                (Face.REAR, Mechanism.REMOVABLE_LID),
                (Face.TOP, Mechanism.HINGED_LID)]
        self.assertEqual(encode_openings(rack), bytes.fromhex("09 11 2A"))
        self.assertEqual(fine_bytes(department="audio", openings=rack), 110)

    def test_counts(self):
        for n in (0, 2, 255):
            drawers = [(Face.FRONT, Mechanism.DRAWER)] * n
            self.assertEqual(decode_openings(encode_openings(drawers), n), drawers)
        with self.assertRaises(ValueError):
            encode_openings(drawers * 2)
        with self.assertRaises(ValueError):
            decode_openings(b"", 1)
