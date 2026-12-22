"""Maintainer check for sibling clones. Scanning and naming do not need them."""
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
for filename in ("eventnaming.py", "naming.json"):
    source = root.parent / "tour-EventNaming" / filename
    if source.read_bytes() != (root / "caseqr" / "eventnaming" / filename).read_bytes():
        raise SystemExit(f"EventNaming snapshot differs: {filename}")
source = root.parent / "tour-EventColoring" / "colour" / "department.md"
palette = source.read_text(encoding="utf-8").split("```json", 1)[1].split("```", 1)[0]
if json.loads(palette) != json.loads((root / "caseqr" / "department-sets.json").read_text(encoding="utf-8")):
    raise SystemExit("EventColoring palette differs")
print("EventNaming and EventColoring snapshots match the sibling clones.")
