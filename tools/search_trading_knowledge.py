"""Search locally integrated YouTube transcripts and trading research notes."""
from __future__ import annotations

import argparse
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from agent.source_knowledge import search_sources


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", help="Words to search for in supplied source material")
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()
    results = search_sources(args.query, args.limit)
    if not results:
        print("No matching source passages found.")
        return 1
    for number, item in enumerate(results, 1):
        print(f"\n[{number}] {item['source_type']} | {item.get('video_id') or 'no video id'}")
        print(item["source_path"])
        if item.get("youtube_url"):
            print(item["youtube_url"])
        print(item["snippet"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
