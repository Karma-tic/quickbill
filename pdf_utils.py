"""
Generates a branded PDF for a given Invoice, using the owning shop's
business profile. Returns the file path it was saved to.
"""

import os
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

INVOICE_DIR = os.path.join(os.path.dirname(__file__), "generated_invoices")
os.makedirs(INVOICE_DIR, exist_ok=True)


def generate_invoice_pdf(invoice):
    """invoice: an Invoice model instance (with .owner, .customer, .items loaded)."""
    shop = invoice.owner
    customer = invoice.customer
    symbol = shop.currency_symbol or "Rs."

    filename = f"{shop.id}_{invoice.invoice_number}.pdf"
    out_path = os.path.join(INVOICE_DIR, filename)

    doc = SimpleDocTemplate(out_path, pagesize=A4,
                             topMargin=24 * mm, bottomMargin=24 * mm,
                             leftMargin=20 * mm, rightMargin=20 * mm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("title", parent=styles["Heading1"], fontSize=22,
                                  textColor=colors.HexColor("#241512"))
    small = ParagraphStyle("small", parent=styles["Normal"], fontSize=9,
                            textColor=colors.HexColor("#555555"))
    normal = styles["Normal"]

    elements = []

    gstin_line = f"<br/>{shop.gstin}" if shop.gstin else ""
    header_data = [
        [Paragraph(f"<b>{shop.business_name}</b>", title_style), Paragraph("<b>INVOICE</b>", title_style)],
        [Paragraph(f"{shop.business_address}<br/>{shop.business_phone}<br/>{shop.business_email}{gstin_line}", small),
         Paragraph(f"Invoice #: {invoice.invoice_number}<br/>"
                   f"Date: {invoice.issue_date.strftime('%d %b %Y') if invoice.issue_date else '-'}<br/>"
                   f"Due: {invoice.due_date.strftime('%d %b %Y') if invoice.due_date else '-'}", small)],
    ]
    header_table = Table(header_data, colWidths=[95 * mm, 75 * mm])
    header_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 14 * mm))

    elements.append(Paragraph("<b>Bill To</b>", normal))
    elements.append(Paragraph(f"{customer.name}<br/>{customer.address or ''}", normal))
    elements.append(Spacer(1, 10 * mm))

    items_data = [["Description", "Qty", "Unit Price", "Amount"]]
    for item in invoice.items:
        items_data.append([
            item.description, f"{item.quantity:g}",
            f"{symbol} {item.unit_price:,.2f}", f"{symbol} {item.line_total:,.2f}",
        ])
    items_table = Table(items_data, colWidths=[80 * mm, 20 * mm, 35 * mm, 35 * mm])
    items_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#241512")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#dddddd")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#faf5ec")]),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ]))
    elements.append(items_table)
    elements.append(Spacer(1, 8 * mm))

    totals_data = [
        ["Subtotal", f"{symbol} {invoice.subtotal:,.2f}"],
        [f"Tax ({invoice.tax_percent:.0f}%)", f"{symbol} {invoice.tax_amount:,.2f}"],
        ["Total Due", f"{symbol} {invoice.total:,.2f}"],
    ]
    totals_table = Table(totals_data, colWidths=[135 * mm, 35 * mm])
    totals_table.setStyle(TableStyle([
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, -1), (-1, -1), 12),
        ("LINEABOVE", (0, -1), (-1, -1), 0.75, colors.HexColor("#241512")),
        ("TOPPADDING", (0, -1), (-1, -1), 8),
    ]))
    elements.append(totals_table)

    if invoice.notes:
        elements.append(Spacer(1, 10 * mm))
        elements.append(Paragraph(f"<b>Notes:</b> {invoice.notes}", small))

    elements.append(Spacer(1, 16 * mm))
    elements.append(Paragraph("Thank you for your business.", small))

    doc.build(elements)
    return out_path
