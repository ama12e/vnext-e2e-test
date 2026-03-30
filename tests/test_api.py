"""API tests for task manager."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app import app, init_db, DB_PATH


def setup_function():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
    init_db()


def test_create_task_api():
    client = app.test_client()
    resp = client.post("/api/tasks", json={"title": "Test task", "description": "A test"})
    assert resp.status_code == 201
    data = resp.get_json()
    assert data["title"] == "Test task"
    assert data["status"] == "open"


def test_list_tasks_api():
    client = app.test_client()
    client.post("/api/tasks", json={"title": "Task 1"})
    client.post("/api/tasks", json={"title": "Task 2"})
    resp = client.get("/api/tasks")
    assert resp.status_code == 200
    data = resp.get_json()
    assert len(data) == 2


def test_get_task_api():
    client = app.test_client()
    create_resp = client.post("/api/tasks", json={"title": "Detail test"})
    task_id = create_resp.get_json()["id"]
    resp = client.get(f"/api/tasks/{task_id}")
    assert resp.status_code == 200
    assert resp.get_json()["title"] == "Detail test"


def test_create_task_validation():
    client = app.test_client()
    resp = client.post("/api/tasks", json={"title": ""})
    assert resp.status_code == 400


def test_not_found():
    client = app.test_client()
    resp = client.get("/api/tasks/9999")
    assert resp.status_code == 404
