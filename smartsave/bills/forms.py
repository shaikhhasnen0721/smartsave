from flask_wtf import FlaskForm
from wtforms import DecimalField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, Length, NumberRange, Optional

from smartsave.models import BILL_FREQUENCIES, EXPENSE_CATEGORIES, PAYMENT_METHODS
from smartsave.utils.dates import today_ist
from smartsave.utils.forms import FlexibleDateField


class UpcomingBillForm(FlaskForm):
    title = StringField(
        "Payment / Bill Title",
        validators=[DataRequired(), Length(min=2, max=150)],
        render_kw={"placeholder": "e.g. Hostel Rent / Jio Fiber Recharge / Electricity"},
    )
    amount = DecimalField(
        "Amount (₹ INR)",
        validators=[DataRequired(), NumberRange(min=1.00, message="Amount must be at least ₹1.00.")],
        places=2,
        render_kw={"placeholder": "e.g. 4500.00", "step": "0.01", "min": "1.00"},
    )
    due_date = FlexibleDateField(
        "Due Date",
        validators=[DataRequired()],
        default=today_ist,
    )
    category = SelectField(
        "Expense Category",
        choices=[(c, c) for c in EXPENSE_CATEGORIES],
        default="Bills",
    )
    payment_method = SelectField(
        "Preferred Payment Method",
        choices=[(m, m) for m in PAYMENT_METHODS],
        default="UPI",
    )
    frequency = SelectField(
        "Frequency",
        choices=[(f, f) for f in BILL_FREQUENCIES],
        default="Monthly",
    )
    notes = StringField(
        "Optional Notes",
        validators=[Optional(), Length(max=255)],
        render_kw={"placeholder": "e.g. Auto-debit / Landlord UPI"},
    )
    submit = SubmitField("Save Upcoming Bill")
