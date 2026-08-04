"""
QuickBill -- multi-tenant invoice automation web app.

Run locally:
    pip install -r requirements.txt
    copy .env.example to .env and fill in real values
    python app.py
Then open http://127.0.0.1:5000
"""

import os
from datetime import datetime, date

from flask import Flask, render_template, request, redirect, url_for, flash, send_file, abort
from flask_login import (
    LoginManager, login_user, logout_user, login_required, current_user
)
from dotenv import load_dotenv

from models import db, ShopOwner, Customer, Invoice, InvoiceItem
from pdf_utils import generate_invoice_pdf
from email_utils import send_invoice_email

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-me")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///quickbill.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message = "Please log in to continue."


@app.template_filter("money")
def money_filter(value):
    return f"{value:,.2f}"


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(ShopOwner, int(user_id))


def owned_or_404(model, record_id):
    """Fetch a record and enforce that it belongs to the logged-in shop owner."""
    record = db.session.get(model, record_id)
    if record is None or record.owner_id != current_user.id:
        abort(404)
    return record


# ---------------------------------------------------------------------
# AUTH
# ---------------------------------------------------------------------
@app.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        business_name = request.form.get("business_name", "").strip()

        if not email or not password or not business_name:
            flash("Email, password, and business name are all required.", "error")
            return render_template("register.html")

        if ShopOwner.query.filter_by(email=email).first():
            flash("An account with that email already exists. Try logging in.", "error")
            return render_template("register.html")

        if len(password) < 8:
            flash("Password must be at least 8 characters.", "error")
            return render_template("register.html")

        owner = ShopOwner(email=email, business_name=business_name)
        owner.set_password(password)
        db.session.add(owner)
        db.session.commit()

        login_user(owner)
        flash("Welcome to QuickBill! Let's set up your business profile.", "success")
        return redirect(url_for("settings"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        owner = ShopOwner.query.filter_by(email=email).first()

        if owner is None or not owner.check_password(password):
            flash("Incorrect email or password.", "error")
            return render_template("login.html")

        login_user(owner)
        return redirect(url_for("dashboard"))

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))


# ---------------------------------------------------------------------
# SETTINGS (business profile shown on every invoice)
# ---------------------------------------------------------------------
@app.route("/settings", methods=["GET", "POST"])
@login_required
def settings():
    if request.method == "POST":
        current_user.business_name = request.form.get("business_name", "").strip()
        current_user.business_address = request.form.get("business_address", "").strip()
        current_user.business_phone = request.form.get("business_phone", "").strip()
        current_user.business_email = request.form.get("business_email", "").strip()
        current_user.gstin = request.form.get("gstin", "").strip()
        current_user.currency_symbol = request.form.get("currency_symbol", "Rs.").strip() or "Rs."
        db.session.commit()
        flash("Business profile updated.", "success")
        return redirect(url_for("settings"))

    return render_template("settings.html")


# ---------------------------------------------------------------------
# DASHBOARD
# ---------------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    invoices = Invoice.query.filter_by(owner_id=current_user.id).order_by(Invoice.created_at.desc()).all()

    this_month = datetime.utcnow().replace(day=1)
    revenue_this_month = sum(
        inv.total for inv in invoices
        if inv.status in ("sent", "paid") and inv.created_at and inv.created_at >= this_month
    )
    outstanding = sum(inv.total for inv in invoices if inv.status == "sent")
    total_customers = Customer.query.filter_by(owner_id=current_user.id).count()

    return render_template(
        "dashboard.html",
        invoices=invoices[:8],
        revenue_this_month=revenue_this_month,
        outstanding=outstanding,
        total_customers=total_customers,
        total_invoices=len(invoices),
    )


# ---------------------------------------------------------------------
# CUSTOMERS
# ---------------------------------------------------------------------
@app.route("/customers")
@login_required
def customers_list():
    customers = Customer.query.filter_by(owner_id=current_user.id).order_by(Customer.name).all()
    return render_template("customers.html", customers=customers)


@app.route("/customers/new", methods=["GET", "POST"])
@login_required
def customer_new():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        if not name:
            flash("Customer name is required.", "error")
            return render_template("customer_form.html", customer=None)

        customer = Customer(
            owner_id=current_user.id,
            name=name,
            phone=request.form.get("phone", "").strip(),
            email=request.form.get("email", "").strip(),
            address=request.form.get("address", "").strip(),
        )
        db.session.add(customer)
        db.session.commit()
        flash(f"Added {customer.name}.", "success")
        return redirect(url_for("customers_list"))

    return render_template("customer_form.html", customer=None)


@app.route("/customers/<int:customer_id>/edit", methods=["GET", "POST"])
@login_required
def customer_edit(customer_id):
    customer = owned_or_404(Customer, customer_id)

    if request.method == "POST":
        customer.name = request.form.get("name", "").strip()
        customer.phone = request.form.get("phone", "").strip()
        customer.email = request.form.get("email", "").strip()
        customer.address = request.form.get("address", "").strip()
        db.session.commit()
        flash("Customer updated.", "success")
        return redirect(url_for("customers_list"))

    return render_template("customer_form.html", customer=customer)


