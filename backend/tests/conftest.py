import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pytest
from app import create_app
from app.config import TestingConfig
from app.extensions import db as _db


@pytest.fixture
def app():
    app = create_app(config_class=TestingConfig, seed_on_init=False)
    with app.app_context():
        _db.create_all()
        yield app
        _db.session.remove()
        _db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def auth_headers(client):
    res = client.post(
        "/api/auth/register",
        json={
            "full_name": "Test Organizer",
            "email": "testorg@eventsphere.io",
            "password": "Password@123",
            "role": "organizer",
        },
    )
    assert res.status_code == 201
    token = res.get_json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
