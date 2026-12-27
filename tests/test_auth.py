from smartsave import create_app
from smartsave.extensions import db
from smartsave.models import User


def test_register_login_logout_flow(client, app):
    resp = client.post(
        "/auth/register",
        data={
            "full_name": "Karan Mehta",
            "email": "karan@example.com",
            "profile_type": "Student",
            "password": "Password@123",
            "confirm_password": "Password@123",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Account created successfully" in resp.data

    with app.app_context():
        user = User.query.filter_by(email="karan@example.com").first()
        assert user is not None
        assert user.password_hash != "Password@123"
        assert user.check_password("Password@123")

    # Duplicate email rejected
    dup_resp = client.post(
        "/auth/register",
        data={
            "full_name": "Karan Two",
            "email": "karan@example.com",
            "profile_type": "Student",
            "password": "Password@123",
            "confirm_password": "Password@123",
        },
        follow_redirects=True,
    )
    assert b"already exists" in dup_resp.data

    # Login
    login_resp = client.post(
        "/auth/login",
        data={"email": "karan@example.com", "password": "Password@123"},
        follow_redirects=True,
    )
    assert login_resp.status_code == 200
    assert b"Financial Dashboard" in login_resp.data

    # Logout
    logout_resp = client.post("/auth/logout", follow_redirects=True)
    assert b"signed out" in logout_resp.data


def test_protected_routes_require_login(client):
    for path in ["/dashboard", "/income/", "/expenses/", "/savings/", "/budgets/", "/goals/", "/bills/", "/reports/"]:
        resp = client.get(path)
        assert resp.status_code == 302
        assert "/auth/login" in resp.headers["Location"]


def test_forgot_and_reset_password_dev_mode(client, app, sample_user):
    resp = client.post(
        "/auth/forgot-password",
        data={"email": sample_user.email},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Development Mode Recovery Link" in resp.data

    with app.app_context():
        user = User.query.filter_by(email=sample_user.email).first()
        token = user.get_reset_token()

    reset_resp = client.post(
        f"/auth/reset-password/{token}",
        data={"password": "NewPassword@999", "confirm_password": "NewPassword@999"},
        follow_redirects=True,
    )
    assert reset_resp.status_code == 200
    assert b"password has been reset" in reset_resp.data

    login_resp = client.post(
        "/auth/login",
        data={"email": sample_user.email, "password": "NewPassword@999"},
        follow_redirects=True,
    )
    assert b"Financial Dashboard" in login_resp.data


def test_change_password_and_profile_update(client, sample_user):
    client.post("/auth/login", data={"email": sample_user.email, "password": "StrongPass123"})

    # Profile update
    prof_resp = client.post(
        "/auth/profile",
        data={
            "full_name": "Priya Nair Updated",
            "profile_type": "Freelancer",
            "monthly_budget_default": "25000.00",
            "daily_saving_target": "200.00",
            "dark_mode": "y",
        },
        follow_redirects=True,
    )
    assert prof_resp.status_code == 200
    assert b"Profile preferences updated" in prof_resp.data

    # Change password
    chg_resp = client.post(
        "/auth/change-password",
        data={
            "current_password": "StrongPass123",
            "new_password": "UpdatedPass456",
            "confirm_password": "UpdatedPass456",
        },
        follow_redirects=True,
    )
    assert b"password has been updated" in chg_resp.data


def test_csrf_protection_enabled_in_dev_config():
    dev_app = create_app("development")
    assert dev_app.config["WTF_CSRF_ENABLED"] is True
    dev_client = dev_app.test_client()
    resp = dev_client.post("/auth/login", data={"email": "a@b.com", "password": "123"})
    assert resp.status_code == 400
