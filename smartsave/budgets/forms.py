from flask_wtf import FlaskForm
from wtforms import DecimalField, IntegerField, SelectField, SubmitField
from wtforms.validators import DataRequired, NumberRange

from smartsave.models import EXPENSE_CATEGORIES


class BudgetForm(FlaskForm):
    category = SelectField(
        "Budget Scope",
        choices=[("Overall", "Overall Monthly Budget")] + [(c, c) for c in EXPENSE_CATEGORIES],
        validators=[DataRequired()],
    )
    amount = DecimalField(
        "Monthly Limit (₹ INR)",
        validators=[DataRequired(), NumberRange(min=1.00, message="Budget must be at least ₹1.00.")],
        places=2,
        render_kw={"placeholder": "e.g. 15000.00", "step": "0.01", "min": "1.00"},
    )
    alert_threshold = IntegerField(
        "Alert Threshold (%)",
        validators=[DataRequired(), NumberRange(min=10, max=100)],
        default=80,
    )
    month = IntegerField("Month", validators=[DataRequired(), NumberRange(min=1, max=12)])
    year = IntegerField("Year", validators=[DataRequired(), NumberRange(min=2020, max=2100)])
    submit = SubmitField("Save Budget")
