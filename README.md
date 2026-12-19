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
Makefile              make setup / make dev / make test / make e2e (see Quick start)
frontend/e2e/         Playwright end-to-end tests
scripts/              db.sh (start + wait for Postgres), dev.sh (backend + frontend together)
```

## Quick start

Prerequisites: Docker Desktop (running), Node 22+, and [uv](https://docs.astral.sh/uv/). uv installs Python 3.12.

**First time on a machine** (about 20 minutes, mostly the embedding step):

```bash
make setup
```

**Every day after that:**

```bash
make dev      # database + backend (:8000) + frontend (http://localhost:5180). Ctrl+C stops the servers.
```

All commands (`make` with no target lists them too):

| Command | What it does |
| --- | --- |
| `make setup` | One-time: creates `.env`, installs dependencies, starts the database, loads and embeds the laws |
| `make dev` | Starts the database, waits until it's ready, then runs the backend and frontend in one terminal |
| `make db` | Starts only the database |
| `make data` | Re-runs download, audit, load and embed. Safe to repeat; it skips work already done |
| `make stop` | Stops the database. The data is kept in the Docker volume |
| `make test` | Backend tests, then frontend typecheck and production build |
| `make e2e` | Browser tests of the whole app with Playwright (needs the law data loaded) |

**Spin-up checklist** for a new machine or a fresh clone:

1. Install Docker Desktop, Node 22+ and uv, and start Docker Desktop.
2. `make setup` and wait for *Setup done*.
3. Optional: put your `GEMINI_API_KEY` in `.env` (repo root) for chat answers and flashcard generation.
4. `make dev` and open http://localhost:5180.
5. Check everything works: `make test` and `make e2e` (run them in a second terminal while `make dev` is running, or on their own).

Configuration lives in `.env` at the repo root (the backend also accepts `backend/.env`, which takes priority). Add `GEMINI_API_KEY` to get chat answers. Without it, chat still shows the matching law sections.

Ports: Postgres on **5442** and the web dev server on **5180**, because other local projects use 5432 and 5173.

### Troubleshooting

- **"Docker isn't responding"**: open Docker Desktop and wait for *Engine running*. If it's open but stuck, quit it, run `pkill -f com.docker`, and open it again.
- **"Port 8000 (or 5180) is already in use"**: an older server is still running. `make dev` prints its PID; stop it with `kill <PID>`.
- **`/api/...` returns 503 "Database unavailable"**: the database isn't running. Run `make db`.
- **Pages load but show no laws**: the database is empty. Run `make data`.
- **Quiz says no flashcards**: generate them (see [Flashcards](#flashcards)); this needs `GEMINI_API_KEY`.

<details>
<summary>Manual steps (what the Makefile runs)</summary>

```bash
cp .env.example .env
docker compose up -d db                    # PostgreSQL 17 + pgvector, host port 5442

cd backend
uv sync --extra embed --extra llm          # bge-m3 (PyTorch) and Gemini client
uv run python -m scripts.ingest_parquet download   # about 790 MB into backend/data/raw/ (cached)
uv run python -m scripts.ingest_parquet audit      # parser check, exit 1 on CHECK
uv run python -m scripts.ingest_parquet load       # laws + provisions (re-runnable)
uv run python -m scripts.ingest_parquet embed      # bge-m3 vectors, about 15 min on a Mac (re-runnable)
uv run uvicorn app.main:app --reload --port 8000

cd ../frontend
npm install
npm run dev                                # http://localhost:5180, proxies /api to :8000
```

</details>

## Tests

| Layer | Command | What it covers |
| --- | --- | --- |
| Backend unit + API | `cd backend && uv run pytest` | Parsers, flashcard validation, every endpoint, retrieval, 503 when the database is down. Database tests skip themselves when no database is reachable |
| Frontend | `cd frontend && npm run build` | Typecheck and production build |
| End to end | `make e2e` (`cd frontend && npm run e2e`) | Real browser against the real backend and data: home, laws list and filter, deep links, Cmd+K and the Search button, chat with cited sources (including a follow-up question), quiz, API error codes |

The e2e suite starts the backend and frontend itself, or reuses them if `make dev` is already running. A failed test keeps a trace: `npx playwright show-trace frontend/test-results/<test>/trace.zip`.

CI (GitHub Actions, `.github/workflows/ci.yml`) runs the backend tests and the frontend build on every push to `main` and every pull request. The e2e suite isn't in CI because it needs the 790 MB corpus and about 15 minutes of embedding.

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

- The Family Code is not in the seed corpus.
- Plain-English per-section summaries exist for only the first few sections of each Republic Act. Each Act has a law-level summary.

## Status

| Area | State |
| --- | --- |
| Phase 1: infrastructure, migrations, ETL (10 seed statutes, audit clean) | Done |
| Phase 1: embeddings (bge-m3, 1024 dims) | Done (3,832 of 3,832 provisions) |
| Phase 2: laws, provisions, Cmd+K search, hybrid retrieval, chat SSE | Built; chat generation needs `GEMINI_API_KEY` |
| Phase 2: flashcard endpoints | Built and tested with an empty table |
| Phase 2: flashcard generation | Written; not run (needs `GEMINI_API_KEY`) |
| Phase 3: handbook reader, scrollspy TOC, citation drawer, Cmd+K | Built |
| Phase 4: chat UI, quiz UI (flip cards, keyboard, persisted session), PWA caching | Built; quiz needs generated cards |
| Tooling: `make setup` / `make dev`, Playwright e2e (8 tests), GitHub Actions CI | Done |
