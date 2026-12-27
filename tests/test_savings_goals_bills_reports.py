import io
from datetime import timedelta
from decimal import Decimal

from openpyxl import load_workbook

from smartsave.extensions import db
from smartsave.models import DailySaving, Expense, Income, SavingGoal, UpcomingBill
from smartsave.utils.dates import today_ist
from tests.conftest import login_client


def test_daily_savings_and_streak(client, app, sample_user):
    login_client(client, sample_user.email, "StrongPass123")
    today = today_ist()

    client.post(
        "/savings/add",
        data={
            "amount": "150.00",
            "date": (today - timedelta(days=1)).strftime("%Y-%m-%d"),
            "saving_method": "Cash / Piggy Bank",
            "notes": "Yesterday",
        },
    )
    resp = client.post(
        "/savings/add",
        data={
            "amount": "200.00",
            "date": today.strftime("%Y-%m-%d"),
            "saving_method": "Bank Savings Account",
            "notes": "Today",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    body = resp.get_data(as_text=True)
    assert "2 Days" in body
    assert "₹350.00" in body


def test_saving_goals_and_contributions(client, app, sample_user):
    login_client(client, sample_user.email, "StrongPass123")
    today = today_ist()

    resp = client.post(
        "/goals/add",
        data={
            "title": "Emergency Fund",
            "target_amount": "1000.00",
            "saved_amount": "400.00",
            "target_date": (today + timedelta(days=30)).strftime("%Y-%m-%d"),
            "priority": "High",
            "status": "Active",
        },
        follow_redirects=True,
    )
    assert b"Emergency Fund" in resp.data

    with app.app_context():
        goal = SavingGoal.query.filter_by(user_id=sample_user.id).first()
        gid = goal.id

    contrib_resp = client.post(
        f"/goals/{gid}/contribute",
        data={"amount": "600.00", "date": today.strftime("%Y-%m-%d"), "notes": "Final deposit"},
        follow_redirects=True,
    )
    assert contrib_resp.status_code == 200
    assert b"Completed" in contrib_resp.data


def test_upcoming_bills_mark_paid_logs_expense(client, app, sample_user):
    login_client(client, sample_user.email, "StrongPass123")
    today = today_ist()

    client.post(
        "/bills/add",
        data={
            "title": "Electricity Bill",
            "amount": "1250.00",
            "due_date": (today + timedelta(days=2)).strftime("%Y-%m-%d"),
            "category": "Electricity",
            "payment_method": "UPI",
            "frequency": "Monthly",
        },
        follow_redirects=True,
    )

    with app.app_context():
        bill = UpcomingBill.query.filter_by(user_id=sample_user.id).first()
        bill_id = bill.id

    pay_resp = client.post(f"/bills/{bill_id}/mark-paid", follow_redirects=True)
    assert b"marked as paid" in pay_resp.data

    with app.app_context():
        paid_bill = db.session.get(UpcomingBill, bill_id)
        assert paid_bill.is_paid is True
        exp = Expense.query.filter_by(user_id=sample_user.id, title="Electricity Bill").first()
        assert exp is not None
        assert exp.amount == Decimal("1250.00")


def test_reports_and_csv_excel_exports(client, app, sample_user):
    today = today_ist()
    with app.app_context():
        db.session.add(
            Income(
                user_id=sample_user.id,
                amount=Decimal("10000.00"),
                category="Salary",
                description="Bonus",
                date=today,
                payment_method="Bank Transfer",
            )
        )
        db.session.add(
            Expense(
                user_id=sample_user.id,
                title="Groceries",
                amount=Decimal("1450.00"),
                category="Food",
                date=today,
                payment_method="UPI",
            )
        )
        db.session.commit()

    login_client(client, sample_user.email, "StrongPass123")

    rep_resp = client.get("/reports/?range=this_month")
    assert rep_resp.status_code == 200
    rep_body = rep_resp.get_data(as_text=True)
    assert "Food" in rep_body
    assert "₹1,450.00" in rep_body

    csv_resp = client.get("/reports/export/csv?range=this_month")
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.content_type
    assert b"Groceries" in csv_resp.data

    xlsx_resp = client.get("/reports/export/excel?range=this_month")
    assert xlsx_resp.status_code == 200
    wb = load_workbook(io.BytesIO(xlsx_resp.data))
    assert "Summary" in wb.sheetnames
    assert "Expenses" in wb.sheetnames
    assert wb["Expenses"]["B2"].value == "Groceries"
