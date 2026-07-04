import pytest


@pytest.mark.asyncio
async def test_rate_limit_login(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")
    from importlib import reload

    import app.core.config as config_module
    import app.core.rate_limit as rate_limit_module
    import app.main as main_module

    config_module.get_settings.cache_clear()
    reload(rate_limit_module)
    reload(main_module)

    from httpx import ASGITransport, AsyncClient

    transport = ASGITransport(app=main_module.app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        for _ in range(6):
            response = await client.post(
                "/api/public/auth/login",
                json={"email": "admin@college.edu", "password": "wrong"},
            )
        assert response.status_code == 429
