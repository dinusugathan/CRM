"""A local travel desk with fictional one-way fares in AED."""
import argparse
from contextlib import closing
from datetime import date, timedelta
import json
import os
import sqlite3
from uuid import uuid4

FARES = {("DXB", "COK"): 540, ("COK", "DXB"): 610, ("DXB", "DEL"): 680}


def connect(path):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS enquiries (
        id INTEGER PRIMARY KEY, channel TEXT, account TEXT, event TEXT, sender TEXT,
        conversation TEXT, message TEXT, state TEXT DEFAULT 'new', origin TEXT,
        destination TEXT, departure TEXT, seats INTEGER, total_aed INTEGER, reference TEXT UNIQUE,
        UNIQUE(channel, account, event))""")
    return db


def collect(db, channel, account, event, sender, conversation, message):
    if not all((account, event, sender, conversation, message.strip())):
        raise ValueError("Incomplete inbound message")
    with db:
        result = db.execute("""INSERT INTO enquiries(channel,account,event,sender,conversation,message)
            VALUES (?,?,?,?,?,?) ON CONFLICT(channel,account,event) DO NOTHING""",
                            (channel, account, event, sender, conversation, message.strip()))
    return result.rowcount


def quote(db, enquiry_id, origin, destination, departure, seats):
    fare = FARES.get((origin.upper(), destination.upper()))
    if not fare or not 1 <= seats <= 9 or date.fromisoformat(departure) < date.today():
        raise ValueError("Choose a demo route, a current or future date, and 1–9 travellers")
    with db:
        result = db.execute("""UPDATE enquiries SET state='quoted', origin=?, destination=?,
            departure=?, seats=?, total_aed=? WHERE id=? AND state IN ('new','quoted')""",
                            (origin.upper(), destination.upper(), departure, seats,
                             fare * seats, enquiry_id))
        if not result.rowcount:
            raise ValueError("Select an existing, unbooked enquiry")


def confirm(db, enquiry_id):
    with db:
        db.execute("""UPDATE enquiries SET state='booked', reference=?
            WHERE id=? AND state='quoted' AND departure>=?""",
                   ("DEMO-" + uuid4().hex[:12].upper(), enquiry_id, date.today().isoformat()))
        row = db.execute("SELECT reference FROM enquiries WHERE id=?", (enquiry_id,)).fetchone()
        if not row or not row["reference"]:
            raise ValueError("A current quote is required before booking")
        return row["reference"]


def queue(db):
    return [dict(row) for row in db.execute("SELECT * FROM enquiries ORDER BY id")]


def main():
    from channels import gmail_sync, serve, sample
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default="travel-desk.sqlite3")
    actions = parser.add_subparsers(dest="action", required=True)
    for name in ("demo", "seed", "queue", "gmail-sync", "meta-serve"):
        actions.add_parser(name)
    q = actions.add_parser("quote")
    q.add_argument("id", type=int)
    q.add_argument("origin")
    q.add_argument("destination")
    q.add_argument("departure")
    q.add_argument("seats", type=int)
    actions.add_parser("confirm").add_argument("id", type=int)
    args = parser.parse_args()
    if args.action == "meta-serve":
        return serve(args.db)
    with closing(connect(":memory:" if args.action == "demo" else args.db)) as db:
        if args.action == "demo":
            sample(db)
            quote(db, 1, "DXB", "COK", (date.today() + timedelta(days=30)).isoformat(), 2)
            confirm(db, 1)
        elif args.action == "seed":
            sample(db)
        elif args.action == "gmail-sync":
            print("New enquiries:", gmail_sync(db, os.environ["GMAIL_ACCESS_TOKEN"]))
            return
        elif args.action == "quote":
            quote(db, args.id, args.origin, args.destination, args.departure, args.seats)
        elif args.action == "confirm":
            print(confirm(db, args.id))
            return
        print(json.dumps(queue(db), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
