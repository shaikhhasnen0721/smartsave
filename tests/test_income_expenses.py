import io
from decimal import Decimal

from smartsave.extensions import db
from smartsave.models import EXPENSE_CATEGORIES, Expense, Income
from smartsave.utils.dates import today_ist
from tests.conftest import login_client, make_test_png_bytes


def test_income_crud_and_totals(client, app, sample_user):
    login_client(client, sample_user.email, "StrongPass123")
    today = today_ist()

    # Add income
    resp = client.post(
        "/income/add",
        data={
            "amount": "25000.00",
            "category": "Salary",
            "description": "Monthly Salary",
            "date": today.strftime("%d-%m-%Y"),
            "payment_method": "Bank Transfer",
            "notes": "Credited on time",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "₹25,000.00" in resp.get_data(as_text=True)

    with app.app_context():
        inc = Income.query.filter_by(user_id=sample_user.id).first()
        assert inc is not None
        inc_id = inc.id

    # Edit income
    edit_resp = client.post(
        f"/income/{inc_id}/edit",
        data={
            "amount": "30000.00",
            "category": "Salary",
            "description": "Revised Salary",
            "date": today.strftime("%Y-%m-%d"),
            "payment_method": "Bank Transfer",
            "notes": "",
        },
        follow_redirects=True,
    )
    assert "₹30,000.00" in edit_resp.get_data(as_text=True)

    # Search & filter
    search_resp = client.get("/income/?q=Revised&category=Salary")
    assert b"Revised Salary" in search_resp.data

    # Delete income
    del_resp = client.post(f"/income/{inc_id}/delete", follow_redirects=True)
    assert b"Income record deleted" in del_resp.data


def test_expense_crud_receipt_upload_and_isolation(client, app, sample_user, second_user):
    assert len(EXPENSE_CATEGORIES) == 12
    assert "Hostel & Rent" in EXPENSE_CATEGORIES
    assert "Internet & Mobile Recharge" in EXPENSE_CATEGORIES

    login_client(client, sample_user.email, "StrongPass123")
    today = today_ist()

    # Invalid negative amount fails validation
    bad_resp = client.post(
        "/expenses/add",
        data={
            "title": "Bad Expense",
            "amount": "-50.00",
            "category": "Food",
            "date": today.strftime("%Y-%m-%d"),
            "payment_method": "UPI",
        },
        follow_redirects=True,
    )
    assert b"greater than" in bad_resp.data

    # Add valid expense with PNG receipt
    png_stream = make_test_png_bytes()
    add_resp = client.post(
        "/expenses/add",
        data={
            "title": "Lunch Thali",
            "amount": "180.00",
            "category": "Food",
            "date": today.strftime("%Y-%m-%d"),
            "payment_method": "UPI",
            "description": "South Indian meals",
            "receipt": (png_stream, "lunch_bill.png"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert add_resp.status_code == 200
    assert "₹180.00" in add_resp.get_data(as_text=True)

    with app.app_context():
        exp = Expense.query.filter_by(user_id=sample_user.id).first()
        assert exp is not None
        assert exp.receipt_filename is not None
        exp_id = exp.id

    # Owner can view receipt
    rec_resp = client.get(f"/expenses/{exp_id}/receipt")
    assert rec_resp.status_code == 200

    # Add second expense to test sorting & filtering
    client.post(
        "/expenses/add",
        data={
            "title": "Metro Card Recharge",
            "amount": "500.00",
            "category": "Petrol & Transport",
            "date": today.strftime("%Y-%m-%d"),
            "payment_method": "Debit Card",
        },
    )
    sort_resp = client.get("/expenses/?sort=amount_desc")
    html = sort_resp.data.decode("utf-8")
    assert html.index("Metro Card Recharge") < html.index("Lunch Thali")

    # Reject non-image receipt upload
    bad_file = client.post(
        "/expenses/add",
        data={
            "title": "Fake Receipt",
            "amount": "100.00",
            "category": "Food",
            "date": today.strftime("%Y-%m-%d"),
            "payment_method": "Cash",
            "receipt": (io.BytesIO(b"not-an-image"), "malware.txt"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert b"Images only" in bad_file.data

    # User isolation: second_user cannot access or delete sample_user's expense or receipt
    client.post("/auth/logout")
    login_client(client, second_user.email, "OtherPass123")
    assert client.get(f"/expenses/{exp_id}/edit").status_code == 403
    assert client.get(f"/expenses/{exp_id}/receipt").status_code == 403
    assert client.post(f"/expenses/{exp_id}/delete").status_code == 403
