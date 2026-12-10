"""Facebook Page Messenger webhook and a labelled Gmail inbox reader."""
import base64
from contextlib import closing
from email import policy
from email.parser import BytesParser
import hashlib
import hmac
import json
import os
from urllib.parse import parse_qs, quote, urlencode
from urllib.request import Request, urlopen
from wsgiref.simple_server import WSGIRequestHandler, make_server

from booking import collect, connect


def meta_messages(db, payload, page):
    count = 0
    if payload.get("object") != "page":
        return count
    for entry in payload.get("entry", []):
        if entry.get("id") != page:
            continue
        for event in entry.get("messaging", []):
            message = event.get("message", {})
            text = message.get("text")
            sender = event.get("sender", {}).get("id")
            if (sender and message.get("mid") and isinstance(text, str) and text.strip()
                    and not message.get("is_echo") and event.get("recipient", {}).get("id") == page):
                count += collect(db, "messenger", page, message["mid"], sender, sender, text)
    return count


def gmail_message(db, account, item):
    encoded = item["raw"]
    mail = BytesParser(policy=policy.default).parsebytes(base64.urlsafe_b64decode(encoded + "==="))
    body = mail.get_body(preferencelist=("plain",))
    text = body.get_content() if body else ""
    subject = str(mail.get("Subject", "")).strip()
    return collect(db, "gmail", account, item["id"], str(mail.get("From", "") or "(unknown)"),
                   item["threadId"], (subject + "\n" + text).strip() or "(message requires review)")


def gmail_sync(db, token, fetch=None):
    def api(path):
        req = Request("https://gmail.googleapis.com/gmail/v1/users/me/" + path,
                      headers={"Authorization": "Bearer " + token})
        with urlopen(req, timeout=20) as response:
            return json.load(response)

    fetch = fetch or api
    account = fetch("profile")["emailAddress"]
    params = {"q": "label:travel-enquiries -in:sent -in:drafts", "maxResults": 100}
    count = 0
    while True:
        page = fetch("messages?" + urlencode(params))
        for row in page.get("messages", []):
            if db.execute("SELECT 1 FROM enquiries WHERE channel='gmail' AND account=? AND event=?",
                          (account, row["id"])).fetchone():
                continue
            item = fetch("messages/" + quote(row["id"], safe="") + "?format=raw")
            count += gmail_message(db, account, item)
        if not page.get("nextPageToken"):
            return count
        params["pageToken"] = page["nextPageToken"]


def webhook(path, page, secret, token):
    def app(env, respond):
        def reply(status, body=b""):
            respond(status, [("Content-Type", "text/plain; charset=utf-8")])
            return [body]

        if env["PATH_INFO"] != "/meta":
            return reply("404 Not Found")
        if env["REQUEST_METHOD"] == "GET":
            q = parse_qs(env.get("QUERY_STRING", ""))
            supplied = q.get("hub.verify_token", [""])[0].encode()
            if q.get("hub.mode") == ["subscribe"] and hmac.compare_digest(supplied, token.encode()):
                return reply("200 OK", q.get("hub.challenge", [""])[0].encode())
            return reply("403 Forbidden")
        if env["REQUEST_METHOD"] != "POST":
            return reply("405 Method Not Allowed")
        try:
            size = int(env.get("CONTENT_LENGTH") or 0)
        except ValueError:
            return reply("400 Bad Request")
        if not 0 < size <= 2_000_000:
            return reply("413 Payload Too Large")
        raw = env["wsgi.input"].read(size)
        expected = "sha256=" + hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected.encode(), env.get("HTTP_X_HUB_SIGNATURE_256", "").encode()):
            return reply("403 Forbidden")
        try:
            with closing(connect(path)) as db:
                meta_messages(db, json.loads(raw), page)
        except (ValueError, AttributeError, TypeError):
            return reply("400 Bad Request")
        return reply("200 OK")
    return app


def serve(path):
    class QuietHandler(WSGIRequestHandler):
        def log_message(self, *args):
            pass  # Verification requests carry the token in the query string.

    settings = [os.environ[k] for k in ("META_PAGE_ID", "META_APP_SECRET", "META_VERIFY_TOKEN")]
    if not all(settings):
        raise ValueError("Empty Meta configuration")
    with make_server("127.0.0.1", 8080, webhook(path, *settings), handler_class=QuietHandler) as server:
        server.serve_forever()


def sample(db):
    event = {"sender": {"id": "demo-traveller"}, "recipient": {"id": "demo-page"},
             "message": {"mid": "demo-1", "text": "Two seats Dubai to Kochi in a month, please."}}
    meta_messages(db, {"object": "page", "entry": [{"id": "demo-page", "messaging": [event, event]}]},
                  "demo-page")
    raw = b"From: Mira <mira@example.test>\r\nSubject: Delhi fare request\r\n\r\nOne seat from Dubai. Dates flexible."
    gmail_message(db, "desk@example.test", {"id": "demo-mail", "threadId": "demo-thread",
                  "raw": base64.urlsafe_b64encode(raw).decode()})
