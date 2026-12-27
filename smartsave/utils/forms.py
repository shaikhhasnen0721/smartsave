from wtforms import DateField
from wtforms.validators import ValidationError

from smartsave.utils.dates import parse_date_input


class FlexibleDateField(DateField):
    """DateField accepting both YYYY-MM-DD (HTML5 date input) and DD-MM-YYYY (Indian standard)."""

    def process_formdata(self, valuelist):
        if not valuelist:
            self.data = None
            return
        raw = valuelist[0].strip()
        if not raw:
            self.data = None
            return
        parsed = parse_date_input(raw)
        if parsed is None:
            self.data = None
            raise ValidationError("Please enter a valid date (DD-MM-YYYY or YYYY-MM-DD).")
        self.data = parsed
