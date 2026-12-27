from flask_wtf import FlaskForm
from wtforms import DecimalField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, Length, NumberRange, Optional

from smartsave.models import SAVING_METHODS
from smartsave.utils.dates import today_ist
from smartsave.utils.forms import FlexibleDateField


class DailySavingForm(FlaskForm):
    amount = DecimalField(
        "Amount Saved (₹ INR)",
        validators=[DataRequired(), NumberRange(min=1.00, message="Minimum saving amount is ₹1.00.")],
        places=2,
        render_kw={"placeholder": "e.g. 150.00", "step": "0.01", "min": "1.00"},
    )
    date = FlexibleDateField(
        "Date",
        validators=[DataRequired()],
        default=today_ist,
    )
    saving_method = SelectField(
        "Saving Channel",
        choices=[(m, m) for m in SAVING_METHODS],
        validators=[DataRequired()],
    )
    notes = StringField(
        "Notes / Milestone",
        validators=[Optional(), Length(max=255)],
        render_kw={"placeholder": "e.g. Skipped outside coffee, saved ₹150"},
    )
    submit = SubmitField("Record Daily Saving")
