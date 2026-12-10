# Travel booking desk | Facebook Messenger, Gmail and Zoho CRM

A customer messages a travel agency on Facebook to ask for two seats from Dubai to Kochi. Another emails about Delhi with flexible dates. This Python demo collects both enquiries into a SQLite queue. A desk agent reviews the original message, enters the agreed itinerary, quotes a fictional fare in AED and confirms a simulated booking.

I built this portfolio example around the travel and customer communication workflows I worked on at Benzy Infotech for Akbar Travels India. It uses invented fares and customers. A booking reference beginning with `DEMO-` is a local simulation. Airline inventory, payment, ticket issuance and outbound replies are outside the demo.

## Desktop walkthroughs

These recordings show the local applications running with fictional data. Each screenshot pair shows the workspace before and after an action.

### Ticket booking desk

[![Screenshot of Ticket booking desk](media/booking-result.png)](media/booking-result.png)

[Watch the narrated MP4](https://raw.githubusercontent.com/dinusugathan/CRM/main/media/booking.mp4) · [Starting screen](media/booking-start.png) · [Result screen](media/booking-result.png)

### Zoho intake review

[![Screenshot of Zoho intake review](media/zoho-result.png)](media/zoho-result.png)

[Watch the narrated MP4](https://raw.githubusercontent.com/dinusugathan/CRM/main/media/zoho.mp4) · [Starting screen](media/zoho-start.png) · [Result screen](media/zoho-result.png)

To run the desktop interface, install PyQt5 in your Python environment and launch it from this directory. Each window starts with a fresh sample session.

```sh
python -m pip install PyQt5
python booking_desktop.py
python zoho_desktop.py
```

## Try it in one minute

Python 3.9+ with SQLite. From the repository root:

```sh
python booking.py demo
python -m unittest -v
```

The demo feeds provider-shaped sample messages through both adapters. A repeated Messenger delivery produces one enquiry. The demo agent quotes two DXB–COK seats at AED 540 each and confirms one AED 1,080 booking. The Gmail enquiry stays open for clarification. Each demo run uses a fresh in-memory database.

To work the queue yourself, run the following in a new demo database. Substitute the enquiry ID printed by `seed` and your preferred future departure date.

```sh
python booking.py seed
python booking.py queue
python booking.py quote 1 DXB COK 2099-06-20 2
python booking.py confirm 1
```

Fictional one-way fares per seat are DXB–COK 540 AED, COK–DXB 610 AED and DXB–DEL 680 AED. The desk supports one to nine travellers. An agent can revise a quote until confirmation. Repeating confirmation returns the same booking reference.

## Collect enquiries through the APIs

| Source | Setup | What gets collected |
| --- | --- | --- |
| Facebook Page Messenger | Configure the Messenger webhook below | Incoming text, Page ID, Page-scoped sender ID and provider message ID |
| Gmail | Enable the Gmail API and label selected incoming messages | From, subject, plain-text body, mailbox, Gmail message ID and thread ID |

**Messenger.** Configure a Meta app for your Facebook Page, subscribe the Page to the app's `messages` webhook field, and complete any access requirements for your intended users. Set `META_PAGE_ID`, `META_APP_SECRET` and a private `META_VERIFY_TOKEN` in your environment. Run `python booking.py meta-serve`. For developer testing, forward a public HTTPS callback ending in `/meta` to the local listener at `127.0.0.1:8080/meta`. Use the same verify token in Meta's callback setup. The receiver handles the verification challenge and checks POST signatures before storing incoming text. Echoes and attachments are skipped. [Meta Page webhook setup](https://developers.facebook.com/docs/graph-api/webhooks/getting-started/webhooks-for-pages) · [Signature verification](https://developers.facebook.com/docs/graph-api/webhooks/getting-started)

**Gmail.** Use a test mailbox, enable the Gmail API in a Google Cloud project, and obtain a user OAuth access token with the `https://www.googleapis.com/auth/gmail.readonly` scope. Set `GMAIL_ACCESS_TOKEN` in the environment. Create the Gmail label `travel-enquiries` and apply it to incoming test messages. Run `python booking.py gmail-sync`, then `python booking.py queue`. Each sync pages through the labelled messages and fetches new ones. Run it again to collect later arrivals. Supply a fresh token after expiry. HTML-only messages retain the subject for manual review. [Gmail message listing](https://developers.google.com/workspace/gmail/api/guides/list-messages) · [Message retrieval](https://developers.google.com/workspace/gmail/api/reference/rest/v1/users.messages/get)

Run all commands from the same directory or pass the same `--db PATH` before the subcommand. The local database contains message text and sender identifiers. Use fictional messages for public walkthroughs. The queue keeps one enquiry per provider message, retains its conversation ID and leaves cross-channel identity matching to the operator.

## Zoho CRM example

The original [Zoho Leads intake walkthrough](zoho-intake.md) remains available with its own fictional CSV. It shows email-based lead matching, conflicting agency identities and an upsert payload preview. Booking records stay in the local desk database.

[Booking logic](booking.py) · [Channel adapters](channels.py) · [Booking and adapter tests](test_booking.py)
