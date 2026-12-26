from pathlib import Path

BASE = Path(__file__).parent
EXT = {".jpg", ".jpeg", ".png"}
IMAGES = sorted(p for p in (BASE / "IMAGES").iterdir() if p.suffix.lower() in EXT)