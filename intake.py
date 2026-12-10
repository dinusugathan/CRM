"""Preview Zoho Leads upserts and keep each enquiry's reply route locally."""
import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path


def preview(rows):
    leads = {}
    enquiries = []
    review = []
    seen = {}
    counts = Counter()
    identities = defaultdict(set)
    channel_names = {"email", "whatsapp", "instagram", "facebook"}
    cleaned = []
    for raw in rows:
        row = {key: (raw.get(key) or "").strip() for key in
               ("channel", "event_id", "email", "last_name", "company", "subject")}
        row["channel"] = row["channel"].lower()
        row["email"] = row["email"].lower()
        cleaned.append(row)
        if row["company"] and row["last_name"]:
            identities[row["email"]].add((row["company"].casefold(), row["last_name"].casefold()))

    for row in cleaned:
        channel, email = row["channel"], row["email"]
        key = (channel, row["event_id"])
        reason = None
        if channel not in channel_names or not row["event_id"] or not row["subject"]:
            reason = "Incomplete enquiry or unknown channel"
        elif key in seen:
            if seen[key] == row:
                counts["replays"] += 1
                continue
            reason = "Event ID reused with changed details"
        elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            reason = "Confirm contact email"
        elif not row["company"] or not row["last_name"]:
            reason = "Confirm agency and contact name"
        elif len(identities[email]) > 1:
            reason = "Shared email has conflicting contact or agency details"
        seen.setdefault(key, row)
        if reason:
            review.append({**row, "reason": reason})
            continue
        leads.setdefault(email, {"Email": email, "Last_Name": row["last_name"],
                                 "Company": row["company"]})
        enquiries.append({"email": email, "reply_channel": channel,
                          "source_event": row["event_id"], "subject": row["subject"]})

    return {"summary": {"lead_records": len(leads), "enquiries": len(enquiries),
                        "replays": counts["replays"], "review": len(review)},
            "lead_upsert": {"data": list(leads.values()), "duplicate_check_fields": ["Email"]},
            "enquiries": enquiries, "review": review}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    with args.csv.open(encoding="utf-8-sig", newline="") as source:
        print(json.dumps(preview(csv.DictReader(source)), indent=2, ensure_ascii=False))
