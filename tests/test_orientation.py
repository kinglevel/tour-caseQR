import unittest
from zlib import crc32
from caseqr.orientation import Face, encode_orientation, decode_orientation


class OrientationTests(unittest.TestCase):
    def test_faces(self):
        for face in Face:
            payload = encode_orientation(face)
            self.assertEqual(len(payload), 12)
            self.assertEqual(decode_orientation(payload), face)
        self.assertEqual(encode_orientation(Face.FRONT).hex(), "43415345515281017353c24f")

    def test_single_bit_damage(self):
        for face in Face:
            for bit in range(96):
                damaged = bytearray(encode_orientation(face))
                damaged[bit // 8] ^= 1 << (bit % 8)
                with self.assertRaises(ValueError):
                    decode_orientation(bytes(damaged))

    def test_wrong_payload(self):
        valid = encode_orientation(Face.TOP)
        for payload in (valid[:-1], valid + b"x"):
            with self.assertRaises(ValueError):
                decode_orientation(payload)
        for prefix in (b"CASEQR\x81\x00", b"CASEQR\x81\x07", b"CASEQR\x01\x01"):
            with self.assertRaises(ValueError):
                decode_orientation(prefix + crc32(prefix).to_bytes(4, "big"))
