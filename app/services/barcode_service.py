"""
app/services/barcode_service.py

Feature spec sections 9-10: generate printable barcode labels for a
product. The barcode identifies the PRODUCT, not an individual physical
unit - so N copies of the same barcode is exactly right (spec section
10's own example: "20 Pencil labels can contain the same product
barcode").
"""

import io
import os
from datetime import datetime

import barcode
from barcode.writer import ImageWriter
from fpdf import FPDF

from app.utilities.config import receipts_dir

LABEL_W_MM = 50
LABEL_H_MM = 25


class BarcodeValidationError(Exception):
    pass


class BarcodeService:

    def generate_barcode_image(self, code_value: str) -> io.BytesIO:
        """Renders a Code128 barcode (widely supported by retail scanners
        and doesn't restrict the character set the way EAN/UPC do, which
        matters since product barcodes here are shopkeeper-assigned, not
        necessarily manufacturer GTINs)."""
        code128 = barcode.get("code128", code_value, writer=ImageWriter())
        buf = io.BytesIO()
        code128.write(buf, options={"write_text": True, "module_height": 10.0, "font_size": 8})
        buf.seek(0)
        return buf

    def generate_label_sheet_pdf(self, product_name: str, barcode_value: str, copies: int) -> str:
        """Builds a printable PDF sheet with `copies` labels for one
        product, arranged in a grid so a standard printer (or label
        printer treating this as one page) can print a batch at once."""
        if not barcode_value or not barcode_value.strip():
            raise BarcodeValidationError("Product has no barcode set - add one before generating labels.")
        if copies <= 0:
            raise BarcodeValidationError("Number of labels must be positive.")

        img_buf = self.generate_barcode_image(barcode_value)
        tmp_img_path = os.path.join(str(receipts_dir()), f"_tmp_barcode_{barcode_value}.png")
        with open(tmp_img_path, "wb") as f:
            f.write(img_buf.getvalue())

        pdf = FPDF(unit="mm", format="A4")
        pdf.set_auto_page_break(auto=False)
        pdf.add_page()

        margin = 10
        x, y = margin, margin

        for i in range(copies):
            if x + LABEL_W_MM > 210 - margin:
                x = margin
                y += LABEL_H_MM + 4
            if y + LABEL_H_MM > 297 - margin:
                pdf.add_page()
                x, y = margin, margin

            pdf.set_xy(x, y)
            pdf.set_font("Helvetica", "", 7)
            pdf.cell(LABEL_W_MM, 4, product_name[:24], align="C")
            pdf.image(tmp_img_path, x=x + 2, y=y + 4, w=LABEL_W_MM - 4)

            x += LABEL_W_MM + 4

        os.remove(tmp_img_path)

        filename = f"barcodes_{barcode_value}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        path = os.path.join(str(receipts_dir()), filename)
        pdf.output(path)
        return path
