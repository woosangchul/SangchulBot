import unittest

from homebot.ledger import normalize_code


class TestNormalizeCode(unittest.TestCase):
    def test_accepts_code_or_link_command(self):
        self.assertEqual(normalize_code("A1B2C3D4"), "A1B2C3D4")
        self.assertEqual(normalize_code("  a1b2c3d4 "), "a1b2c3d4")
        self.assertEqual(normalize_code("연동 A1B2C3D4"), "A1B2C3D4")

    def test_rejects_invalid(self):
        for value in ["", "abc", "A1B2C3D4E5F6G7", "A1B2 C3D4", "<script>", "연동"]:
            self.assertIsNone(normalize_code(value), value)


if __name__ == "__main__":
    unittest.main()
