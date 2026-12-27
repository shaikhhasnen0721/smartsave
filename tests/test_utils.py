from datetime import date
from decimal import Decimal

from smartsave.config import normalize_database_url
from smartsave.utils.currency import format_inr, format_inr_compact, to_decimal
from smartsave.utils.dates import format_date_ist, get_date_range_preset, parse_date_input


def test_normalize_database_url_and_healthz(client):
    assert (
        normalize_database_url("mysql://user:pass@db.filess.io:3307/smartsave")
        == "mysql+pymysql://user:pass@db.filess.io:3307/smartsave?charset=utf8mb4"
    )
    assert (
        normalize_database_url("mysql+pymysql://u:p@h:3306/db?charset=utf8mb4")
        == "mysql+pymysql://u:p@h:3306/db?charset=utf8mb4"
    )
    assert (
        normalize_database_url("postgres://user:pass@ep-cool.neon.tech/neondb?sslmode=require")
        == "postgresql+psycopg://user:pass@ep-cool.neon.tech/neondb?sslmode=require"
    )
    assert (
        normalize_database_url("postgresql://user:pass@host:5432/db")
        == "postgresql+psycopg://user:pass@host:5432/db"
    )
    resp = client.get("/healthz")
    assert resp.status_code == 200
    assert resp.get_json()["status"] == "ok"


def test_format_inr_indian_grouping():
    assert format_inr(0) == "₹0.00"
    assert format_inr(1500) == "₹1,500.00"
    assert format_inr(150000) == "₹1,50,000.00"
    assert format_inr(Decimal("12345678.90")) == "₹1,23,45,678.90"
    assert format_inr(-2500.5) == "-₹2,500.50"
    assert format_inr(150000, show_decimals=False) == "₹1,50,000"


def test_format_inr_compact():
    assert format_inr_compact(500) == "₹500"
    assert format_inr_compact(2500) == "₹2.5K"
    assert format_inr_compact(150000) == "₹1.50 L"
    assert format_inr_compact(25000000) == "₹2.50 Cr"


def test_to_decimal_safe():
    assert to_decimal("199.995") == Decimal("200.00")
    assert to_decimal("invalid") == Decimal("0.00")
    assert to_decimal(None) == Decimal("0.00")


def test_date_formatting_and_parsing():
    d = date(2026, 12, 26)
    assert format_date_ist(d) == "26-12-2026"
    assert parse_date_input("26-12-2026") == d
    assert parse_date_input("2026-12-26") == d
    assert parse_date_input("not-a-date") is None


def test_date_range_presets():
    ref = date(2026, 12, 26)
    s, e, label = get_date_range_preset("today", ref_date=ref)
    assert s == ref and e == ref and label == "Today"

    s, e, label = get_date_range_preset("this_month", ref_date=ref)
    assert s == date(2026, 12, 1) and e == date(2026, 12, 31) and label == "This Month"

    s, e, label = get_date_range_preset("previous_month", ref_date=ref)
    assert s == date(2026, 11, 1) and e == date(2026, 11, 30) and label == "Previous Month"

    s, e, _ = get_date_range_preset("custom", "20-12-2026", "05-12-2026", ref_date=ref)
    assert s == date(2026, 12, 5) and e == date(2026, 12, 20)
