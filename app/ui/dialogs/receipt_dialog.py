"""
app/ui/dialogs/receipt_dialog.py

Fixes feature-spec section 17 (receipt popup bug) by construction:
this dialog is always shown with exec() (modal), so it is physically
impossible for a second receipt dialog to open while one is already
up - the shopkeeper must close/print-and-close this one first. Pressing
"Print & Close" prints then calls accept(), closing it immediately
rather than leaving it open.
"""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit, QPushButton, QMessageBox,
)
from PySide6.QtCore import Qt

from app.services.receipt_service import ReceiptService


class ReceiptDialog(QDialog):
    def __init__(self, sale, payment, items, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"Sale #{sale['id']}")
        self.setModal(True)  # <- the actual fix: OS/Qt won't let a 2nd one open on top
        self.resize(360, 480)

        self.receipt_service = ReceiptService()
        self.sale = sale
        self.payment = payment
        self.items = items

        layout = QVBoxLayout(self)

        heading = QLabel(f"Sale #{sale['id']} complete")
        heading.setStyleSheet("font-size: 15px; font-weight: bold; color: #2E9E5B;")
        layout.addWidget(heading)

        totals = QLabel(f"Total: {sale['total']:.2f}" +
                         (f"   Change due: {payment['change_due']:.2f}" if payment else ""))
        layout.addWidget(totals)

        preview = QTextEdit()
        preview.setReadOnly(True)
        preview.setStyleSheet("font-family: Consolas, monospace; font-size: 11px;")
        preview.setPlainText("\n".join(self.receipt_service.build_lines(sale, payment, items)))
        layout.addWidget(preview, stretch=1)

        btn_row = QHBoxLayout()
        print_btn = QPushButton("🖨 Print && Close")
        print_btn.clicked.connect(self._print_and_close)
        pdf_btn = QPushButton("⬇ Save as PDF")
        pdf_btn.clicked.connect(self._save_pdf)
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)

        btn_row.addWidget(print_btn)
        btn_row.addWidget(pdf_btn)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

    def _print_and_close(self):
        path = self.receipt_service.save_text_receipt(self.sale, self.payment, self.items)
        ok, msg = self.receipt_service.print_file(path)
        if not ok:
            QMessageBox.warning(self, "Print", msg)
            return  # let them try Save as PDF instead rather than closing on failure
        # Required behavior per spec section 17: print, then close - don't
        # leave the popup open, don't let a second one accumulate.
        self.accept()

    def _save_pdf(self):
        path = self.receipt_service.save_pdf_receipt(self.sale, self.payment, self.items)
        QMessageBox.information(self, "Saved", f"PDF receipt saved to:\n{path}")
