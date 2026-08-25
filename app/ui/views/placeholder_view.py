"""
app/ui/views/placeholder_view.py

Stand-in for screens not yet migrated from the Tkinter version. Keeps
the sidebar/navigation fully working while functionality is ported
page by page (migration spec Phase 4).
"""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel
from PySide6.QtCore import Qt


class PlaceholderView(QWidget):
    def __init__(self, title: str, note: str):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setAlignment(Qt.AlignTop)

        heading = QLabel(title)
        heading.setStyleSheet("font-size: 20px; font-weight: bold; color: #1F2A3C;")
        layout.addWidget(heading)

        body = QLabel(note)
        body.setStyleSheet("color: #6B7789; font-size: 13px; margin-top: 8px;")
        body.setWordWrap(True)
        layout.addWidget(body)
