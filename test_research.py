"""Offline regression tests use captured text shape and deliberately changed amounts."""

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import research


class ResearchTests(unittest.TestCase):
    def test_price_patterns(self):
        self.assertEqual(
            research.extract(
                ["Free", "$0/mo", "Growth", "$49", "/ month", "Extra $1/1000"]
            ),
            [(["Free", "$0/mo", "Growth"], 4900)],
        )
        self.assertFalse(research.extract(["Pro", "$3/year", "Custom", "contact us"]))

    def test_unknown_site(self):
        with self.assertRaises(ValueError):
            research.run(["example.org"])

    def test_replay_refreshes_price_and_bad_mapping_cannot_overwrite(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(
            research, "store", Path(folder) / "db.json"
        ), patch.object(research, "sync_playwright") as w, patch.object(
            research, "learn"
        ) as learn:
            page = (
                w.return_value.__enter__.return_value.chromium.launch.return_value.new_page.return_value
            )
            page.url = "https://resend.com/pricing"
            page.locator.return_value.inner_text.return_value = (
                "Pro\nRecommended\n$23.45 / mo\nScale\nRecommended\n$95 / mo"
            )
            research.store.write_text(
                json.dumps({"skills": {"Resend": [2]}, "runs": []})
            )
            run = research.run(["Resend"])["runs"][0]
            self.assertEqual(run["rows"][0]["cents"], 2345)
            learn.assert_not_called()
            before = research.store.read_bytes()
            page.locator.return_value.inner_text.return_value = "Unverified\n$1/mo"
            learn.return_value.output.plan = "Unverified"
            with self.assertRaises(ValueError):
                research.run(["Resend"])
            self.assertEqual(before, research.store.read_bytes())
