# Zoho CRM | Travel agency enquiry intake

An agency asks for a group fare by email. Later the same contact asks on WhatsApp whether the group can return a day later. The sales rep needs one lead, both enquiries and the right channel for each reply. If WhatsApp delivers its event twice, the rep still needs just one follow-up for that message.

My work at Benzy Infotech for Akbar Travels India included Zoho CRM and customer communication workflows. I put together this independent Python example to show how I would handle that handoff for a B2B travel desk. All names, messages and agency records in the example are fictional.

## Try the case

With Python 3.9 or later, run these commands from the repository root. The preview runs locally without a Zoho account or third-party packages.

```sh
python intake.py enquiries.csv
python -m unittest -v
```

The seven input rows produce **two lead records, three enquiries, one duplicate delivery and three items for review**. Find Mira in the JSON output. Her email and WhatsApp enquiries point to the same normalized email, and each retains its original reply channel. The Instagram enquiry needs a confirmed email. Two other enquiries share a desk mailbox but name different agencies, so both go to review.

## Zoho field mapping

| Source | Destination | Decision |
| --- | --- | --- |
| Confirmed contact email | Leads.Email | Normalize spaces and case and use Email as the duplicate-check field. The fixture assumes supplied emails have already been confirmed. |
| Contact surname and agency | Leads.Last_Name and Leads.Company | Hold incomplete identities and conflicting agency or contact names for review. |
| Channel and provider event ID | Local enquiry record | Recognize an exact replay within the batch. A new message from the same lead remains a separate enquiry. |
| Enquiry subject | Local enquiry record | Preserve each request without overwriting the lead with the latest message. |

The `lead_upsert` section previews a request body for `POST /crm/v8/Leads/upsert`. Zoho can also check custom unique fields configured in an organization. The other output sections belong to the local routing example. [Zoho CRM v8 upsert reference](https://www.zoho.com/crm/developer/docs/api/v8/upsert-records.html)

## Scope

The example makes no network calls. Replay detection lasts for one CSV run. A live integration would need persistent delivery IDs, provider conversation IDs for replies, organization-specific field mapping, OAuth and handling for each Zoho response. A sales enquiry alone supplies no marketing consent.

[Sample enquiries](enquiries.csv) · [Mapping and routing code](intake.py) · [Behaviour tests](test_intake.py)
