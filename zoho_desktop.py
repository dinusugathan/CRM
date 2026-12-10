"""Inspect the actual Zoho upsert preview and review queue for the sample CSV."""
import csv
from pathlib import Path
from PyQt5.QtWidgets import QHBoxLayout, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView
from intake import preview
from ui_kit import Window, action, launch, panel, text


def create():
    win = Window("AGENCY CRM   /   LEADS", "Intake review", "Zoho Leads payload preview   /   Multi-channel agency enquiries", "#6a479c", "#f4f1fa", "#302842")
    with Path(__file__).with_name("enquiries.csv").open() as source:
        result = preview(csv.DictReader(source))
    area = panel(win.body)
    summary = result["summary"]
    area.addWidget(text(f'{summary["lead_records"]} leads     /     {summary["enquiries"]} enquiries     /     {summary["replays"]} replay skipped', "section"))
    tabs = QHBoxLayout()
    area.addLayout(tabs)
    table = QTableWidget()
    table.setEditTriggers(QAbstractItemView.NoEditTriggers)
    table.verticalHeader().hide()
    table.setStyleSheet("QTableWidget{background:white;gridline-color:#e2dbea} QHeaderView::section{padding:8px;background:#eae3f3;border:0}")
    area.addWidget(table, 1)

    def show_queue(review):
        rows = result["review"] if review else result["lead_upsert"]["data"]
        keys = ["channel", "company", "reason"] if review else ["Last_Name", "Company", "Email"]
        table.setColumnCount(len(keys))
        table.setHorizontalHeaderLabels(["Channel", "Agency", "Reason for review"] if review else keys)
        table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, key in enumerate(keys):
                table.setItem(i, j, QTableWidgetItem(row[key]))
            table.setRowHeight(i, 56)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        win.feedback.setText("Review queue • Resolve identity before upsert." if review else "Lead preview • Duplicate check field: Email.")

    action(tabs, "Matched leads", lambda: show_queue(False))
    action(tabs, "Review queue", lambda: show_queue(True))
    tabs.addStretch()
    show_queue(False)
    return win


if __name__ == "__main__":
    launch(create)
