from pathlib import Path
from datetime import date

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4


def fmt(value: float, eu: bool) -> str:
    s = f"{value:,.2f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".") if eu else s


def draw_table_header(c, cols, x, y, width):
    c.setFont("Helvetica-Bold", 10)

    for col, title in zip(cols, ["Description", "Qty", "Unit price", "Amount"]):
        c.drawString(col, y, title)
    y -= 8
    c.line(x, y, width - x, y)
    c.setFont("Helvetica", 10)
    return y - 15


def draw_invoice_pdf(data: dict, path: Path) -> None:
    c = canvas.Canvas(str(path), pagesize=A4)
    width, height = A4
    x = 50  # 50 horizontal margin
    top = height - 60 # 60 vertical margin
    bottom = 100
    y = top

    display_date = date.fromisoformat(data["invoice_date"]).strftime(data["_meta"]["date_format"])
    currency = data["currency"]
    eu = data["_meta"].get("variant") == "eu_format"

    # Header
    c.setFont("Helvetica-Bold", 18)
    c.drawString(x, y, data["supplier_name"])
    c.setFont("Helvetica", 10)
    c.drawRightString(width - x, y, data["document_type"].upper())

    y -= 30
    if data["invoice_number"] is not None:
        c.drawString(x, y, f"Invoice no. {data['invoice_number']}")
        y -= 15
    c.drawString(x, y, f"Date: {display_date}")
    y -= 15
    if data["customer_name"] is not None:
        c.drawString(x, y, f"Bill to: {data['customer_name']}")
        y -= 15
    y -= 20

    # Table Header
    cols = [x, x + 260, x + 320, x + 410]
    y = draw_table_header(c, cols, x, y, width)

    # Table rows
    for row in data["rows"]:
        if y < bottom:
            c.showPage()
            y = draw_table_header(c, cols, x, top, width)

        c.drawString(cols[0], y, row["description"])
        c.drawString(cols[1], y, str(row["quantity"]))
        c.drawString(cols[2], y, fmt(row['unit_price'], eu))
        c.drawString(cols[3], y, fmt(row['amount'], eu))
        y -= 18

    if y < bottom + 20:
        c.showPage()
        c.setFont("Helvetica", 10)
        y = top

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
        c.drawString(cols[3], y, fmt(value, eu))
        y -= 18

    c.showPage()
    c.save()
