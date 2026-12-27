from flask_wtf import FlaskForm
from wtforms import DecimalField, SelectField, StringField, SubmitField, TextAreaField
from wtforms.validators import DataRequired, Length, NumberRange, Optional

from smartsave.models import INCOME_CATEGORIES, PAYMENT_METHODS
from smartsave.utils.dates import today_ist
from smartsave.utils.forms import FlexibleDateField


class IncomeForm(FlaskForm):
    amount = DecimalField(
        "Amount (₹ INR)",
        validators=[DataRequired(), NumberRange(min=0.01, message="Amount must be greater than ₹0.")],
        places=2,
        render_kw={"placeholder": "e.g. 15000.00", "step": "0.01", "min": "0.01"},
    )
    category = SelectField(
        "Income Category",
        choices=[(c, c) for c in INCOME_CATEGORIES],
        validators=[DataRequired()],
    )
    description = StringField(
        "Description",
        validators=[DataRequired(), Length(min=2, max=200)],
        render_kw={"placeholder": "e.g. Monthly Salary / Internship Stipend"},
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
    notes = TextAreaField(
        "Optional Notes",
        validators=[Optional(), Length(max=1000)],
        render_kw={"rows": 2, "placeholder": "Any extra details..."},
    )
    submit = SubmitField("Save Income")
