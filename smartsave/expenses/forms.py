from flask_wtf import FlaskForm
from flask_wtf.file import FileAllowed, FileField
from wtforms import DecimalField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, NumberRange, Optional

from smartsave.models import EXPENSE_CATEGORIES, PAYMENT_METHODS
from smartsave.utils.dates import today_ist
from smartsave.utils.forms import FlexibleDateField


class ExpenseForm(FlaskForm):
    title = StringField(
        "Expense Title",
        validators=[DataRequired(), Length(min=2, max=150)],
        render_kw={"placeholder": "e.g. Mess Lunch / Metro Pass / Electricity Bill"},
    )
    amount = DecimalField(
        "Amount (₹ INR)",
        validators=[DataRequired(), NumberRange(min=0.01, message="Amount must be greater than ₹0.")],
        places=2,
        render_kw={"placeholder": "e.g. 250.00", "step": "0.01", "min": "0.01"},
    )
    category = SelectField(
        "Category",
        choices=[(c, c) for c in EXPENSE_CATEGORIES],
        validators=[DataRequired()],
    )
    date = FlexibleDateField(
        "Date",
        validators=[DataRequired()],
        default=today_ist,
    )
    payment_method = SelectField(
        "Payment Method",
        choices=[(m, m) for m in PAYMENT_METHODS],
        validators=[DataRequired()],
    )
    description = TextAreaField(
        "Description / Notes",
        validators=[Optional(), Length(max=1000)],
        render_kw={"rows": 2, "placeholder": "Optional details about this expense..."},
    )
    receipt = FileField(
        "Optional Receipt Image (PNG, JPG, WEBP)",
        validators=[
            Optional(),
            FileAllowed(["png", "jpg", "jpeg", "webp"], "Images only (PNG, JPG, JPEG, WEBP)."),
        ],
    )
    submit = SubmitField("Save Expense")
