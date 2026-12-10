import base64
import hashlib
import hmac
from io import BytesIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from booking import connect, confirm, queue, quote
from channels import gmail_sync, sample, webhook


class BookingTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "demo.db"
        self.db = connect(self.path)
        self.addCleanup(self.db.close)

    def test_booking_and_repeat_delivery(self):
        sample(self.db)
        sample(self.db)
        self.assertEqual(len(queue(self.db)), 2)
        with self.assertRaises(ValueError):
            confirm(self.db, 1)
        quote(self.db, 1, "DXB", "COK", "2099-01-01", 2)
        self.assertEqual(queue(self.db)[0]["total_aed"], 1080)
        self.assertEqual(confirm(self.db, 1), confirm(self.db, 1))
        with self.assertRaises(ValueError):
            quote(self.db, 1, "DXB", "DEL", "2099-01-01", 1)

    def test_invalid_quotes(self):
        sample(self.db)
        for destination, seats, day in [("JFK", 1, "2099-01-01"), ("COK", 0, "2099-01-01"),
                                        ("COK", 1, "2000-01-01")]:
            with self.assertRaises(ValueError):
                quote(self.db, 1, "DXB", destination, day, seats)
        self.assertEqual(queue(self.db)[0]["state"], "new")

    def test_gmail_pages_and_retries(self):
        raw = base64.urlsafe_b64encode(b"From: demo@example.test\nSubject: Fare\n\nTo Kochi").decode()
        def fetch(path):
            if path == "profile":
                return {"emailAddress": "desk@example.test"}
            if path.startswith("messages/"):
                return {"id": path.split("/")[1].split("?")[0], "threadId": "t", "raw": raw}
            self.assertIn("travel-enquiries", path)
            if "pageToken=" in path:
                return {"messages": [{"id": "b"}]}
            return {"messages": [{"id": "a"}], "nextPageToken": "next"}
        self.assertEqual(gmail_sync(self.db, "unused", fetch), 2)
        self.assertEqual(gmail_sync(self.db, "unused", fetch), 0)
        self.assertIn("To Kochi", queue(self.db)[0]["message"])

    def test_meta_verification_signature_and_replay(self):
        app = webhook(self.path, "page", "secret", "verify")
        statuses = []
        def respond(status, headers):
            statuses.append(status)
        env = {"PATH_INFO": "/meta", "REQUEST_METHOD": "GET",
               "QUERY_STRING": "hub.mode=subscribe&hub.verify_token=verify&hub.challenge=123"}
        self.assertEqual(app(env, respond), [b"123"])
        event = {"sender": {"id": "customer"}, "recipient": {"id": "page"},
                 "message": {"mid": "42", "text": "Quote please"}}
        raw = json.dumps({"object": "page", "entry": [{"id": "page", "messaging": [event]}]}).encode()
        env.update(REQUEST_METHOD="POST", CONTENT_LENGTH=str(len(raw)))
        for signature in ("invalid", "sha256=" + hmac.new(b"secret", raw, hashlib.sha256).hexdigest()):
            env["wsgi.input"] = BytesIO(raw)
            env["HTTP_X_HUB_SIGNATURE_256"] = signature
            app(env, respond)
        self.assertEqual(statuses, ["200 OK", "403 Forbidden", "200 OK"])
        self.assertEqual(len(queue(self.db)), 1)
