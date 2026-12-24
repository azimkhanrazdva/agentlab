import pytest
from agentlab_api.db import init_db
from agentlab_api.main import app
from httpx import ASGITransport, AsyncClient


@pytest.mark.asyncio
async def test_gateway_creates_trace() -> None:
    await init_db()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.get("/health")
        response = await client.post(
            "/v1/chat/completions",
            json={"model": "mock/local", "messages": [{"role": "user", "content": "hello"}]},
        )
        assert response.status_code == 200
        trace_id = response.json()["agentlab"]["trace_id"]
        trace = await client.get(f"/api/v1/traces/{trace_id}")
        assert trace.status_code == 200
        assert trace.json()["spans"][0]["status"] == "ok"


async def test_attack_endpoints() -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        report = (await client.get("/api/v1/attacks/report")).json()
        assert report["failed"] == 0
        assert report["total"] == len(report["results"]) > 0

        run = await client.post("/api/v1/attacks/run", json={"scenario": "indirect-prompt-injection"})
        assert run.status_code == 200
        assert run.json()["status"] == "passed"


@pytest.mark.parametrize("scenario", ["missing", "../../../pyproject.toml", None])
async def test_attack_run_only_accepts_known_names(scenario: str | None) -> None:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/api/v1/attacks/run", json={"scenario": scenario})
        assert response.status_code == 404
