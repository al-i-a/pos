"""
app/services/receipt_service.py

Builds a receipt (text for direct printing, PDF for saving) from a
completed sale, and sends a file to the default printer. Used by both
the post-checkout receipt dialog and Sales History reprints, so the
format is defined once.
"""

import os
import sys
import subprocess
from datetime import datetime
from typing import Optional

from fpdf import FPDF

from app.utilities.config import receipts_dir

SHOP_NAME = "MY SHOP"  # change to your business name


class ReceiptService:

    def build_lines(self, sale, payment, items) -> list:
        lines = [SHOP_NAME, "=" * 32, f"Sale #: {sale['id']}", f"Date:   {sale['date']}", "-" * 32]
        for it in items:
            lines.append(f'{it["product_name"][:22]:<22}')
            lines.append(f'  {it["qty"]} x {it["unit_price"]:.2f} = {it["subtotal"]:.2f}')
        lines.append("-" * 32)
        lines.append(f"{'Subtotal:':<20}{sale['subtotal']:>10.2f}")
        lines.append(f"{'Discount:':<20}{sale['discount']:>10.2f}")
        lines.append(f"{'Tax:':<20}{sale['tax']:>10.2f}")
        lines.append(f"{'TOTAL:':<20}{sale['total']:>10.2f}")
        if payment:
            lines.append(f"{'Payment (' + payment['method'] + '):':<20}{payment['amount_paid']:>10.2f}")
            lines.append(f"{'Change due:':<20}{payment['change_due']:>10.2f}")
        lines.append("=" * 32)
        lines.append("Thank you for your purchase!")
        return lines

    def save_text_receipt(self, sale, payment, items) -> str:
        lines = self.build_lines(sale, payment, items)
        filename = f"receipt_{sale['id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        path = os.path.join(str(receipts_dir()), filename)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return path

    def save_pdf_receipt(self, sale, payment, items) -> str:
        filename = f"receipt_{sale['id']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        path = os.path.join(str(receipts_dir()), filename)

        pdf = FPDF(format=(80, 200))
        pdf.set_auto_page_break(auto=True, margin=8)
        pdf.add_page()
        pdf.set_margins(4, 4, 4)

        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(0, 6, SHOP_NAME, align="C", new_x="LMARGIN", new_y="NEXT")
        pdf.set_font("Helvetica", "", 8)
        pdf.cell(0, 4, f"Sale #{sale['id']}", new_x="LMARGIN", new_y="NEXT")
        pdf.cell(0, 4, sale["date"], new_x="LMARGIN", new_y="NEXT")
        pdf.ln(1)
        pdf.cell(0, 0, "-" * 40, new_x="LMARGIN", new_y="NEXT")

        for it in items:
            pdf.cell(0, 4, it["product_name"][:30], new_x="LMARGIN", new_y="NEXT")
            pdf.cell(0, 4, f'  {it["qty"]} x {it["unit_price"]:.2f} = {it["subtotal"]:.2f}',
                     new_x="LMARGIN", new_y="NEXT")

        pdf.cell(0, 0, "-" * 40, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2)

        rows = [("Subtotal:", sale["subtotal"]), ("Discount:", -sale["discount"]), ("Tax:", sale["tax"])]
        for label, val in rows:
            pdf.cell(35, 4, label)
            pdf.cell(0, 4, f"{val:.2f}", align="R", new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(35, 6, "TOTAL:")
        pdf.cell(0, 6, f"{sale['total']:.2f}", align="R", new_x="LMARGIN", new_y="NEXT")

        if payment:
            pdf.set_font("Helvetica", "", 8)
            pdf.cell(35, 4, f"Paid ({payment['method']}):")
            pdf.cell(0, 4, f"{payment['amount_paid']:.2f}", align="R", new_x="LMARGIN", new_y="NEXT")
            pdf.cell(35, 4, "Change due:")
            pdf.cell(0, 4, f"{payment['change_due']:.2f}", align="R", new_x="LMARGIN", new_y="NEXT")

        pdf.ln(4)
        pdf.set_font("Helvetica", "I", 8)
        pdf.cell(0, 4, "Thank you for your purchase!", align="C", new_x="LMARGIN", new_y="NEXT")

        pdf.output(path)
        return path

    def print_file(self, path: str) -> tuple:
        """Sends a file straight to the default printer on Windows.
        Returns (success, message)."""
        if sys.platform.startswith("win"):
            try:
                os.startfile(path, "print")  # noqa - Windows only
                return True, "Sent to default printer."
            except Exception as e:
                return False, f"Could not print automatically: {e}"
        else:
            try:
                subprocess.run(["lp", path], check=False)
                return True, "Sent to default printer."
            except Exception as e:
                return False, f"Printing isn't available on this system: {e}"
