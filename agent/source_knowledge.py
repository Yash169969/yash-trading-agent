"""Searchable index for supplied YouTube transcripts and trading research cards.

This module retrieves source material; it does not train a model or turn text into
executable strategies. Strategy implementation and validation remain separate steps.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SOURCE_ROOT = PROJECT_ROOT / "knowledge" / "source_material"
INDEX_PATH = PROJECT_ROOT / "knowledge" / "source_material_index.json"


def _video_id(path: Path) -> str | None:
    stem = path.stem
    # Transcript and research-card filenames are prefixed by an optional sequence number.
    match = re.search(r"(?:^|_)([A-Za-z0-9_-]{11})$", stem)
    return match.group(1) if match else (stem if re.fullmatch(r"[A-Za-z0-9_-]{11}", stem) else None)


def build_source_index() -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    if not SOURCE_ROOT.exists():
        return records

    for path in sorted(SOURCE_ROOT.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".txt", ".md"}:
            continue
        if path.name.lower() == "readme.md":
            continue
        rel = path.relative_to(PROJECT_ROOT).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        source_type = "research_card_or_handbook"
        if "/01_transcripts_10/" in f"/{rel}" or "/03_transcripts_19/" in f"/{rel}":
            source_type = "transcript"
        if "02_40_Video_Research_Cards" in rel:
            source_type = "video_research_card"
        elif "01_Master_Handbook" in rel:
            source_type = "handbook_chapter"
        records.append({
            "source_path": rel,
            "source_type": source_type,
            "video_id": _video_id(path),
            "youtube_url": f"https://www.youtube.com/watch?v={_video_id(path)}" if _video_id(path) else None,
            "characters": len(text),
            "word_count": len(text.split()),
        })

    INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    INDEX_PATH.write_text(json.dumps({
        "schema_version": 1,
        "source_count": len(records),
        "transcript_count": sum(r["source_type"] == "transcript" for r in records),
        "video_card_count": sum(r["source_type"] == "video_research_card" for r in records),
        "records": records,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    return records


def load_source_index(rebuild_if_missing: bool = True) -> list[dict[str, Any]]:
    if not INDEX_PATH.exists():
        if not rebuild_if_missing:
            return []
        return build_source_index()
    payload = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    return payload.get("records", [])


def search_sources(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Return source passages containing every query term (case-insensitive)."""
    terms = [term for term in re.findall(r"\w+", query.casefold()) if term]
    if not terms:
        return []
    hits: list[dict[str, Any]] = []
    for record in load_source_index():
        path = PROJECT_ROOT / record["source_path"]
        if not path.exists():
            continue
        content = path.read_text(encoding="utf-8", errors="replace")
        folded = content.casefold()
        if all(term in folded for term in terms):
            positions = [folded.find(term) for term in terms]
            pos = min(p for p in positions if p >= 0)
            start, end = max(0, pos - 240), min(len(content), pos + 600)
            hits.append({
                **record,
                "snippet": " ".join(content[start:end].split()),
            })
            if len(hits) >= max(1, limit):
                break
    return hits
