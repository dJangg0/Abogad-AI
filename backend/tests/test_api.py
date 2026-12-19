"""API tests against the real seed database (docker compose up -d db; ingest first).

Tests skip themselves if the database is not reachable, so `pytest` stays green on a bare checkout.
"""

from __future__ import annotations

import os

import httpx
import pytest

from app.db import dispose_engine
from app.disclaimer import DISCLAIMER_TEXT
from app.main import app


@pytest.fixture(autouse=True)
async def _fresh_engine():
    yield
    await dispose_engine()  # each test gets its own event loop


@pytest.fixture
async def client():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


async def _db_available(client: httpx.AsyncClient) -> bool:
    try:
        response = await client.get("/api/health/db")
        return response.status_code == 200 and response.json().get("status") == "ok"
    except Exception:
        return False


async def test_health_does_not_need_database(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_database_down_returns_503(monkeypatch: pytest.MonkeyPatch) -> None:
    from app.config import get_settings

    await dispose_engine()
    monkeypatch.setattr(get_settings(), "database_url", "postgresql+asyncpg://postgres:postgres@127.0.0.1:1/x")
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        response = await c.get("/api/laws")
    assert response.status_code == 503
    assert "Database unavailable" in response.json()["detail"]


async def test_disclaimer_has_required_wording(client: httpx.AsyncClient) -> None:
    response = await client.get("/api/disclaimer")
    assert response.json()["text"] == DISCLAIMER_TEXT
    assert "educational purposes only" in DISCLAIMER_TEXT
    assert "does not constitute formal legal advice" in DISCLAIMER_TEXT


async def test_laws_list_and_filter(client: httpx.AsyncClient) -> None:
    if not await _db_available(client):
        pytest.skip("database not reachable")
    laws = (await client.get("/api/laws")).json()
    slugs = {law["slug"] for law in laws}
    assert {"1987-const", "rpc", "civil-code", "labor-code", "ra-10173", "ra-11313", "ra-11232"} <= slugs
    assert all(law["provision_count"] > 0 for law in laws)

    criminal = (await client.get("/api/laws", params={"category": "Criminal"})).json()
    assert [law["slug"] for law in criminal] == ["rpc"]

    found = (await client.get("/api/laws", params={"q": "cybercrime"})).json()
    assert [law["slug"] for law in found] == ["ra-10175"]


async def test_law_detail_returns_ordered_provisions(client: httpx.AsyncClient) -> None:
    if not await _db_available(client):
        pytest.skip("database not reachable")
    response = await client.get("/api/laws/ra-10173")
    assert response.status_code == 200
    body = response.json()
    assert body["law"]["code_number"] == "Republic Act No. 10173"
    anchors = [p["anchor_id"] for p in body["provisions"]]
    assert "sec-11" in anchors and anchors.index("sec-1") < anchors.index("sec-11")


async def test_unknown_law_is_404(client: httpx.AsyncClient) -> None:
    if not await _db_available(client):
        pytest.skip("database not reachable")
    assert (await client.get("/api/laws/does-not-exist")).status_code == 404


async def test_provision_has_neighbours_for_navigation(client: httpx.AsyncClient) -> None:
    if not await _db_available(client):
        pytest.skip("database not reachable")
    body = (await client.get("/api/provisions/ra-10173/sec-11")).json()
    assert body["section_number"] == "Section 11"
    assert body["section_title"] == "General Data Privacy Principles"
    assert body["prev_anchor_id"] == "sec-10"
    assert body["next_anchor_id"] == "sec-12"
    first = (await client.get("/api/provisions/ra-10173/sec-1")).json()
    assert first["prev_anchor_id"] is None


async def test_keyword_search_finds_exact_article(client: httpx.AsyncClient) -> None:
    if not await _db_available(client):
        pytest.skip("database not reachable")
    body = (await client.get("/api/search", params={"q": "Article 248"})).json()
    assert any(h["law_slug"] == "rpc" and h["anchor_id"] == "art-248" for h in body["provisions"])


async def test_flashcard_session_rejects_out_of_range_count(client: httpx.AsyncClient) -> None:
    if not await _db_available(client):
        pytest.skip("database not reachable")
    assert (await client.get("/api/flashcards/session", params={"count": 0})).status_code == 422
    assert (await client.get("/api/flashcards/session", params={"count": 101})).status_code == 422


async def test_flashcard_meta_is_empty_before_generation(client: httpx.AsyncClient) -> None:
    if not await _db_available(client):
        pytest.skip("database not reachable")
    body = (await client.get("/api/flashcards/meta")).json()
    assert set(body) >= {"categories", "difficulties", "total_available", "counts"}
    assert body["difficulties"] == ["basic", "bar-level"]


async def test_chat_streams_sources_then_done(client: httpx.AsyncClient) -> None:
    """Retrieval runs for real (needs the bge-m3 model and embeddings). Generation is skipped without a key."""
    if not await _db_available(client):
        pytest.skip("database not reachable")
    if os.environ.get("ABOGAD_AI_SKIP_MODEL_TESTS"):
        pytest.skip("model tests disabled")
    payload = {"messages": [{"role": "user", "content": "What law protects personal data?"}]}
    async with client.stream("POST", "/api/chat", json=payload) as response:
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        body = "".join([chunk async for chunk in response.aiter_text()])
    assert "event: sources" in body
    assert "event: done" in body
    assert DISCLAIMER_TEXT in body
