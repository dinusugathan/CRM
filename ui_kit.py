"""Small presentation helpers shared by the local portfolio demos."""
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (QApplication, QComboBox, QFrame, QGridLayout, QHBoxLayout,
                             QLabel, QLineEdit, QPushButton, QSizePolicy, QVBoxLayout, QWidget)


def text(value, role="body"):
    label = QLabel(str(value))
    label.setTextFormat(Qt.PlainText)
    label.setWordWrap(True)
    label.setObjectName(role)
    return label


def panel(parent, title=None, dark=False):
    box = QFrame()
    box.setObjectName("dark" if dark else "panel")
    parent.addWidget(box)
    layout = QVBoxLayout(box)
    layout.setContentsMargins(24, 21, 24, 21)
    layout.setSpacing(12)
    if title:
        layout.addWidget(text(title, "section"))
    return layout


def field(layout, title, initial):
    layout.addWidget(text(title, "label"))
    if isinstance(initial, list):
        widget = QComboBox()
        widget.addItems(initial)
    else:
        widget = QLineEdit(str(initial))
    layout.addWidget(widget)
    return widget


def action(layout, title, callback):
    button = QPushButton(title)
    button.setCursor(Qt.PointingHandCursor)
    button.clicked.connect(callback)
    layout.addWidget(button)
    return button


class Window(QWidget):
    def __init__(self, brand, title, subtitle, accent, background, ink, font="DejaVu Sans"):
        super().__init__()
        self.setWindowTitle(brand + " • Portfolio demo")
        self.resize(1000, 660)
        self.setStyleSheet(f"""
            QWidget {{ background:{background}; color:{ink}; font:14px 'DejaVu Sans'; }}
            QLabel {{ background:transparent; }}
            QLabel#brand {{ color:{accent}; font:bold 17px 'DejaVu Sans'; }}
            QLabel#title {{ font:bold 40px '{font}'; }}
            QLabel#section {{ font:bold 21px '{font}'; }}
            QLabel#metric {{ font:bold 34px '{font}'; }}
            QLabel#label {{ font:bold 12px 'DejaVu Sans'; }}
            QLabel#note {{ font:12px 'DejaVu Sans'; }}
            QFrame#panel {{ background:white; border:1px solid #d4d8df; border-radius:10px; }}
            QFrame#dark {{ background:{ink}; border-radius:10px; }}
            QFrame#dark QLabel {{ color:white; }}
            QLineEdit,QComboBox {{ background:white; color:#202733; border:1px solid #a7adb5;
                border-radius:5px; padding:7px; min-height:17px; }}
            QPushButton {{ background:{accent}; color:white; font-weight:bold; padding:10px;
                border-radius:5px; }} QPushButton:disabled {{ background:#657080; }}
            QPushButton:focus {{ border:2px solid #efba58; }}
        """)
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(34, 24, 34, 22)
        self.root.setSpacing(10)
        top = QHBoxLayout()
        top.addWidget(text(brand, "brand"))
        top.addStretch()
        top.addWidget(text("Local demo  /  Fictional data", "note"))
        self.root.addLayout(top)
        self.root.addSpacing(8)
        self.root.addWidget(text(title, "title"))
        self.root.addWidget(text(subtitle))
        self.root.addSpacing(6)
        self.body = QHBoxLayout()
        self.body.setSpacing(16)
        self.root.addLayout(self.body, 1)
        self.feedback = text("", "note")
        self.root.addWidget(self.feedback)

    def attempt(self, fn):
        try:
            fn()
        except (ValueError, KeyError) as exc:
            self.feedback.setText(str(exc))


def launch(factory):
    app = QApplication.instance() or QApplication([])
    window = factory()
    window.show()
    app.exec_()
