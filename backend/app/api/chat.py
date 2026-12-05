"""POST /api/chat: grounded answers streamed as Server-Sent Events.

Events (HANDOFF.md, section 6.4):
    sources  -> the retrieved provisions, so the UI can show citation chips immediately
    token    -> {"text": "..."} streamed answer text, with [[cite:...]] tokens inline
    error    -> {"message": "..."} if generation is unavailable or fails (sources are still sent)
    done     -> {"disclaimer": "..."}
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Literal

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.api.sse import sse
from app.db import get_engine
from app.disclaimer import DISCLAIMER_TEXT
from app.services import llm
from app.services.retrieval import hybrid_search

router = APIRouter(prefix="/api", tags=["chat"])


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=40)
    scope_law_slug: str | None = None


async def _events(request: ChatRequest) -> AsyncIterator[str]:
    last_user = next((m.content for m in reversed(request.messages) if m.role == "user"), None)
    if last_user is None:
        yield sse("error", {"message": "No user message to answer."})
        yield sse("done", {"disclaimer": DISCLAIMER_TEXT})
        return

    # Own session: a FastAPI dependency would not reliably stay open for the whole stream.
    async with async_sessionmaker(get_engine(), expire_on_commit=False)() as session:
        hits = await hybrid_search(session, last_user, law_slug=request.scope_law_slug, limit=8)

    yield sse(
        "sources",
        [
            {"provision_id": h.provision_id, "law_slug": h.law_slug, "anchor_id": h.anchor_id, "label": h.label}
            for h in hits
        ],
    )

    if not hits:
        yield sse("token", {"text": llm.NOT_FOUND})
        yield sse("done", {"disclaimer": DISCLAIMER_TEXT})
        return

    if not llm.llm_configured():
        yield sse(
            "error",
            {
                "message": "Answer generation is not configured on this server (GEMINI_API_KEY is missing). "
                "The provisions above are the ones retrieved for your question."
            },
        )
        yield sse("done", {"disclaimer": DISCLAIMER_TEXT})
        return

    try:
        async for text in llm.stream_answer(
            [{"role": m.role, "content": m.content} for m in request.messages], hits
        ):
            yield sse("token", {"text": text})
    except Exception as exc:  # surface provider errors to the client instead of dropping the stream
        yield sse("error", {"message": f"Answer generation failed: {type(exc).__name__}"})
    yield sse("done", {"disclaimer": DISCLAIMER_TEXT})


@router.post("/chat")
async def chat(request: ChatRequest) -> StreamingResponse:
    return StreamingResponse(
        _events(request),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
