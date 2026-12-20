from pathlib import Path

import pypdfium2 as pdf
from PIL import ImageFilter
from reportlab.pdfgen.canvas import Canvas


def make(
    name,
    num="INV-0042",
    vendor="Alder & Co",
    total="1,248.00",
    due="30 Jun 2026",
    two=False,
):
    path = Path(f"samples/{name}.pdf")
    c = Canvas(str(path), pagesize=(600, 780), invariant=True)
    green = "#086454"

    def label(x, y, s, size=13, b=False, color="#182826", right=False):
        c.setFillColor(color)
        c.setFont("Helvetica-Bold" if b else "Helvetica", size)
        (c.drawRightString if right else c.drawString)(x, 780 - y, s)

    def line(y):
        c.setStrokeColor("#cdd8d6")
        c.line(42, 780 - y, 558, 780 - y)

    c.setFillColor(green)
    for x, y in [(43, 68), (56, 81), (69, 68)]:
        c.roundRect(x, 780 - y, 10, 29, 5, fill=1, stroke=0)
    label(91, 69, vendor, 23, True, green)
    label(558, 69, "INVOICE", 26, True, green, True)
    label(43, 107, "14 Cedar Street, Bristol BS1 4AA")
    label(
        43,
        127,
        "accounts@alder.example" if vendor == "Alder & Co" else "office@birch.example",
    )
    for i, (k, v) in enumerate(
        [("Invoice no.", num), ("Issue date", "31 May 2026"), ("Due date", due)]
    ):
        label(343, 107 + i * 22, k, 13, True)
        label(558, 107 + i * 22, v, 13, right=True)
    line(175)
    label(43, 207, "BILL TO", 11, True, green)
    label(43, 232, "Westbridge City Council", 16, True)
    label(43, 254, "Civic Hall, Market Square")
    label(43, 274, "Westbridge WB1 2AB")
    c.setFillColor(green)
    c.rect(42, 780 - 341, 516, 37, stroke=0, fill=1)
    for x, s in zip(
        [54, 337, 438, 546], ["Description", "Qty", "Unit price", "Amount"]
    ):
        label(x, 328, s, 13, True, "#ffffff", x != 54)
    for i, row in enumerate(
        [
            ("Grounds maintenance", "4", "£150.00", "£600.00"),
            ("Hedge trimming", "5", "£64.00", "£320.00"),
            ("Green waste collection", "2", "£60.00", "£120.00"),
        ]
    ):
        for x, s in zip([54, 337, 438, 546], row):
            label(x, 371 + i * 46, s, 14, right=x != 54)
        line(387 + i * 46)
    if two:
        label(42, 735, "Continued on page 2")
        c.showPage()
        label(42, 70, vendor + "   /   " + num + "   /   Page 2", 17, True)
    y = 130 if two else 515
    for i, (k, v) in enumerate(
        [("Subtotal", "1,040.00"), ("VAT (20%)", "208.00"), ("Total GBP", total)]
    ):
        label(321, y + i * 37, k, 16 if i == 2 else 14, i == 2, green)
        label(546, y + i * 37, "£" + v, 17 if i == 2 else 14, i == 2, green, True)
    line(y + 50)
    label(42, 704, "Payment terms", 13, True, green)
    label(42, 728, "Please quote your invoice number when making payment.")
    c.save()


make("01-Alder")
make("02-Resent", "inv 42")
make("03-Missing-number", "")
make("04-Wrong-total", "INV-0081", total="1,428.00")
make("05-Two-pages", "B-213", "Birch Services", two=True)
make("06-Skewed", "INV-0097", due="12 May 2026")
with pdf.PdfDocument("samples/06-Skewed.pdf") as doc:
    im = doc[0].render(scale=1.65).to_pil().convert("L")
    im.rotate(4, expand=True, fillcolor=236).filter(ImageFilter.GaussianBlur(1)).save(
        "samples/06-Skewed.jpg", quality=48
    )
Path("samples/06-Skewed.pdf").unlink()
