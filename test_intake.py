import csv
import unittest
from pathlib import Path

from intake import preview


class IntakeTests(unittest.TestCase):
    def setUp(self):
        with Path(__file__).with_name("enquiries.csv").open() as source:
            self.rows = list(csv.DictReader(source))

    def test_fixture_totals(self):
        self.assertEqual(preview(self.rows)["summary"],
                         {"lead_records": 2, "enquiries": 3, "replays": 1, "review": 3})

    def test_repeat_contact_retains_both_reply_channels(self):
        result = preview(self.rows[:3])
        self.assertEqual([e["reply_channel"] for e in result["enquiries"]], ["email", "whatsapp"])
        self.assertEqual(result["lead_upsert"], {"duplicate_check_fields": ["Email"], "data": [
            {"Email": "mira@example.test", "Company": "Harbour Demo Travel", "Last_Name": "Rao"}]})

    def test_shared_mailbox_conflicts_are_order_independent(self):
        for rows in (self.rows[-2:], self.rows[-2:][::-1]):
            result = preview(rows)
            self.assertEqual(len(result["review"]), 2)
            self.assertFalse(result["lead_upsert"]["data"])

    def test_incomplete_social_contact_goes_to_review(self):
        self.assertEqual(preview(self.rows[3:4])["review"][0]["reason"], "Confirm contact email")

    def test_changed_replay_is_flagged(self):
        original = self.rows[0]
        changed = dict(original, subject="Changed itinerary")
        result = preview([original, changed])
        self.assertEqual(len(result["enquiries"]), 1)
        self.assertIn("Event ID reused", result["review"][0]["reason"])
