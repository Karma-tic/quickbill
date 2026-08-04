# QuickBill

A multi-tenant invoicing web app built with Flask. Users can create an
account, manage customers, generate branded PDF invoices, and email them
directly to customers.

## Features

- Account-based access — each user's customers and invoices are private
  to their account
- Customer management (name, phone, email, address)
- Invoice creation with multiple line items, tax %, and due dates
- Auto-incrementing invoice numbers
- Branded PDF generation per business profile
- One-click email sending of invoices with PDF attachment
- Dashboard with monthly revenue and outstanding balance summaries

## Tech Stack

- **Backend:** Flask, Flask-SQLAlchemy, Flask-Login
- **Database:** SQLite (swap `DATABASE_URL` for Postgres in production)
- **PDF generation:** ReportLab
- **Frontend:** Server-rendered Jinja2 templates, vanilla CSS/JS

## Setup

**1. Install dependencies:**
```bash
pip install -r requirements.txt
```

**2. Configure environment variables:**
```bash
cp .env.example .env
```
Fill in:
- `SECRET_KEY` — generate with `python -c "import secrets; print(secrets.token_hex(32))"`
- `SMTP_USER` / `SMTP_PASSWORD` — required only if you want automatic
  email sending (a Gmail App Password works for testing)

**3. Run the app:**
```bash
python app.py
```

**4. Open** `http://127.0.0.1:5000` and register an account.

## Project Structure

```
quickbill/
├── app.py              # routes and application factory
├── models.py            # SQLAlchemy models (User, Customer, Invoice, InvoiceItem)
├── pdf_utils.py          # PDF invoice generation
├── email_utils.py        # SMTP email sending
├── templates/            # Jinja2 templates
├── static/style.css      # styling
└── requirements.txt
```

## Deployment

For a public deployment, use a production WSGI server (`gunicorn app:app`
is included in requirements.txt) behind a host like Render or Railway,
and switch `DATABASE_URL` to a hosted Postgres instance.

## Notes

This is a working MVP. Known gaps before production use at scale:
password reset flow, WhatsApp/SMS sending, subscription billing, and a
production-grade transactional email provider (Gmail SMTP has daily
sending limits).