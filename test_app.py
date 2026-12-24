"""Tests for the Flask Student Registration application."""

# pylint: disable=wrong-import-position,redefined-outer-name,redefined-outer-name

import os

os.environ.setdefault("MONGO_URI", "mongodb://localhost:27017/test_student_db")

import pytest
from bson.objectid import ObjectId
from pymongo.errors import ServerSelectionTimeoutError

from app import app, mongo


@pytest.fixture
def app_client():
    """Create a test client and prepare test database."""
    app.config["TESTING"] = True
    client = app.test_client()

    with app.app_context():
        mongo.db.students.delete_many({})
        mongo.db.students.insert_one(
            {
                "_id": ObjectId("66fddff25f4b5f6a0a123456"),
                "name": "Test Student",
                "email": "test@student.com",
                "course": "Flask",
            }
        )

    yield client

    with app.app_context():
        mongo.cx.drop_database("test_student_db")


def test_home_page(app_client):
    """Test if home page loads correctly."""
    response = app_client.get("/")
    assert response.status_code == 200
    assert b"Test Student" in response.data


def test_add_student(app_client):
    """Test adding a new student."""
    data = {"name": "New User", "email": "new@user.com", "course": "Python"}
    response = app_client.post("/add", data=data, follow_redirects=True)
    assert response.status_code == 200
    assert b"New User" in response.data


def test_update_student(app_client):
    """Test updating a student."""
    student_id = "66fddff25f4b5f6a0a123456"
    data = {
        "name": "Updated Name",
        "email": "updated@student.com",
        "course": "Updated Course",
    }
    response = app_client.post(
        f"/update/{student_id}", data=data, follow_redirects=True
    )
    assert response.status_code == 200
    assert b"Updated Name" in response.data


def test_delete_student(app_client):
    """Test deleting a student."""
    with app.app_context():
        student_id = mongo.db.students.insert_one(
            {"name": "Temp User", "email": "temp@user.com", "course": "Temp Course"}
        ).inserted_id

    response = app_client.get(f"/delete/{student_id}", follow_redirects=True)
    assert response.status_code == 200
    assert b"Temp User" not in response.data


def test_health_ok(app_client):
    """Health route returns 200 when the database is reachable."""
    response = app_client.get("/health")
    assert response.status_code == 200


def test_health_database_down(app_client, monkeypatch):
    """Health route returns 503 when the database is not reachable."""

    class BrokenAdmin:
        def command(self, *args):
            raise ServerSelectionTimeoutError("database down")

    class BrokenClient:
        admin = BrokenAdmin()

        def drop_database(self, name):
            pass

    with monkeypatch.context() as patch:
        patch.setattr(mongo, "cx", BrokenClient())
        response = app_client.get("/health")

    assert response.status_code == 503


def test_add_student_missing_field(app_client):
    """Form with missing fields is rejected."""
    response = app_client.post("/add", data={"name": "Only Name"})
    assert response.status_code == 400


def test_unknown_page(app_client):
    """Unknown URL returns 404."""
    response = app_client.get("/does-not-exist")
    assert response.status_code == 404


def test_fail_demo():
    assert 1 == 2
