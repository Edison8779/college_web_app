import pytest
from httpx import ASGITransport, AsyncClient

from app.core.constants import API_PREFIX
from app.main import app


@pytest.mark.asyncio
async def test_health_endpoint_returns_200():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get(f"{API_PREFIX}/public/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] in ("ok", "degraded")
    assert body["google_oauth"]["status"] == "skipped"  # no creds in CI
    assert body["firebase"]["status"] == "skipped"
