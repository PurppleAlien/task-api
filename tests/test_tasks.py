import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_create_task(client: AsyncClient, auth_headers: dict):
    resp = await client.post(
        "/tasks",
        json={"title": "Finish portfolio", "priority": "high"},
        headers=auth_headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "Finish portfolio"
    assert data["priority"] == "high"
    assert data["status"] == "pending"
    assert "id" in data


async def test_create_task_with_all_fields(client: AsyncClient, auth_headers: dict):
    resp = await client.post(
        "/tasks",
        json={
            "title": "Deploy API",
            "description": "Push to production server",
            "status": "in_progress",
            "priority": "high",
            "due_date": "2025-05-01",
        },
        headers=auth_headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["description"] == "Push to production server"
    assert data["due_date"] == "2025-05-01"


async def test_list_tasks(client: AsyncClient, auth_headers: dict):
    await client.post("/tasks", json={"title": "List task 1"}, headers=auth_headers)
    await client.post("/tasks", json={"title": "List task 2"}, headers=auth_headers)

    resp = await client.get("/tasks", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "items" in data
    assert "total" in data
    assert data["total"] >= 2


async def test_filter_tasks_by_status(client: AsyncClient, auth_headers: dict):
    await client.post("/tasks", json={"title": "Done task", "status": "done"}, headers=auth_headers)
    await client.post("/tasks", json={"title": "Pending task"}, headers=auth_headers)

    resp = await client.get("/tasks?status=done", headers=auth_headers)
    assert resp.status_code == 200
    for item in resp.json()["items"]:
        assert item["status"] == "done"


async def test_filter_tasks_by_priority(client: AsyncClient, auth_headers: dict):
    await client.post("/tasks", json={"title": "High task", "priority": "high"}, headers=auth_headers)

    resp = await client.get("/tasks?priority=high", headers=auth_headers)
    assert resp.status_code == 200
    for item in resp.json()["items"]:
        assert item["priority"] == "high"


async def test_get_task(client: AsyncClient, auth_headers: dict):
    create = await client.post("/tasks", json={"title": "Get me"}, headers=auth_headers)
    task_id = create.json()["id"]

    resp = await client.get(f"/tasks/{task_id}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["title"] == "Get me"


async def test_get_nonexistent_task(client: AsyncClient, auth_headers: dict):
    resp = await client.get("/tasks/999999", headers=auth_headers)
    assert resp.status_code == 404


async def test_update_task(client: AsyncClient, auth_headers: dict):
    create = await client.post("/tasks", json={"title": "Update me"}, headers=auth_headers)
    task_id = create.json()["id"]

    resp = await client.put(
        f"/tasks/{task_id}",
        json={"status": "done", "title": "Updated title"},
        headers=auth_headers,
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "done"
    assert data["title"] == "Updated title"


async def test_delete_task(client: AsyncClient, auth_headers: dict):
    create = await client.post("/tasks", json={"title": "Delete me"}, headers=auth_headers)
    task_id = create.json()["id"]

    del_resp = await client.delete(f"/tasks/{task_id}", headers=auth_headers)
    assert del_resp.status_code == 204

    get_resp = await client.get(f"/tasks/{task_id}", headers=auth_headers)
    assert get_resp.status_code == 404


async def test_cannot_access_other_users_task(client: AsyncClient):
    # Create user A and their task
    await client.post(
        "/auth/register",
        json={"email": "usera@test.com", "username": "usera", "password": "pass1234"},
    )
    login_a = await client.post(
        "/auth/login", json={"email": "usera@test.com", "password": "pass1234"}
    )
    headers_a = {"Authorization": f"Bearer {login_a.json()['access_token']}"}
    task = await client.post("/tasks", json={"title": "Private task"}, headers=headers_a)
    task_id = task.json()["id"]

    # Create user B and try to access user A's task
    await client.post(
        "/auth/register",
        json={"email": "userb@test.com", "username": "userb", "password": "pass1234"},
    )
    login_b = await client.post(
        "/auth/login", json={"email": "userb@test.com", "password": "pass1234"}
    )
    headers_b = {"Authorization": f"Bearer {login_b.json()['access_token']}"}

    resp = await client.get(f"/tasks/{task_id}", headers=headers_b)
    assert resp.status_code == 404


async def test_tasks_unauthorized(client: AsyncClient):
    resp = await client.get("/tasks")
    assert resp.status_code == 401
