import unittest
from zlib import crc32

from caseqr import decode_coarse, decode_pair, encode_pair
from caseqr.header import UnsupportedVersion
from caseqr.v2 import (IDENTITY_SIZE, MIDDLE_SIZE, NEAR_SIZE, decode_identity, decode_label,
                       decode_middle, encode_identity, encode_label)
from tools.vectors import examples


def sealed(data, before=b""):
    return data + crc32(before + data).to_bytes(4, "big")


class V2Tests(unittest.TestCase):
    def test_same_record_as_v1(self):
        for key, fields in examples().items():
            frames = encode_label(**fields)
            self.assertEqual([len(f) for f in frames], [IDENTITY_SIZE, MIDDLE_SIZE, NEAR_SIZE], key)
            self.assertEqual(decode_label(*frames), decode_pair(*encode_pair(**fields)), key)

    def test_identity_frame(self):
        fields = examples()["trunk"]
        far = encode_identity(fields["uuid"], fields["department"], fields["object_type"])
        self.assertEqual(far[:7], b"CASEQR\x02")
        self.assertEqual(far[7:23].hex(), fields["uuid"].replace("-", ""))
        self.assertEqual(far[23], 0x13)
        self.assertEqual(far[24:], crc32(far[:24]).to_bytes(4, "big"))
        self.assertEqual(decode_identity(far), dict(uuid=fields["uuid"], department="lighting", object_type="trunk"))
        self.assertEqual(encode_label(**fields)[0], far)
        self.assertIsNone(decode_identity(encode_label(**examples()["custom"])[0])["department"])

    def test_middle_frame(self):
        for key, fields in examples().items():
            far, middle, near = encode_label(**fields)
            record = decode_label(far, middle, near)
            summary = decode_middle(far, middle)
            for field in ("uuid", "object_type", "name", "axes", "system"):
                self.assertEqual(summary[field], record[field], key)
            self.assertEqual(middle[31:], crc32(far[:24] + middle[:31]).to_bytes(4, "big"))
            self.assertEqual(near[128:], crc32(far[:24] + middle[:31] + near[:128]).to_bytes(4, "big"))
        self.assertIsNone(decode_middle(*encode_label(**examples()["custom"])[:2])["department"])

    def test_versions_stay_apart(self):
        fields = examples()["trunk"]
        far = encode_label(**fields)[0]
        coarse = encode_pair(**fields)[0]
        with self.assertRaises(UnsupportedVersion):
            decode_coarse(far.ljust(40, b"\0"))
        with self.assertRaises(UnsupportedVersion):
            decode_identity(sealed(coarse[:24]))
        for tag in (0x42, 0x82, 0xC2):
            with self.assertRaises(ValueError):
                decode_identity(sealed(b"CASEQR" + bytes([tag]) + far[7:24]))

    def test_frames_are_bound(self):
        a, b = (encode_label(**examples()[key]) for key in ("trunk", "full"))
        with self.assertRaises(ValueError):
            decode_middle(a[0], b[1])
        with self.assertRaises(ValueError):
            decode_label(a[0], a[1], b[2])
        with self.assertRaises(ValueError):
            decode_label(b[0], a[1], a[2])
        # The same UUID with other dimensions still refuses the old near frame.
        changed = encode_label(**dict(examples()["trunk"], axes=["610 mm", "400 mm", "500 mm"]))
        self.assertEqual(changed[0], a[0])
        with self.assertRaises(ValueError):
            decode_label(changed[0], changed[1], a[2])

    def test_reject_damage_and_padding(self):
        far, middle, near = encode_label(**examples()["trunk"])
        for frames in ((far[:-1], middle, near), (far, middle + b"\0", near), (far, middle, near[:-1])):
            with self.assertRaises(ValueError):
                decode_label(*frames)
        flipped = bytes([far[0]]) + bytes([far[1] ^ 1]) + far[2:]
        with self.assertRaises(ValueError):
            decode_identity(flipped)
        padded = sealed(middle[:30] + b"\x01", far[:24])
        with self.assertRaises(ValueError):
            decode_middle(far, padded)
        stuffed = sealed(near[:127] + b"\x01", far[:24] + middle[:31])
        with self.assertRaises(ValueError):
            decode_label(far, middle, stuffed)
        for uuid in ("00000000-0000-0000-0000-000000000000", "ffffffff-ffff-ffff-ffff-ffffffffffff"):
            with self.assertRaises(ValueError):
                encode_identity(uuid, "audio", "rack")

    def test_capacity(self):
        # Everything a v1 fine frame can hold fits, and nothing is truncated when it does not.
        fields = examples()["full"]
        self.assertEqual(len(encode_pair(**fields)[1]), 160)
        encode_label(**fields)
        uid = "550e8400-e29b-41d4-a716-4466554400{:02x}".format
        with self.assertRaisesRegex(ValueError, "Near requires"):
            encode_label(**dict(fields, links=[("companion", uid(i)) for i in range(40, 46)]))
        for name in ("", "Å", "A"*17):
            with self.assertRaises(ValueError):
                encode_label(**dict(fields, name=name))


if __name__ == "__main__":
    unittest.main()