@app.route("/customers/<int:customer_id>/delete", methods=["POST"])
@login_required
def customer_delete(customer_id):
    customer = owned_or_404(Customer, customer_id)
    db.session.delete(customer)
    db.session.commit()
    flash("Customer deleted.", "success")
    return redirect(url_for("customers_list"))


# ---------------------------------------------------------------------
# INVOICES
# ---------------------------------------------------------------------
@app.route("/invoices")
@login_required
def invoices_list():
    invoices = Invoice.query.filter_by(owner_id=current_user.id).order_by(Invoice.created_at.desc()).all()
    return render_template("invoices.html", invoices=invoices)


def _next_invoice_number(owner_id):
    count = Invoice.query.filter_by(owner_id=owner_id).count()
    return f"INV-{count + 1:04d}"


@app.route("/invoices/new", methods=["GET", "POST"])
@login_required
def invoice_new():
    customers = Customer.query.filter_by(owner_id=current_user.id).order_by(Customer.name).all()

    if not customers:
        flash("Add a customer first before creating an invoice.", "error")
        return redirect(url_for("customer_new"))

    if request.method == "POST":
        customer_id = request.form.get("customer_id", type=int)
        customer = owned_or_404(Customer, customer_id) if customer_id else None
        if customer is None:
            flash("Please choose a valid customer.", "error")
            return render_template("invoice_form.html", customers=customers)

        due_date_str = request.form.get("due_date", "")
        due_date = datetime.strptime(due_date_str, "%Y-%m-%d").date() if due_date_str else None
        tax_percent = request.form.get("tax_percent", type=float) or 0.0
        notes = request.form.get("notes", "").strip()

        descriptions = request.form.getlist("item_description")
        quantities = request.form.getlist("item_quantity")
        prices = request.form.getlist("item_price")

        invoice = Invoice(
            owner_id=current_user.id,
            customer_id=customer.id,
            invoice_number=_next_invoice_number(current_user.id),
            issue_date=date.today(),
            due_date=due_date,
            tax_percent=tax_percent,
            notes=notes,
            status="draft",
        )
        db.session.add(invoice)

        has_item = False
        for desc, qty, price in zip(descriptions, quantities, prices):
            desc = desc.strip()
            if not desc:
                continue
            try:
                qty_val = float(qty) if qty else 1.0
                price_val = float(price) if price else 0.0
            except ValueError:
                continue
            invoice.items.append(InvoiceItem(description=desc, quantity=qty_val, unit_price=price_val))
            has_item = True

        if not has_item:
            db.session.rollback()
            flash("Add at least one line item.", "error")
            return render_template("invoice_form.html", customers=customers)

        db.session.commit()
        flash(f"Invoice {invoice.invoice_number} created.", "success")
        return redirect(url_for("invoice_view", invoice_id=invoice.id))

    return render_template("invoice_form.html", customers=customers)


@app.route("/invoices/<int:invoice_id>")
@login_required
def invoice_view(invoice_id):
    invoice = owned_or_404(Invoice, invoice_id)
    return render_template("invoice_view.html", invoice=invoice)


@app.route("/invoices/<int:invoice_id>/pdf")
@login_required
def invoice_pdf(invoice_id):
    invoice = owned_or_404(Invoice, invoice_id)
    pdf_path = generate_invoice_pdf(invoice)
    return send_file(pdf_path, as_attachment=True, download_name=f"{invoice.invoice_number}.pdf")


@app.route("/invoices/<int:invoice_id>/send", methods=["POST"])
@login_required
def invoice_send(invoice_id):
    invoice = owned_or_404(Invoice, invoice_id)
    customer = invoice.customer

    pdf_path = generate_invoice_pdf(invoice)

    emailed = False
    if customer.email:
        try:
            send_invoice_email(current_user, customer, invoice, pdf_path)
            emailed = True
        except Exception as e:
            flash(f"Could not email this invoice: {e}", "error")

    invoice.status = "sent"
    invoice.sent_at = datetime.utcnow()
    db.session.commit()

    if emailed:
        flash(f"Invoice {invoice.invoice_number} emailed to {customer.email}.", "success")
    elif customer.email:
        flash(f"Invoice {invoice.invoice_number} marked as sent, but the email failed -- download the PDF and send it manually.", "error")
    else:
        flash(f"Invoice {invoice.invoice_number} marked as sent. This customer has no email on file -- download the PDF to send via WhatsApp or SMS.", "success")

    return redirect(url_for("invoice_view", invoice_id=invoice.id))


@app.route("/invoices/<int:invoice_id>/mark-paid", methods=["POST"])
@login_required
def invoice_mark_paid(invoice_id):
    invoice = owned_or_404(Invoice, invoice_id)
    invoice.status = "paid"
    db.session.commit()
    flash(f"Invoice {invoice.invoice_number} marked as paid.", "success")
    return redirect(url_for("invoice_view", invoice_id=invoice.id))


@app.route("/invoices/<int:invoice_id>/delete", methods=["POST"])
@login_required
def invoice_delete(invoice_id):
    invoice = owned_or_404(Invoice, invoice_id)
    db.session.delete(invoice)
    db.session.commit()
    flash("Invoice deleted.", "success")
    return redirect(url_for("invoices_list"))


with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(debug=True)
