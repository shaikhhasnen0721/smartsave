import io
import os
import shutil

import pytest
from PIL import Image

from smartsave import create_app
from smartsave.extensions import db
from smartsave.models import User


@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()
    yield app
    with app.app_context():
        db.session.remove()
        db.drop_all()
    if os.path.isdir(app.config["UPLOAD_FOLDER"]):
        shutil.rmtree(app.config["UPLOAD_FOLDER"], ignore_errors=True)


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def sample_user(app):
    with app.app_context():
        user = User(
            full_name="Priya Nair",
            email="priya@example.com",
            profile_type="Salaried Employee",
        )
        user.set_password("StrongPass123")
        db.session.add(user)
        db.session.commit()
        _ = (user.id, user.email, user.full_name)
        db.session.expunge(user)
        return user


@pytest.fixture
def second_user(app):
    with app.app_context():
        user = User(
            full_name="Rohan Verma",
            email="rohan@example.com",
            profile_type="Student",
        )
        user.set_password("OtherPass123")
        db.session.add(user)
        db.session.commit()
        _ = (user.id, user.email, user.full_name)
        db.session.expunge(user)
        return user


def login_client(client, email: str, password: str):
    return client.post(
        "/auth/login",
        data={"email": email, "password": password},
        follow_redirects=True,
    )


def make_test_png_bytes() -> io.BytesIO:
    buf = io.BytesIO()
    img = Image.new("RGB", (40, 40), color=(22, 163, 74))
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf
