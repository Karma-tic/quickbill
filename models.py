"""
Database models for QuickBill.

Multi-tenancy note: every Customer and Invoice row is scoped to a
ShopOwner via owner_id. Every query in app.py filters by the logged-in
user's id, so one shop owner can never see another shop's data. This is
the core guarantee of a multi-tenant app -- if you extend this codebase,
never remove those filters.
"""

from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class ShopOwner(UserMixin, db.Model):
    __tablename__ = "shop_owners"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)

    # Business profile -- pulled into every invoice PDF this shop sends.
    business_name = db.Column(db.String(255), nullable=False)
    business_address = db.Column(db.String(500), default="")
    business_phone = db.Column(db.String(50), default="")
    business_email = db.Column(db.String(255), default="")  # shown as reply-to
    gstin = db.Column(db.String(50), default="")
    currency_symbol = db.Column(db.String(10), default="Rs.")

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    customers = db.relationship("Customer", backref="owner", lazy=True, cascade="all, delete-orphan")
    invoices = db.relationship("Invoice", backref="owner", lazy=True, cascade="all, delete-orphan")

    def set_password(self, raw_password):
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password):
        return check_password_hash(self.password_hash, raw_password)


class Customer(db.Model):
    __tablename__ = "customers"

    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("shop_owners.id"), nullable=False, index=True)

    name = db.Column(db.String(255), nullable=False)
    phone = db.Column(db.String(50), default="")
    email = db.Column(db.String(255), default="")
    address = db.Column(db.String(500), default="")

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    invoices = db.relationship("Invoice", backref="customer", lazy=True)


class Invoice(db.Model):
    __tablename__ = "invoices"

    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey("shop_owners.id"), nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"), nullable=False, index=True)

    invoice_number = db.Column(db.String(50), nullable=False)  # e.g. INV-0001, unique per owner
    issue_date = db.Column(db.Date, default=datetime.utcnow)
    due_date = db.Column(db.Date, nullable=True)
    tax_percent = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(20), default="draft")  # draft, sent, paid, overdue
    notes = db.Column(db.String(1000), default="")

    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    sent_at = db.Column(db.DateTime, nullable=True)

    items = db.relationship("InvoiceItem", backref="invoice", lazy=True, cascade="all, delete-orphan")

    @property
    def subtotal(self):
        return sum(item.quantity * item.unit_price for item in self.items)

    @property
    def tax_amount(self):
        return self.subtotal * (self.tax_percent / 100)

    @property
    def total(self):
        return self.subtotal + self.tax_amount


class InvoiceItem(db.Model):
    __tablename__ = "invoice_items"

    id = db.Column(db.Integer, primary_key=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey("invoices.id"), nullable=False, index=True)

    description = db.Column(db.String(500), nullable=False)
    quantity = db.Column(db.Float, default=1.0)
    unit_price = db.Column(db.Float, default=0.0)

    @property
    def line_total(self):
        return self.quantity * self.unit_price
