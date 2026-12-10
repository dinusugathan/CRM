"""Seed a temporary booking desk and work the sample Messenger enquiry."""
from datetime import date, timedelta
from booking import connect, confirm, queue, quote
from channels import sample
from ui_kit import Window, action, field, launch, panel, text


def create():
    win = Window("DEPARTURES   /   AGENCY DESK", "Ticket counter", "Messenger and Gmail   /   Simulated one-way bookings", "#1454ba", "#eaf1fd", "#122d53")
    db = connect(":memory:")
    sample(db)
    messages = queue(db)
    ticket = panel(win.body, "Incoming enquiries", True)
    selected = field(ticket, "Source", ["Messenger • Kochi", "Gmail • Delhi"])
    route = text("", "metric")
    original = text("")
    ticket.addWidget(route)
    ticket.addWidget(original)
    ticket.addStretch()
    form = panel(win.body, "Booking details")
    depart = field(form, "Departure · YYYY-MM-DD", (date.today() + timedelta(days=30)).isoformat())
    seats = field(form, "Travellers", "2")
    amount = text("", "section")
    form.addWidget(amount)

    def refresh():
        idx = selected.currentIndex()
        row = queue(db)[idx]
        route.setText("DXB   →   " + ["COK", "DEL"][idx])
        original.setText(messages[idx]["message"])
        amount.setText(f'AED {row["total_aed"]:,}   /   {row["state"]}' if row["total_aed"] else "Awaiting quote")
        quote_btn.setEnabled(row["state"] != "booked")
        confirm_btn.setEnabled(row["state"] == "quoted")
        win.feedback.setText(row["reference"] or "Source event: " + row["event"])

    def price():
        idx = selected.currentIndex()
        quote(db, messages[idx]["id"], "DXB", ["COK", "DEL"][idx], depart.text(), int(seats.text()))
        refresh()

    def book():
        confirm(db, messages[selected.currentIndex()]["id"])
        refresh()

    quote_btn = action(form, "Quote itinerary", lambda: win.attempt(price))
    confirm_btn = action(form, "Confirm demo booking", lambda: win.attempt(book))
    selected.currentIndexChanged.connect(refresh)
    refresh()
    return win


if __name__ == "__main__":
    launch(create)
