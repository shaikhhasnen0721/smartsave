from datetime import datetime
from decimal import Decimal
from zoneinfo import ZoneInfo

from flask import current_app
from flask_login import UserMixin
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from smartsave.extensions import db, login_manager

IST = ZoneInfo("Asia/Kolkata")


def now_ist() -> datetime:
    """Return current naive datetime in Asia/Kolkata for consistent DB storage."""
    return datetime.now(IST).replace(tzinfo=None)


INCOME_CATEGORIES = [
    "Pocket Money",
    "Salary",
    "Freelancing",
    "Part-time Job",
    "Business",
    "Gift",
    "Other Income",
]

EXPENSE_CATEGORIES = [
    "Food",
    "Petrol & Transport",
    "Education",
    "Shopping",
    "Hostel & Rent",
    "Electricity",
    "Internet & Mobile Recharge",
    "Entertainment",
    "Health & Personal Care",
    "Travel",
    "Bills",
    "Other Expenses",
]

PAYMENT_METHODS = [
    "UPI",
    "Cash",
    "Debit Card",
    "Credit Card",
    "Bank Transfer",
    "Wallet",
    "Other",
]

SAVING_METHODS = [
    "Bank Savings Account",
    "Cash / Piggy Bank",
    "UPI AutoSave / Jar",
    "Recurring Deposit",
    "Mutual Fund / SIP",
    "Emergency Fund",
    "Other",
]

BILL_FREQUENCIES = [
    "One-time",
    "Monthly",
    "Quarterly",
    "Yearly",
]

USER_PROFILE_TYPES = [
    "Student",
    "Hostel Resident",
    "Salaried Employee",
    "Freelancer",
    "Individual",
]


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    profile_type = db.Column(db.String(50), nullable=False, default="Individual")
    monthly_budget_default = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("15000.00"))
    daily_saving_target = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("100.00"))
    dark_mode = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=now_ist)
    updated_at = db.Column(db.DateTime, nullable=False, default=now_ist, onupdate=now_ist)

    incomes = db.relationship("Income", backref="user", lazy="dynamic", cascade="all, delete-orphan")
    expenses = db.relationship("Expense", backref="user", lazy="dynamic", cascade="all, delete-orphan")
    daily_savings = db.relationship("DailySaving", backref="user", lazy="dynamic", cascade="all, delete-orphan")
    budgets = db.relationship("Budget", backref="user", lazy="dynamic", cascade="all, delete-orphan")
    saving_goals = db.relationship("SavingGoal", backref="user", lazy="dynamic", cascade="all, delete-orphan")
    upcoming_bills = db.relationship("UpcomingBill", backref="user", lazy="dynamic", cascade="all, delete-orphan")

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def get_reset_token(self) -> str:
        serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
        return serializer.dumps({"user_id": self.id, "email": self.email}, salt="smartsave-password-reset")

    @staticmethod
    def verify_reset_token(token: str, max_age: int = 1800):
        serializer = URLSafeTimedSerializer(current_app.config["SECRET_KEY"])
        try:
            data = serializer.loads(token, salt="smartsave-password-reset", max_age=max_age)
        except (SignatureExpired, BadSignature):
            return None
        user = db.session.get(User, data.get("user_id"))
        if user and user.email == data.get("email"):
            return user
        return None

    @property
    def initials(self) -> str:
        parts = [p[0].upper() for p in self.full_name.split() if p]
        return "".join(parts[:2]) or "SS"


@login_manager.user_loader
def load_user(user_id: str):
    return db.session.get(User, int(user_id))


class Income(db.Model):
    __tablename__ = "incomes"
    __table_args__ = (
        db.Index("ix_incomes_user_date", "user_id", "date"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    category = db.Column(db.String(60), nullable=False)
    description = db.Column(db.String(200), nullable=False)
    date = db.Column(db.Date, nullable=False)
    payment_method = db.Column(db.String(50), nullable=False, default="UPI")
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=now_ist)
    updated_at = db.Column(db.DateTime, nullable=False, default=now_ist, onupdate=now_ist)


class Expense(db.Model):
    __tablename__ = "expenses"
    __table_args__ = (
        db.Index("ix_expenses_user_date", "user_id", "date"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(150), nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    category = db.Column(db.String(60), nullable=False)
    date = db.Column(db.Date, nullable=False)
    payment_method = db.Column(db.String(50), nullable=False, default="UPI")
    description = db.Column(db.Text, nullable=True)
    receipt_filename = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=now_ist)
    updated_at = db.Column(db.DateTime, nullable=False, default=now_ist, onupdate=now_ist)


class DailySaving(db.Model):
    __tablename__ = "daily_savings"
    __table_args__ = (
        db.Index("ix_daily_savings_user_date", "user_id", "date"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    date = db.Column(db.Date, nullable=False)
    saving_method = db.Column(db.String(60), nullable=False, default="Bank Savings Account")
    notes = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=now_ist)


class Budget(db.Model):
    __tablename__ = "budgets"
    __table_args__ = (
        db.UniqueConstraint("user_id", "month", "year", "category", name="uq_budget_user_month_year_cat"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    month = db.Column(db.Integer, nullable=False)
    year = db.Column(db.Integer, nullable=False)
    category = db.Column(db.String(60), nullable=False, default="Overall")
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    alert_threshold = db.Column(db.Integer, nullable=False, default=80)
    created_at = db.Column(db.DateTime, nullable=False, default=now_ist)
    updated_at = db.Column(db.DateTime, nullable=False, default=now_ist, onupdate=now_ist)


class SavingGoal(db.Model):
    __tablename__ = "saving_goals"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(150), nullable=False)
    target_amount = db.Column(db.Numeric(12, 2), nullable=False)
    saved_amount = db.Column(db.Numeric(12, 2), nullable=False, default=Decimal("0.00"))
    target_date = db.Column(db.Date, nullable=True)
    priority = db.Column(db.String(20), nullable=False, default="Medium")
    status = db.Column(db.String(20), nullable=False, default="Active")
    notes = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=now_ist)
    updated_at = db.Column(db.DateTime, nullable=False, default=now_ist, onupdate=now_ist)

    contributions = db.relationship(
        "GoalContribution", backref="goal", lazy="dynamic", cascade="all, delete-orphan"
    )

    @property
    def progress_percent(self) -> float:
        if not self.target_amount or float(self.target_amount) <= 0:
            return 0.0
        pct = (float(self.saved_amount) / float(self.target_amount)) * 100.0
        return min(round(pct, 1), 100.0)


class GoalContribution(db.Model):
    __tablename__ = "goal_contributions"

    id = db.Column(db.Integer, primary_key=True)
    goal_id = db.Column(db.Integer, db.ForeignKey("saving_goals.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    date = db.Column(db.Date, nullable=False)
    notes = db.Column(db.String(200), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=now_ist)


class UpcomingBill(db.Model):
    __tablename__ = "upcoming_bills"
    __table_args__ = (
        db.Index("ix_bills_user_due_date", "user_id", "due_date"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(150), nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    due_date = db.Column(db.Date, nullable=False)
    category = db.Column(db.String(60), nullable=False, default="Bills")
    payment_method = db.Column(db.String(50), nullable=False, default="UPI")
    frequency = db.Column(db.String(30), nullable=False, default="Monthly")
    is_paid = db.Column(db.Boolean, nullable=False, default=False)
    paid_date = db.Column(db.Date, nullable=True)
    notes = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=now_ist)
    updated_at = db.Column(db.DateTime, nullable=False, default=now_ist, onupdate=now_ist)
