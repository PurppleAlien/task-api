import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_register_success(client: AsyncClient):
    resp = await client.post(
        "/auth/register",
        json={"email": "new@test.com", "username": "newuser1", "password": "secure123"},
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "new@test.com"
    assert data["username"] == "newuser1"
    assert data["role"] == "user"
    assert "id" in data
    assert "hashed_password" not in data


async def test_register_duplicate_email(client: AsyncClient):
    payload = {"email": "dup@test.com", "username": "dupuser1", "password": "pass1234"}
    await client.post("/auth/register", json=payload)
    resp = await client.post(
        "/auth/register",
        json={**payload, "username": "dupuser2"},
    )
    assert resp.status_code == 400
    assert "Email" in resp.json()["detail"]


async def test_register_duplicate_username(client: AsyncClient):
    await client.post(
        "/auth/register",
        json={"email": "uniq1@test.com", "username": "sharedname", "password": "pass1234"},
    )
    resp = await client.post(
        "/auth/register",
        json={"email": "uniq2@test.com", "username": "sharedname", "password": "pass1234"},
    )
    assert resp.status_code == 400


async def test_register_weak_password(client: AsyncClient):
    resp = await client.post(
        "/auth/register",
        json={"email": "weak@test.com", "username": "weakuser", "password": "123"},
    )
    assert resp.status_code == 422


async def test_login_success(client: AsyncClient):
    await client.post(
        "/auth/register",
        json={"email": "login@test.com", "username": "loginuser", "password": "pass1234"},
    )
    resp = await client.post(
        "/auth/login",
        json={"email": "login@test.com", "password": "pass1234"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


async def test_login_wrong_password(client: AsyncClient):
    await client.post(
        "/auth/register",
        json={"email": "wrongpass@test.com", "username": "wrongpassuser", "password": "correct"},
    )
    resp = await client.post(
        "/auth/login",
        json={"email": "wrongpass@test.com", "password": "incorrect"},
    )
    assert resp.status_code == 401


async def test_login_unknown_email(client: AsyncClient):
    resp = await client.post(
        "/auth/login",
        json={"email": "ghost@test.com", "password": "whatever"},
    )
    assert resp.status_code == 401


async def test_refresh_token(client: AsyncClient):
    await client.post(
        "/auth/register",
        json={"email": "refresh@test.com", "username": "refreshuser", "password": "pass1234"},
    )
    login = await client.post(
        "/auth/login",
        json={"email": "refresh@test.com", "password": "pass1234"},
    )
    refresh_token = login.json()["refresh_token"]

    resp = await client.post("/auth/refresh", json={"refresh_token": refresh_token})
    assert resp.status_code == 200
    assert "access_token" in resp.json()


async def test_refresh_with_access_token_fails(client: AsyncClient):
    await client.post(
        "/auth/register",
        json={"email": "badrefresh@test.com", "username": "badrefreshuser", "password": "pass1234"},
    )
    login = await client.post(
        "/auth/login",
        json={"email": "badrefresh@test.com", "password": "pass1234"},
    )
    access_token = login.json()["access_token"]

    resp = await client.post("/auth/refresh", json={"refresh_token": access_token})
    assert resp.status_code == 401


async def test_me_authenticated(client: AsyncClient, auth_headers: dict):
    resp = await client.get("/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    assert "email" in resp.json()


async def test_me_unauthenticated(client: AsyncClient):
    resp = await client.get("/auth/me")
    assert resp.status_code == 401
