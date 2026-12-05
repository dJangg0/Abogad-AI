"""Download and read the raw law sources.

Files are cached in data/raw/ (gitignored). Downloads are skipped when the file
already exists, so re-running the pipeline does not fetch 750 MB again.
"""

from __future__ import annotations

import shutil
import urllib.request
from pathlib import Path

import pyarrow.parquet as pq

from scripts.pipeline.catalog import CONSTITUTION_URL, LawSpec

RAW_DIR = Path(__file__).resolve().parents[2] / "data" / "raw"

HF_BASE = "https://huggingface.co/datasets/bettergovph/gov-library/resolve/main"
REPACTS_FILE = "repacts_with_summary.parquet"
CONSOLIDATED_FILE = "consolidated.parquet"

# A neutral user agent. Do not add personal details here.
USER_AGENT = "philippine-laws-pipeline/0.1"


def _download(url: str, dest: Path) -> Path:
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=300) as response, tmp.open("wb") as out:
        shutil.copyfileobj(response, out, length=1024 * 1024)
    tmp.rename(dest)
    return dest


def download_all() -> dict[str, Path]:
    """Fetch every raw file the MVP corpus needs."""
    return {
        "repacts": _download(f"{HF_BASE}/{REPACTS_FILE}", RAW_DIR / REPACTS_FILE),
        "consolidated": _download(f"{HF_BASE}/{CONSOLIDATED_FILE}", RAW_DIR / CONSOLIDATED_FILE),
        "constitution_html": _download(CONSTITUTION_URL, RAW_DIR / "cons1987_lawphil.html"),
    }


def read_repacts(basenames: set[str]) -> dict[str, dict]:
    """Return {basename: row} for Republic Acts, including their summaries."""
    path = RAW_DIR / REPACTS_FILE
    columns = [
        "basename",
        "title",
        "content",
        "summary",
        "sections",
        "date_enacted",
        "summary_status",
    ]
    table = pq.read_table(
        path,
        columns=columns,
        filters=[("basename", "in", sorted(basenames))],
    )
    return {row["basename"]: row for row in table.to_pylist()}


def read_consolidated(basenames: set[str]) -> dict[str, dict]:
    """Return {basename: row} from the consolidated dataset (all document types)."""
    path = RAW_DIR / CONSOLIDATED_FILE
    table = pq.read_table(
        path,
        columns=["id", "source", "basename", "title", "content"],
        filters=[("basename", "in", sorted(basenames))],
    )
    rows = table.to_pylist()
    return {row["basename"]: row for row in rows}


def read_constitution_text() -> str:
    """Return the lawphil Constitution as plain text."""
    from scripts.pipeline.html_text import html_to_text

    page = (RAW_DIR / "cons1987_lawphil.html").read_bytes().decode("utf-8", errors="replace")
    return html_to_text(page)


def read_law_text(spec: LawSpec, repacts: dict[str, dict], consolidated: dict[str, dict]) -> str:
    """Return the raw text for one catalog entry. Raises KeyError if the source lacks it."""
    if spec.source == "lawphil":
        return read_constitution_text()
    if spec.source == "repacts":
        return repacts[spec.basename]["content"]
    if spec.source == "consolidated":
        return consolidated[spec.basename]["content"]
    raise ValueError(f"Unknown source {spec.source!r} for {spec.slug}")
