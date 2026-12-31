"""Export every Mermaid and PlantUML diagram from the steering and spec files to docs/diagrams/.

The Markdown files are the source. This script rewrites docs/diagrams/ so the editable copies
(.mmd, .puml) always match them. Run from the repository root:

    python scripts/export_diagrams.py
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCES = sorted((ROOT / ".kiro" / "steering").glob("*.md")) + sorted((ROOT / ".kiro" / "specs").rglob("*.md"))
OUT = ROOT / "docs" / "diagrams"
EXT = {"mermaid": ".mmd", "plantuml": ".puml"}
BLOCK = re.compile(r"^```(mermaid|plantuml)\n(.*?)^```", re.M | re.S)
HEADING = re.compile(r"^#{1,6}\s+(.*)$", re.M)


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:50] or "diagram"


def source_name(path: Path) -> str:
    rel = path.relative_to(ROOT / ".kiro")
    return slug("-".join(rel.with_suffix("").parts))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.iterdir():
        if old.suffix in EXT.values():
            old.unlink()
    count = 0
    for src in SOURCES:
        text = src.read_text(encoding="utf-8")
        for n, match in enumerate(BLOCK.finditer(text), start=1):
            headings = HEADING.findall(text[: match.start()])
            title = slug(headings[-1]) if headings else "diagram"
            name = f"{source_name(src)}-{n:02d}-{title}{EXT[match.group(1)]}"
            (OUT / name).write_text(match.group(2), encoding="utf-8")
            count += 1
    print(f"exported {count} diagrams to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
