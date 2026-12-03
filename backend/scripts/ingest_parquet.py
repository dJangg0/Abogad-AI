"""BetterGov.PH ETL: download, parse, audit, and load the MVP seed corpus.

    uv run python -m scripts.ingest_parquet download   # fetch raw sources into backend/data/raw/
    uv run python -m scripts.ingest_parquet parse      # parse the seed corpus and print counts
    uv run python -m scripts.ingest_parquet audit      # check nothing was silently dropped
    uv run python -m scripts.ingest_parquet load       # write laws and provisions (re-runnable)
    uv run python -m scripts.ingest_parquet embed      # bge-m3 embeddings (needs the `embed` extra)
"""

from __future__ import annotations

import argparse
import os
import sys

from scripts.pipeline.catalog import MVP_LAWS, LawSpec

DEFAULT_DATABASE_URL = "postgresql://postgres:postgres@localhost:5442/abogad_ai"


def _database_url(arg: str | None) -> str:
    url = arg or os.environ.get("DATABASE_URL", DEFAULT_DATABASE_URL)
    # The app uses the asyncpg driver; the ETL uses psycopg. Same server, different driver name.
    return url.replace("postgresql+asyncpg://", "postgresql://")


def _select(only: str | None) -> tuple[LawSpec, ...]:
    if not only:
        return MVP_LAWS
    wanted = {s.strip() for s in only.split(",") if s.strip()}
    chosen = tuple(spec for spec in MVP_LAWS if spec.slug in wanted)
    unknown = wanted - {spec.slug for spec in chosen}
    if unknown:
        raise SystemExit(f"Unknown slug(s): {', '.join(sorted(unknown))}")
    return chosen


def cmd_download(_: argparse.Namespace) -> int:
    from scripts.pipeline.sources import download_all

    for name, path in download_all().items():
        print(f"{name}: {path} ({path.stat().st_size / 1e6:.1f} MB)")
    return 0


def cmd_parse(args: argparse.Namespace) -> int:
    from scripts.pipeline.ingest import build_corpus

    corpus = build_corpus(_select(args.only))
    print(f"{'slug':<12} {'provisions':>10} {'with summary':>13}  title")
    for record in corpus:
        print(f"{record.spec.slug:<12} {len(record.provisions):>10} {record.summarized_count:>13}  {record.spec.title}")
    return 0


def cmd_audit(args: argparse.Namespace) -> int:
    from scripts.pipeline.audit import audit_law
    from scripts.pipeline.sources import read_consolidated, read_law_text, read_repacts

    specs = _select(args.only)
    repacts = read_repacts({s.basename for s in specs if s.source == "repacts" and s.basename})
    consolidated = read_consolidated({s.basename for s in specs if s.source == "consolidated" and s.basename})
    exit_code = 0
    for spec in specs:
        result = audit_law(read_law_text(spec, repacts, consolidated))
        ok = not (result.missing or result.stray)
        print(
            f"[{'OK' if ok else 'CHECK'}] {spec.slug}: {result.raw_markers} raw markers, "
            f"{result.parsed} parsed, {result.stray} stray"
        )
        if not ok:
            exit_code = 1
        if result.missing:
            print(f"       not parsed: {', '.join(result.missing[:25])}")
    return exit_code


def cmd_load(args: argparse.Namespace) -> int:
    import psycopg

    from scripts.pipeline.ingest import build_corpus
    from scripts.pipeline.load import write_law

    corpus = build_corpus(_select(args.only))
    with psycopg.connect(_database_url(args.database_url)) as conn:
        for record in corpus:
            count = write_law(conn, record)
            print(f"loaded {record.spec.slug}: {count} provisions")
    return 0


def cmd_embed(args: argparse.Namespace) -> int:
    from scripts.pipeline.embed import run

    run(_database_url(args.database_url), batch_size=args.batch_size, limit=args.limit)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ingest_parquet", description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("download", help="fetch raw sources").set_defaults(func=cmd_download)

    for name, func, help_text in [
        ("parse", cmd_parse, "parse and report counts"),
        ("audit", cmd_audit, "check for unparsed provisions"),
        ("load", cmd_load, "write to the database"),
    ]:
        p = sub.add_parser(name, help=help_text)
        p.add_argument("--only", help="comma-separated slugs, e.g. ra-10173,rpc")
        if name == "load":
            p.add_argument("--database-url", help="defaults to DATABASE_URL")
        p.set_defaults(func=func)

    embed = sub.add_parser("embed", help="compute missing embeddings")
    embed.add_argument("--batch-size", type=int, default=16)
    embed.add_argument("--limit", type=int, help="embed only the first N pending provisions")
    embed.add_argument("--database-url", help="defaults to DATABASE_URL")
    embed.set_defaults(func=cmd_embed)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
