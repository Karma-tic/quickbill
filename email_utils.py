"""
Sends an invoice PDF to a customer by email.

Design choice: all outgoing mail goes through ONE central SMTP account
(configured in .env), not each shop owner's own inbox. This is simpler
to set up for non-technical shop owners -- they never touch SMTP
settings. Their business name appears in the email body and PDF, and
their business_email is set as Reply-To, so customer replies still land
with the shop owner, not with you.

For a real commercial launch at scale, replace this with a transactional
email service (e.g. Postmark, SendGrid, Amazon SES) instead of Gmail SMTP
-- Gmail enforces sending limits (roughly 500/day) that a multi-tenant
product will eventually hit.
"""

import os
import smtplib
import ssl
from email.message import EmailMessage

SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.environ.get("SMTP_PORT", 465))
SMTP_USER = os.environ.get("SMTP_USER", "")
SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
SMTP_FROM_NAME = os.environ.get("SMTP_FROM_NAME", "QuickBill Invoices")


def send_invoice_email(shop, customer, invoice, pdf_path):
    if not SMTP_USER or not SMTP_PASSWORD:
        raise RuntimeError(
            "Email is not configured yet. Set SMTP_USER and SMTP_PASSWORD in your .env file."
        )
    if not customer.email:
        raise ValueError("This customer has no email address on file.")

    msg = EmailMessage()
    msg["Subject"] = f"Invoice {invoice.invoice_number} from {shop.business_name}"
    msg["From"] = f"{SMTP_FROM_NAME} <{SMTP_USER}>"
    msg["To"] = customer.email
    if shop.business_email:
        msg["Reply-To"] = shop.business_email

    msg.set_content(
        f"Hi {customer.name},\n\n"
        f"Please find attached invoice {invoice.invoice_number} from {shop.business_name}, "
        f"for a total of {shop.currency_symbol} {invoice.total:,.2f}.\n\n"
        f"Due date: {invoice.due_date.strftime('%d %b %Y') if invoice.due_date else 'N/A'}\n\n"
        f"Thank you for your business.\n\n{shop.business_name}\n{shop.business_phone}"
    )

    with open(pdf_path, "rb") as f:
        msg.add_attachment(
            f.read(), maintype="application", subtype="pdf",
            filename=f"{invoice.invoice_number}.pdf",
        )

    context = ssl.create_default_context()
    with smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, context=context) as server:
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.send_message(msg)
