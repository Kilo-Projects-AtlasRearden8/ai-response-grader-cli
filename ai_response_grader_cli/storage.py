"""Local storage for grading results."""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional


def slugify(text: str, max_len: int = 60) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:max_len].rstrip("-") or "grade"


def save_grade(
    content: str,
    source: str,
    output_dir: str = "grades",
    filename: Optional[str] = None,
) -> Path:
    """Write a grade report to a timestamped file under output_dir.

    Returns the path to the written file.
    """
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)

    if filename is None:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        filename = f"{stamp}-{slugify(source)}.md"
    path = directory / filename

    header = f"---\nsource: {source}\ncreated-at: {datetime.now(timezone.utc).isoformat()}\n---\n\n"
    path.write_text(header + content + "\n", encoding="utf-8")
    return path


def list_grades(output_dir: str = "grades") -> list[Path]:
    directory = Path(output_dir)
    if not directory.exists():
        return []
    return sorted(directory.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)
