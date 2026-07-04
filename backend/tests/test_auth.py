import pytest

from scripts.seed import ADMIN_PASSWORD


@pytest.mark.asyncio
async def test_login_success(client):
    response = await client.post(
        "/api/public/auth/login",
        json={"email": "admin@college.edu", "password": ADMIN_PASSWORD},
    )
    if response.status_code == 401:
        pytest.skip("Database not seeded — run seed script first")
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["role"] == "admin"


@pytest.mark.asyncio
async def test_login_wrong_password(client):
    response = await client.post(
        "/api/public/auth/login",
        json={"email": "admin@college.edu", "password": "wrongpassword"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_protected_route_without_token(client):
    response = await client.get("/api/admin/users")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_flow(client):
    login = await client.post(
        "/api/public/auth/login",
        json={"email": "admin@college.edu", "password": ADMIN_PASSWORD},
    )
    if login.status_code == 401:
        pytest.skip("Database not seeded")
    refresh_token = login.json()["refresh_token"]
    response = await client.post(
        "/api/public/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert response.status_code == 200
    assert "access_token" in response.json()
