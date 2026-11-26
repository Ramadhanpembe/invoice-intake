from pathlib import Path
from datetime import date

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4


def draw_invoice_pdf(data: dict, path: Path) -> None:
    c = canvas.Canvas(str(path), pagesize=A4)
    width, height = A4
    x = 50  # 50 horizontal margin
    y = height - 60 # 60 vertical margin

    display_date = date.fromisoformat(data["invoice_date"]).strftime(data["_meta"]["date_format"])
    currency = data["currency"]

    # Header
    c.setFont("Helvetica-Bold", 18)
    c.drawString(x, y, data["supplier_name"])
    c.setFont("Helvetica", 10)
    c.drawRightString(width - x, y, data["document_type"].upper())

    y -= 30
    c.drawString(x, y, f"Invoice no. {data['invoice_number']}")
    y -= 15
    c.drawString(x, y, f"Date: {display_date}")
    y -= 15
    c.drawString(x, y, f"Bill to: {data['customer_name']}")
    y -= 35

    # Table Header
    cols = [x, x + 260, x + 320, x + 410]
    c.setFont("Helvetica-Bold", 10)
    for col, title in zip(cols, ["Description", "Qty", "Unit price", "Amount"]):
        c.drawString(col, y, title)
    y -= 8
    c.line(x, y, width - x, y)
    y -= 15

    # Table rows
    c.setFont("Helvetica", 10)
    for row in data["rows"]:
        c.drawString(cols[0], y, row["description"])
        c.drawString(cols[1], y, str(row["quantity"]))
        c.drawString(cols[2], y, f"{row['unit_price']:,.2f}")
        c.drawString(cols[3], y, f"{row['amount']:,.2f}")
        y -= 18


    # Totals
    y -= 10
    c.line(cols[2], y, width - x, y)
    y -= 18

    tax_label = f"Tax ({data['_meta']['tax_rate']:.0%})"
    for label, value in [
        ("Subtotal", data["subtotal"]), 
        (tax_label, data["tax"]),
        (f"Total {currency}", data["total"])
    ]:
        c.drawString(cols[2], y, label)
        c.drawString(cols[3], y, f"{value:,.2f}")
        y -= 18

    c.showPage()
    c.save()
