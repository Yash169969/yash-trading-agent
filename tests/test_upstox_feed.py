import unittest
from datetime import datetime
from zoneinfo import ZoneInfo

from market_data.upstox_feed import completed_candles, normalize_candles


class UpstoxFeedTests(unittest.TestCase):
    def test_normalizes_and_sorts_candles(self):
        payload = {
            "status": "success",
            "data": {"candles": [
                ["2026-12-30T09:16:00+05:30", 101, 103, 100, 102, 900, 0],
                ["2026-12-30T09:15:00+05:30", 100, 102, 99, 101, 800, 0],
            ]},
        }
        rows = normalize_candles(payload)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["open"], 100)
        self.assertLess(rows[0]["timestamp"], rows[1]["timestamp"])

    def test_drops_forming_candle(self):
        tz = ZoneInfo("Asia/Kolkata")
        now = datetime.fromisoformat("2026-12-30T09:17:30+05:30").astimezone(tz)
        rows = [
            {"timestamp": "2026-12-30T09:15:00+05:30"},
            {"timestamp": "2026-12-30T09:16:00+05:30"},
            {"timestamp": "2026-12-30T09:17:00+05:30"},
        ]
        self.assertEqual(len(completed_candles(rows, now)), 2)

    def test_rejects_bad_payload(self):
        with self.assertRaises(ValueError):
            normalize_candles({"status": "error", "data": {}})


if __name__ == "__main__":
    unittest.main()
