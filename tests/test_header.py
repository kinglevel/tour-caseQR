import unittest
from caseqr.header import encode_layer, decode_layer, UnsupportedVersion, PayloadType
from tools.capacity import coarse_bytes, fine_bytes


class HeaderTests(unittest.TestCase):
    def test_independent_layers(self):
        for kind, tag in [(PayloadType.COARSE, 0x01), (PayloadType.FINE, 0x41),
                          (PayloadType.ORIENTATION, 0x81)]:
            body = bytes(range(33))
            payload = encode_layer(body, kind=kind)
            self.assertEqual(payload, b"CASEQR" + bytes([tag]) + body)
            self.assertEqual(decode_layer(payload), (kind, 1, body))

    def test_all_tags(self):
        for tag in range(256):
            payload = b"CASEQR" + bytes([tag])
            if tag % 64 != 1:
                with self.assertRaises(UnsupportedVersion):
                    decode_layer(payload)
            elif tag >= 192:
                with self.assertRaises(ValueError):
                    decode_layer(payload)
            else:
                self.assertEqual(decode_layer(payload).kind, tag // 64)
        with self.assertRaises(ValueError):
            encode_layer(b"", kind=3)

    def test_invalid(self):
        for data in (b"", b"CASEQR", b"caseqr\x01", b"XCASEQR\x01"):
            with self.assertRaises(ValueError):
                decode_layer(data)
        with self.assertRaises(UnsupportedVersion):
            decode_layer(b"CASEQR\x02payload")

    def test_budgets(self):
        self.assertEqual(coarse_bytes("MAC AURA", department="lighting"), 40)
        self.assertEqual(fine_bytes(department="lighting", links=4), 160)
