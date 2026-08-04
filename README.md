# QuickBill

A multi-tenant invoice automation web app. Shop owners sign up, add their
customers, create invoices, and send them by email automatically — built
so you can run it locally today and deploy it as a real product later.

## What's actually in here

- **Multi-tenant accounts** — every shop owner has their own login, and
  their customers/invoices are private to them (enforced at the database
  query level, tested for cross-tenant leaks).
- **Customer management** — name, phone, email, address.
- **Invoice creation** — multiple line items, tax %, due dates, auto
  incrementing invoice numbers per shop (INV-0001, INV-0002...).
- **Branded PDF generation** — pulls each shop's own business name,
  address, GSTIN, and currency symbol into the PDF.
- **Automatic emailing** — one click sends the PDF invoice straight to
  the customer's inbox, with the shop owner's email set as Reply-To.
- **Dashboard** — revenue this month, outstanding balance, invoice list.

## What this is NOT (yet) — be honest with yourself before selling it

This is a solid, working MVP, not a finished commercial SaaS. Before you
charge strangers money for it, you still need:

- **WhatsApp/SMS sending** — not included. Email-only for now (see the
  original conversation for why: it's the free, fast-to-launch option;
  WhatsApp Business API / Twilio require business verification and cost
  per message).
- **A production database** — SQLite (what this ships with) is fine for
  a demo or a handful of shops. For real multi-customer traffic, switch
  `DATABASE_URL` to a hosted Postgres instance (Render, Railway, and
  Supabase all have free tiers to start).
- **A production email sender** — Gmail SMTP has sending limits
  (~500/day) and can get flagged as spam at scale. Before you have more
  than a few active shops, move to Postmark, SendGrid, or Amazon SES.
- **Payments from YOUR customers (the shop owners)** — there's no
  subscription billing here. If you're charging shop owners monthly for
  this, you'll want to add Razorpay/Stripe subscriptions.
- **Password reset flow** — currently if someone forgets their password,
  there's no "forgot password" email flow. Worth adding before public launch.
- **Terms of Service / Privacy Policy** — you're handling other
  businesses' customer data (names, phone numbers, emails). Get this in
  place before onboarding real shops.

None of this is hard to add — but ship the honest version to yourself
first, then layer these in as you get real users.

---

## Running it locally (Windows / PowerShell)

**1. Install Python** (3.10+) from python.org if you don't have it —
check "Add python.exe to PATH" during install.

**2. Open PowerShell in this folder and install dependencies:**
```powershell
pip install -r requirements.txt
```

**3. Set up your environment file:**
```powershell
copy .env.example .env
```
Open `.env` in Notepad and fill in:
- `SECRET_KEY` — generate one with:
  ```powershell
  python -c "import secrets; print(secrets.token_hex(32))"
  ```
- `SMTP_USER` / `SMTP_PASSWORD` — a Gmail address + an **App Password**
  (not your real Gmail password). Generate one at
  https://myaccount.google.com/apppasswords (requires 2-Step
  Verification turned on first). Without this, invoice emails won't send
  — but the app still works and you can download PDFs manually.

**4. Run it:**
```powershell
python app.py
```

**5. Open your browser to:** `http://127.0.0.1:5000`

Register an account (this becomes your first "shop owner" login), fill
in Business Settings, add a customer, and create your first invoice.

---

## Deploying it for real (so it has a public URL)

The simplest free option for a Flask app like this is **Render.com**:

1. Push this folder to a GitHub repo (same process you used for your
   restaurant site).
2. On Render.com, create a new **Web Service**, connect that repo.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. Add your `.env` values under Render's "Environment" tab (never commit
   your real `.env` file to GitHub — `.gitignore` below already excludes it).
6. For the database, either keep SQLite for a small pilot, or add a free
   Render Postgres instance and update `DATABASE_URL`.

You'll get a public URL like `https://quickbill-yourname.onrender.com`
that any shop owner can sign up on.

---

## Selling this as a service

Two realistic paths:

- **You host it, they use it** — one shared deployment, each shop owner
  just registers an account. You charge a monthly fee (start manually
  via UPI/bank transfer before building Razorpay subscriptions).
- **You set it up for them, they run it** — deploy a separate instance
  per client, charge a one-time setup fee. Less scalable, but zero
  ongoing infra cost to you and simpler to sell to a single shop owner
  who wants "their own system."

Start with 2–3 real shop owners on the manual-payment version before
investing in subscription billing or WhatsApp integration — validate
that people will actually pay before building the expensive parts.
