from flask_wtf import FlaskForm
from wtforms import DecimalField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, Length, NumberRange, Optional

from smartsave.utils.dates import today_ist
from smartsave.utils.forms import FlexibleDateField


class SavingGoalForm(FlaskForm):
    title = StringField(
        "Goal Name",
        validators=[DataRequired(), Length(min=2, max=150)],
        render_kw={"placeholder": "e.g. Emergency Fund / Laptop / Semester Fee"},
    )
    target_amount = DecimalField(
        "Target Amount (₹ INR)",
        validators=[DataRequired(), NumberRange(min=10.00, message="Target must be at least ₹10.00.")],
        places=2,
        render_kw={"placeholder": "e.g. 25000.00", "step": "0.01", "min": "10.00"},
    )
    saved_amount = DecimalField(
        "Initial Saved Amount (₹ INR)",
        validators=[Optional(), NumberRange(min=0.00)],
        places=2,
        default=0.00,
    )
    target_date = FlexibleDateField(
        "Target Date (Optional)",
        validators=[Optional()],
    )
    priority = SelectField(
        "Priority",
        choices=[("High", "High"), ("Medium", "Medium"), ("Low", "Low")],
        default="Medium",
    )
    status = SelectField(
        "Status",
        choices=[("Active", "Active"), ("Completed", "Completed"), ("Paused", "Paused")],
        default="Active",
    )
    notes = StringField(
        "Notes",
        validators=[Optional(), Length(max=255)],
        render_kw={"placeholder": "Why this goal matters..."},
    )
    submit = SubmitField("Save Goal")


class GoalContributionForm(FlaskForm):
    amount = DecimalField(
        "Add Amount (₹ INR)",
        validators=[DataRequired(), NumberRange(min=1.00, message="Minimum contribution is ₹1.00.")],
        places=2,
        render_kw={"placeholder": "e.g. 500.00", "step": "0.01", "min": "1.00"},
    )
    date = FlexibleDateField("Date", validators=[DataRequired()], default=today_ist)
    notes = StringField("Notes", validators=[Optional(), Length(max=200)])
    submit = SubmitField("Add Contribution")
