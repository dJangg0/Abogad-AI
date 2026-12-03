# Abogad-AI

*"Bawal ang manghula, mag-Abogad-AI ka."*

A web app for Filipino citizens, law students, and researchers to:

1. **Read** the 1987 Constitution, major codes, and Republic Acts section by section, with deep links such as `/laws/ra-10173#sec-11`.
2. **Ask** situational questions in English, Tagalog, or Taglish. Answers come from the law text and cite the exact section, for example `[Republic Act No. 10173, Section 11]`.
3. **Practice** with flashcard decks you configure by category, difficulty, and count.

> Abogad-AI provides legal information for educational purposes only. It does not constitute formal legal advice or create an attorney-client relationship.

## Layout

```
backend/
  app/                FastAPI app: api/ (laws, chat, flashcards), services/ (retrieval, embeddings, llm), db.py
  migrations/         001_init.sql (the handoff schema), 002_provision_plain_summary.sql
  scripts/            ingest_parquet.py (ETL), gen_flashcards.py (Gemini batch generator), pipeline/ (parsers)
  tests/
frontend/
  src/routes/         file-based routes: /, /laws, /laws/$slug, /chat, /quiz
  src/components/     handbook/, chat/, quiz/, search/ (Cmd+K), ui/
docker-compose.yml    pgvector/pgvector:pg17 with both migrations applied on first start
```

## Setup

Prerequisites: Docker, Node 22+, and [uv](https://docs.astral.sh/uv/) (Python 3.12 is installed by uv).

```bash
cp .env.example .env                       # then add GEMINI_API_KEY when you have one

docker compose up -d db                    # PostgreSQL 17 + pgvector, host port 5442

cd backend
uv sync --extra embed --extra llm          # bge-m3 (PyTorch) and Gemini client
uv run python -m scripts.ingest_parquet download   # about 830 MB into backend/data/raw/ (cached)
uv run python -m scripts.ingest_parquet audit      # parser check, exit 1 on CHECK
uv run python -m scripts.ingest_parquet load       # laws + provisions (re-runnable)
uv run python -m scripts.ingest_parquet embed      # bge-m3 vectors, about 15 min on a Mac (re-runnable)
uv run uvicorn app.main:app --reload --port 8000

cd ../frontend
npm install
npm run dev                                # http://localhost:5180, proxies /api to :8000
```

Checks:

```bash
cd backend && uv run pytest                # parser, flashcard validation, API, retrieval
cd frontend && npm run build               # typecheck + production build (with PWA service worker)
```

Ports: Postgres on **5442** and the web dev server on **5180**, because other local projects use 5432 and 5173.

## Search and chat

- **Cmd+K** runs keyword search over law titles and sections (full-text, instant).
- **Chat** runs hybrid retrieval: pgvector cosine similarity and PostgreSQL full-text, fused with Reciprocal Rank Fusion (k = 60), top 8 provisions. The answer streams over Server-Sent Events from Gemini.
- Without `GEMINI_API_KEY`, chat still returns the retrieved sources, and the UI says generation is not configured.

## Flashcards

`scripts/gen_flashcards.py` asks Gemini for one basic and one bar-level card per provision, in a fixed JSON schema. Every card is checked before insert: its `legal_basis` must name the law's code number and the section. Run it after the seed corpus is loaded:

```bash
uv run python -m scripts.gen_flashcards --per-law 20 --dry-run   # preview
uv run python -m scripts.gen_flashcards --per-law 20             # write (needs GEMINI_API_KEY)
```

## Data and licensing

The statutes come from the BetterGov.PH legal library (Hugging Face `bettergovph/gov-library`, CC BY-NC 4.0), which is taken from Lawphil.net, a project of the Arellano Law Foundation. The 1987 Constitution is fetched from lawphil.net because the dataset copy is missing Articles II and VIII–XVIII. **The license is non-commercial.** Commercial use needs a different source or permission.

Known source gaps:

- The Family Code is not in the seed corpus, so its gaps do not affect the app.
- Plain-English per-section summaries exist for only the first few sections of each Republic Act. Each Act has a law-level summary.

## Status

| Area | State |
| --- | --- |
| Phase 1: infrastructure, migrations, ETL (10 seed statutes, audit clean) | Done |
| Phase 1: embeddings (bge-m3, 1024 dims) | Running or done, see the last run |
| Phase 2: laws, provisions, Cmd+K search, hybrid retrieval, chat SSE | Built; chat generation needs `GEMINI_API_KEY` |
| Phase 2: flashcard endpoints | Built and tested with an empty table |
| Phase 2: flashcard generation | Written; not run (needs `GEMINI_API_KEY`) |
| Phase 3: handbook reader, scrollspy TOC, citation drawer, Cmd+K | Built |
| Phase 4: chat UI, quiz UI (flip cards, keyboard, persisted session), PWA caching | Built; quiz needs generated cards |
