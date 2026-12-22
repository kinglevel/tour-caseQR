import json
from pathlib import Path
import unittest
from zlib import crc32

from caseqr import (Body, decode_pair, decode_coarse, decode_fine, encode_coarse,
                    encode_pair, encode_fine, ALPHABET)
from tools.vectors import examples, fixtures


def signed(data):
    return data[:-4] + crc32(data[:-4]).to_bytes(4,"big")


class FrameTests(unittest.TestCase):
    def test_vectors(self):
        actual = json.loads((Path(__file__).resolve().parents[1] / "vectors.json").read_text(encoding="utf-8"))
        self.assertEqual(actual, json.loads(json.dumps(fixtures(),default=vars)))
        for key, row in actual["labels"].items():
            fields = row["input"]
            if "body" in fields:
                fields["body"] = Body(**fields["body"])
            pair = bytes.fromhex(row["coarse"]), bytes.fromhex(row["fine"])
            self.assertEqual(encode_pair(**fields), pair)
            self.assertEqual(tuple(map(len,pair)), (40,160))
            self.assertEqual(encode_pair(**decode_pair(*pair)),pair)
            self.assertEqual(decode_pair(*pair)["department"],fields["department"])

    def test_names(self):
        for char in ALPHABET:
            data = encode_coarse(examples()["trunk"]["uuid"],"lighting","rack","A"+char)
            self.assertEqual(decode_coarse(data)["name"],"A"+char)

    def test_disagree(self):
        coarse,fine = encode_pair(**examples()["trunk"])
        for attr,value in [("uuid",examples()["custom"]["uuid"]),("department","audio"),
                           ("object_type","rack")]:
            fields = examples()["trunk"]
            fields[attr] = value
            with self.assertRaises(ValueError):
                decode_pair(coarse,encode_pair(**fields)[1])

    def test_corruption(self):
        coarse,fine = encode_pair(**examples()["trunk"])
        for frame,decode in [(coarse,decode_coarse),(fine,decode_fine)]:
            for bit in range(len(frame)*8):
                bad = bytearray(frame)
                bad[bit//8] ^= 1<<(bit%8)
                with self.assertRaises(ValueError):
                    decode(bytes(bad))
            for bad in (frame[:-1], frame+b"X"):
                with self.assertRaises(ValueError):
                    decode(bad)
        for i in (0, 6, 24, 155):
            with self.assertRaises(ValueError):
                decode_fine(signed(fine[:i]+b"\xff"+fine[i+1:]))
        with self.assertRaises(ValueError):
            decode_coarse(signed(coarse[:24]+bytes(12)+coarse[36:]))

    def test_limits(self):
        fields = examples()["full"]
        fields["openings"].append((5,2))
        with self.assertRaisesRegex(ValueError,"161 bytes"):
            encode_pair(**fields)
        fields = examples()["untagged"]
        fields["links"] = [("wheelboard", fields["uuid"])]
        with self.assertRaises(ValueError):
            encode_pair(**fields)

    def test_bad_counts_and_mount(self):
        _, fine = encode_pair(**examples()["trunk"])
        for offset in (35, 36, 37):
            with self.assertRaises(ValueError):
                decode_fine(signed(fine[:offset]+b"\xff"+fine[offset+1:]))
        values = examples()["board"]
        values["wheels"][0] = ("3 in", "1 in", True, "99 in", "2 in", "4 in", True)
        with self.assertRaises(ValueError):
            encode_pair(**values)

    def test_semantic_errors_with_valid_crc(self):
        _, fine = encode_pair(**examples()["custom"])
        with self.assertRaises(ValueError):
            decode_fine(signed(fine[:25]+b"\xff"+fine[26:]))
        fields = examples()["trunk"]
        fields["links"] = [("companion", examples()["board"]["uuid"])]*2
        with self.assertRaises(ValueError):
            encode_pair(**fields)
