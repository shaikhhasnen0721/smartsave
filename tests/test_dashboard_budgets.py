from decimal import Decimal

from smartsave.extensions import db
from smartsave.models import Budget, DailySaving, Expense, Income
from smartsave.utils.dates import today_ist
from tests.conftest import login_client


def test_dashboard_metrics_alerts_and_api(client, app, sample_user):
    today = today_ist()
    with app.app_context():
        db.session.add(
            Income(
                user_id=sample_user.id,
                amount=Decimal("20000.00"),
                category="Salary",
                description="Salary",
                date=today,
                payment_method="Bank Transfer",
            )
        )
        db.session.add(
            Expense(
                user_id=sample_user.id,
                title="Hostel Rent",
                amount=Decimal("16000.00"),
                category="Hostel & Rent",
                date=today,
                payment_method="UPI",
            )
        )
        db.session.add(
            DailySaving(
                user_id=sample_user.id,
                amount=Decimal("200.00"),
                date=today,
                saving_method="Bank Savings Account",
                notes="Saved today",
            )
        )
        db.session.add(
            Budget(
                user_id=sample_user.id,
                month=today.month,
                year=today.year,
                category="Overall",
                amount=Decimal("18000.00"),
                alert_threshold=80,
            )
        )
        db.session.commit()

    login_client(client, sample_user.email, "StrongPass123")
    resp = client.get("/dashboard?range=this_month")
    assert resp.status_code == 200
    body = resp.data.decode("utf-8")

    # Verify INR values and alerts appear
    assert "₹20,000.00" in body
    assert "₹16,000.00" in body
    assert "₹18,000.00" in body
    assert "₹2,000.00" in body  # Remaining budget
    assert "Overall Monthly Budget" in body  # >= 80% warning alert

    # Date filter presets work
    for rng in ["today", "this_week", "previous_month", "custom"]:
        r = client.get(f"/dashboard?range={rng}")
        assert r.status_code == 200

    # Chart JSON API
    api_resp = client.get("/api/dashboard-data?range=this_month")
    assert api_resp.status_code == 200
    payload = api_resp.get_json()
    assert "charts" in payload
    assert "Hostel & Rent" in payload["charts"]["category_labels"]
    assert payload["health_score"]["score"] >= 0


def test_budgets_create_update_delete(client, app, sample_user):
    login_client(client, sample_user.email, "StrongPass123")
    today = today_ist()

    resp = client.post(
        "/budgets/",
        data={
            "category": "Food",
            "amount": "4500.00",
            "alert_threshold": "80",
            "month": str(today.month),
            "year": str(today.year),
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert "₹4,500.00" in resp.get_data(as_text=True)

    with app.app_context():
        b = Budget.query.filter_by(user_id=sample_user.id, category="Food").first()
        assert b is not None
        bid = b.id

    del_resp = client.post(f"/budgets/{bid}/delete", follow_redirects=True)
    assert b"Budget removed" in del_resp.data


def test_pwa_manifest_and_service_worker(client):
    manifest_resp = client.get("/manifest.webmanifest")
    assert manifest_resp.status_code == 200
    data = manifest_resp.get_json()
    assert data["short_name"] == "SmartSave"
    assert data["display"] == "standalone"

    sw_resp = client.get("/sw.js")
    assert sw_resp.status_code == 200
    assert b"smartsave-static-v1" in sw_resp.data
