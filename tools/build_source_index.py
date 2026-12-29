"""Build an index of supplied transcripts, research cards and handbook chapters."""
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from agent.source_knowledge import build_source_index

if __name__ == "__main__":
    records = build_source_index()
    transcripts = sum(item["source_type"] == "transcript" for item in records)
    cards = sum(item["source_type"] == "video_research_card" for item in records)
    print(f"Indexed {len(records)} source documents ({transcripts} transcripts, {cards} video cards).")
