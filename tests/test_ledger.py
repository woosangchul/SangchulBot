import unittest

from homebot.config import _load_ledger
from homebot.ledger import Extraction, parse_link_command, sanitize

GOOD = dict(
    channel_id=4,
    api_base_url="https://example.vercel.app/",
    bot_api_secret="s",
    gemini_api_key="k",
)


class TestLedger(unittest.TestCase):
    def test_link_command(self):
        self.assertEqual(parse_link_command("연동 A1B2C3D4"), "A1B2C3D4")
        self.assertEqual(parse_link_command("  연동   a1b2c3  "), "a1b2c3")
        self.assertIsNone(parse_link_command("연동"))
        self.assertIsNone(parse_link_command("입금 50,000원"))

    def test_sanitize(self):
        ok = Extraction(flow_type="INCOME", amount=50000, memo=" 월급 ", trans_date="2027-01-01")
        self.assertEqual(sanitize(ok)["memo"], "월급")
        for flow, amount in [("IGNORE", 0), ("INCOME", 0), ("EXPENSE", -5), ("INCOME", 10**12), ("TRANSFER", 100)]:
            bad = Extraction(flow_type=flow, amount=amount, memo="", trans_date="2027-01-01")
            self.assertIsNone(sanitize(bad))

    def test_config_without_ledger(self):
        self.assertIsNone(_load_ledger(None, 3))

    def test_config_with_ledger(self):
        ledger = _load_ledger(GOOD, 3)
        self.assertEqual(ledger.channel_id, 4)
        self.assertEqual(ledger.api_base_url, "https://example.vercel.app")
        self.assertEqual(ledger.gemini_model, "gemini-2.5-flash")

    def test_config_rejects_bad_ledger(self):
        for patch in [
            dict(channel_id=3),
            dict(channel_id="4"),
            dict(api_base_url="http://insecure.example"),
            dict(bot_api_secret=""),
            dict(gemini_api_key=" "),
        ]:
            with self.assertRaises(ValueError, msg=str(patch)):
                _load_ledger({**GOOD, **patch}, 3)
        with self.assertRaises(ValueError):
            _load_ledger("x", 3)


if __name__ == "__main__":
    unittest.main()
