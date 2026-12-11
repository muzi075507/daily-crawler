"""Tests for the daily crawler (standard library unittest, no network)."""

import csv
import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from crawler.funds import parse_nav_payload  # noqa: E402
from crawler.gold import parse_gold_payload  # noqa: E402
from crawler.http import get_json  # noqa: E402
from crawler.trending import (build_search_url, parse_trending_payload,
                              since_date)  # noqa: E402
from crawler.run_all import append_csv  # noqa: E402


class TestGetJsonRetry(unittest.TestCase):
    def test_retries_then_succeeds(self):
        calls = {"n": 0}

        class FakeResp:
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self): return b'{"ok": true}'

        def flaky(*a, **k):
            calls["n"] += 1
            if calls["n"] < 3:
                raise ConnectionError("dropped")
            return FakeResp()

        with patch("crawler.http.urllib.request.urlopen", side_effect=flaky), \
             patch("crawler.http.json.load", return_value={"ok": True}), \
             patch("crawler.http.time.sleep", return_value=None):
            self.assertEqual(get_json("http://x", {}), {"ok": True})
            self.assertEqual(calls["n"], 3)


class TestParseNav(unittest.TestCase):
    def test_latest_nav_row(self):
        payload = {"Data": {"LSJZList": [
            {"FSRQ": "2026-12-09", "DWJZ": "2.0727", "JZZZL": "0.60"},
            {"FSRQ": "2026-12-08", "DWJZ": "2.0603", "JZZZL": "0.83"},
        ]}}
        nav = parse_nav_payload(payload)
        self.assertEqual(nav["date"], "2026-12-09")
        self.assertAlmostEqual(nav["nav"], 2.0727)
        self.assertAlmostEqual(nav["change_pct"], 0.60)

    def test_empty_list_returns_none(self):
        self.assertIsNone(parse_nav_payload({"Data": {"LSJZList": []}}))

    def test_missing_change_is_none(self):
        payload = {"Data": {"LSJZList": [
            {"FSRQ": "2026-12-09", "DWJZ": "1.0000", "JZZZL": ""}]}}
        self.assertIsNone(parse_nav_payload(payload)["change_pct"])


class TestParseGold(unittest.TestCase):
    def test_price(self):
        payload = {"price": 3657.05, "updatedAt": "2026-12-11T02:20:53Z"}
        gold = parse_gold_payload(payload)
        self.assertAlmostEqual(gold["price_usd"], 3657.05)
        self.assertEqual(gold["updated_at"], "2026-12-11T02:20:53Z")


class TestParseTrending(unittest.TestCase):
    def test_items(self):
        payload = {"items": [
            {"full_name": "a/b", "html_url": "https://github.com/a/b",
             "stargazers_count": 123, "language": "Python",
             "description": "does things"},
            {"full_name": "c/d", "html_url": "https://github.com/c/d",
             "stargazers_count": 45, "language": None, "description": None},
        ]}
        repos = parse_trending_payload(payload)
        self.assertEqual(len(repos), 2)
        self.assertEqual(repos[0]["stars"], 123)
        self.assertEqual(repos[1]["language"], "")
        self.assertEqual(repos[1]["description"], "")

    def test_since_date(self):
        from datetime import date
        self.assertEqual(since_date(7, today=date(2026, 12, 11)),
                         "2026-12-04")

    def test_search_url_encodes_gt(self):
        from datetime import date
        url = build_search_url(7, 10, today=date(2026, 12, 11))
        self.assertNotIn("created:>", url)
        self.assertIn("created%3A%3E2026-12-04", url)


class TestAppendCsv(unittest.TestCase):
    def test_dedup(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "x.csv")
            rows = [{"date": "2026-12-11", "code": "021000", "nav": "2.07"}]
            n1 = append_csv(path, ["date", "code", "nav"], rows, ["date", "code"])
            n2 = append_csv(path, ["date", "code", "nav"], rows, ["date", "code"])
            self.assertEqual((n1, n2), (1, 0))
            with open(path, encoding="utf-8") as f:
                self.assertEqual(len(list(csv.DictReader(f))), 1)


if __name__ == "__main__":
    unittest.main()
