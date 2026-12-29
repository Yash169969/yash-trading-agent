import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
KNOWLEDGE_DIR = PROJECT_ROOT / "knowledge"


def load_knowledge():
    """Load and parse all JSON knowledge files; fail clearly on malformed JSON."""
    loaded = {}
    if not KNOWLEDGE_DIR.exists():
        return loaded
    for path in sorted(KNOWLEDGE_DIR.glob("*.json")):
        with path.open("r", encoding="utf-8") as handle:
            loaded[path.stem] = json.load(handle)
    return loaded
