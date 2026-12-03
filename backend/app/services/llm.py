"""Gemini streaming for grounded answers. Retrieval and citations do not depend on this module."""

from __future__ import annotations

from collections.abc import AsyncIterator

from app.config import get_settings
from app.disclaimer import DISCLAIMER_TEXT
from app.services.retrieval import Hit

NOT_FOUND = (
    "I could not find a specific provision in my current Philippine law database covering that exact question."
)


def llm_configured() -> bool:
    return bool(get_settings().gemini_api_key)


def build_system_prompt(hits: list[Hit]) -> str:
    """The grounding rules and the retrieved provisions (HANDOFF.md, section 5B)."""
    context_blocks = []
    for hit in hits:
        context_blocks.append(
            f"### {hit.label} ({hit.law_title})\n"
            f"cite as: [[cite:{hit.law_slug}|{hit.anchor_id}|{hit.label}]]\n"
            f"{hit.content}"
        )
    context = "\n\n".join(context_blocks) if context_blocks else "(no provisions retrieved)"
    return f"""You are Abogad-AI, an assistant that explains Philippine law in plain English.

GROUNDING RULES
- Answer ONLY using the provisions below. Do not use outside knowledge of the law.
- If the provisions do not contain the answer, reply exactly: "{NOT_FOUND}"
- After every legal claim, add a citation using exactly this form, copying the cite token shown for that provision:
  [[cite:{{law_slug}}|{{anchor_id}}|{{Display Label}}]]
  Example: [[cite:ra-10173|sec-11|Republic Act No. 10173, Section 11]]
- Cite only the provisions listed below. Never invent a section number.

LANGUAGE
- If the user writes in Tagalog or Taglish, answer in natural Tagalog or Taglish. Keep statutory terms and citations exact.
- Otherwise answer in plain English that a person with no legal background can follow.

SCOPE
- End with a one-sentence reminder: {DISCLAIMER_TEXT}

PROVISIONS
{context}
"""


async def stream_answer(messages: list[dict], hits: list[Hit]) -> AsyncIterator[str]:
    """Yield text chunks from Gemini. Raises RuntimeError if the key is missing."""
    settings = get_settings()
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY is not set")

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.gemini_api_key)
    contents = [
        types.Content(
            role="model" if m["role"] == "assistant" else "user",
            parts=[types.Part(text=m["content"])],
        )
        for m in messages
    ]
    config = types.GenerateContentConfig(
        system_instruction=build_system_prompt(hits),
        temperature=0.2,
    )
    stream = await client.aio.models.generate_content_stream(
        model=settings.gemini_model,
        contents=contents,
        config=config,
    )
    async for chunk in stream:
        if chunk.text:
            yield chunk.text
