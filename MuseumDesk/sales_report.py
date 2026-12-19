"""The same filtered result drives the on-screen summary and printable PDF."""
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
import os
from pathlib import Path
from textwrap import wrap

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor

GREEN, INK, GOLD = "#12584D", "#163736", "#A46522"
MUTED, MINT, PAPER = "#4C6563", "#E6F0EA", "#F6F7F4"


def period_name(period):
    if period == "All dates":
        return period
    return datetime.strptime(period, "%Y-%m").strftime("%B %Y")


def totals(rows):
    count = sum(r[1] for r in rows)
    amount = sum((r[2] for r in rows), Decimal(0))
    mean = (amount / count).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if count else None
    return count, amount, mean


def write_sales_pdf(path, period, rows):
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    regular, bold = "Helvetica", "Helvetica-Bold"
    if (fonts / "segoeui.ttf").exists() and (fonts / "segoeuib.ttf").exists():
        for key, name in [("UI", "segoeui.ttf"), ("UIB", "segoeuib.ttf")]:
            pdfmetrics.registerFont(TTFont(key, str(fonts / name)))
        regular, bold = "UI", "UIB"
    c = canvas.Canvas(str(path), pagesize=A4)
    c.setTitle("Ticket sales by visitor category | " + period_name(period))
    c.setAuthor("Giza Plateau National Museum | Team 23")
    w, h = A4
    count, amount, mean = totals(rows)

    def label(x, y, text, size=10, color=INK, strong=False, right=False):
        c.setFillColor(HexColor(color))
        c.setFont(bold if strong else regular, size)
        (c.drawRightString if right else c.drawString)(x, h-y, text)

    def block(x, y, width, height, color):
        c.setFillColor(HexColor(color))
        c.rect(x, h-y-height, width, height, fill=1, stroke=0)

    def header(page):
        block(0, 0, w, 6, GREEN)
        label(42, 44, "GIZA PLATEAU NATIONAL MUSEUM", 10, GREEN, True)
        label(w-42, 44, "VISITOR SERVICES    /    TEAM 23", 9, MUTED, True, True)
        label(42, 91, "Ticket sales by visitor category", 26, INK, True)
        label(42, 118, period_name(period) + "    /    Purchase date in Cairo local time", 11, MUTED)
        block(42, 145, w-84, 84, MINT)
        for x, title, metric in [(58, "SALES  (EGP)", f"{amount:,.2f}"),
                                 (240, "TICKETS SOLD", f"{count:,}"),
                                 (380, "AVERAGE  (EGP)", f"{mean:,.2f}" if mean is not None else "N/A")]:
            label(x, 172, title, 9, GREEN, True)
            label(x, 206, metric, 19, INK, True)
        label(42, 270, "Sales breakdown", 15, INK, True)
        block(42, 286, w-84, 30, GREEN)
        for x, title in [(54, "Category"), (287, "Tickets"), (385, "Sales (EGP)"), (540, "Share of sales")]:
            label(x, 306, title, 10, "#FFFFFF", True, x != 54)
        block(42, 778, w-84, 1, MINT)
        label(42, 799, "MuseumDB    /    Ticket and TicketType    /    " + datetime.now().strftime("%d %b %Y"), 9, MUTED)
        label(w-42, 799, "Page " + str(page), 9, MUTED, False, True)

    page, y = 1, 316
    header(page)
    for i, (name, sold, value) in enumerate(rows):
        lines = wrap(name, width=27) or [" "]
        height = 39 + (len(lines) - 1) * 14
        if y + height > 704:
            c.showPage()
            page, y = page+1, 316
            header(page)
        if i % 2 == 0:
            block(42, y, w-84, height, PAPER)
        ratio = value/amount if amount else Decimal(0)
        for k, line in enumerate(lines):
            label(54, y+24+14*k, line, 10.5)
        label(287, y+24, f"{sold:,}", 10.5, INK, False, True)
        label(385, y+24, f"{value:,.2f}", 10.5, INK, True, True)
        block(408, y+16, 78, 8, "#DEE8E3")
        if ratio:
            block(408, y+16, 78*float(ratio), 8, GREEN)
        label(540, y+24, f"{ratio:.1%}" if amount else "N/A", 10, INK, False, True)
        y += height
    if y > 568:
        c.showPage()
        page, y = page+1, 316
        header(page)
    block(42, y, w-84, 36, MINT)
    for x, text in [(54, "Total"), (287, f"{count:,}"), (385, f"{amount:,.2f}"), (540, "100%" if amount else "N/A")]:
        label(x, y+23, text, 11, GREEN, True, x != 54)
    y += 71
    label(42, y, "Largest contribution", 13, GOLD, True)
    finding = "No positive sales met the criteria for this period."
    if amount:
        name, n, value = rows[0]
        finding = (f"{name} accounted for {value/amount:.1%} of sales "
                   f"(EGP {value:,.2f}) and {n/count:.1%} of tickets sold.")
    for line in wrap(finding, 85):
        y += 18
        label(42, y, line, 10.5)
    y += 32
    label(42, y, "How to read this report", 12, INK, True)
    for line in ["Each paid or used ticket with a positive sale price counts once. Free and refunded",
                 "tickets are excluded. Sales use the price recorded at purchase. The average divides",
                 "total sales by tickets sold. Payment timing does not affect these totals."]:
        y += 16
        label(42, y, line, 10, MUTED)
    c.save()
