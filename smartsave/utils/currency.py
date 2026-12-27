from decimal import Decimal, InvalidOperation, ROUND_HALF_UP


def to_decimal(value) -> Decimal:
    """Safely convert numeric values to 2-decimal-place Decimal."""
    if value is None or value == "":
        return Decimal("0.00")
    if isinstance(value, Decimal):
        return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    try:
        return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError, TypeError):
        return Decimal("0.00")


def _indian_group_integer(num_str: str) -> str:
    """Format an integer digit string using Indian numbering system (3,2,2,...)."""
    if len(num_str) <= 3:
        return num_str
    last_three = num_str[-3:]
    rest = num_str[:-3]
    groups = []
    while len(rest) > 2:
        groups.insert(0, rest[-2:])
        rest = rest[:-2]
    if rest:
        groups.insert(0, rest)
    return ",".join(groups) + "," + last_three


def format_inr(value, show_decimals: bool = True) -> str:
    """Format an amount in Indian Rupees with Indian number grouping, e.g. ₹1,50,000.00."""
    amount = to_decimal(value)
    negative = amount < 0
    amount = abs(amount)

    formatted = f"{amount:.2f}"
    integer_part, decimal_part = formatted.split(".")
    grouped_int = _indian_group_integer(integer_part)

    prefix = "-₹" if negative else "₹"
    if show_decimals:
        return f"{prefix}{grouped_int}.{decimal_part}"
    return f"{prefix}{grouped_int}"


def format_inr_compact(value) -> str:
    """Compact Indian currency display (K, L, Cr) for tight chart tooltips or labels."""
    amount = float(to_decimal(value))
    sign = "-" if amount < 0 else ""
    abs_val = abs(amount)
    if abs_val >= 1_00_00_000:
        return f"{sign}₹{abs_val / 1_00_00_000:.2f} Cr"
    if abs_val >= 1_00_000:
        return f"{sign}₹{abs_val / 1_00_000:.2f} L"
    if abs_val >= 1_000:
        return f"{sign}₹{abs_val / 1_000:.1f}K"
    return format_inr(amount, show_decimals=False)
