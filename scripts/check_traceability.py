"""Traceability check (REQ-NFR-19, REQ-NFR-31, non-functional/design.md section 4).

    uv run python scripts/check_traceability.py           report only, exit 1 on problems
    uv run python scripts/check_traceability.py --write   also fill the Tests column of docs/traceability.md

Test names map to requirements: test_req_calc_9_and_14_x covers REQ-CALC-9 and REQ-CALC-14.
"""

import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MATRIX = ROOT / "docs" / "traceability.md"
HEADING = re.compile(r"^#### (REQ-[A-Z]+-\d+) .*\((Must|Should)\)")
TEST = re.compile(r"def (test_req_([a-z]+)_(\d+(?:_and_\d+)*)\w*)\(")


def requirements() -> dict[str, str]:
    found = {}
    for path in sorted((ROOT / ".kiro" / "specs").glob("*/requirements.md")):
        for line in path.read_text(encoding="utf-8").splitlines():
            m = HEADING.match(line)
            if m:
                found[m.group(1)] = m.group(2)
    return found


def tests() -> dict[str, list[str]]:
    covered: dict[str, list[str]] = defaultdict(list)
    for path in sorted((ROOT / "tests").rglob("test_*.py")):
        for m in TEST.finditer(path.read_text(encoding="utf-8")):
            for n in m.group(3).split("_and_"):
                covered[f"REQ-{m.group(2).upper()}-{n}"].append(f"{path.stem}::{m.group(1)}")
    return covered


def main(write: bool) -> int:
    reqs, covered = requirements(), tests()
    lines = MATRIX.read_text(encoding="utf-8").splitlines()
    rows = {}
    for i, line in enumerate(lines):
        if line.startswith("| REQ-"):
            rows[line.split("|")[1].strip()] = i
    problems = [f"{r}: no row in docs/traceability.md" for r in reqs if r not in rows]
    problems += [f"{r}: row without a requirement" for r in rows if r not in reqs]
    untested_must = [r for r, p in reqs.items() if p == "Must" and r not in covered]
    unknown = [r for r in covered if r not in reqs]
    if write:
        for req, i in rows.items():
            cells = lines[i].split("|")
            names = sorted({t.split("::")[0] for t in covered.get(req, [])})
            cells[-2] = " " + ", ".join(f"`{n}`" for n in names) + " " if names else " "
            lines[i] = "|".join(cells)
        MATRIX.write_text("\n".join(lines) + "\n", encoding="utf-8")
    total = len(reqs)
    tested = sum(1 for r in reqs if r in covered)
    print(
        f"requirements: {total}, with at least one test: {tested}, Must without a test: {len(untested_must)}"
    )
    for r in untested_must:
        print(f"  Must without a test: {r}")
    for r in unknown:
        print(f"  test names an unknown requirement: {r}")
    for p in problems:
        print(f"  {p}")
    return 1 if problems or unknown else 0


if __name__ == "__main__":
    sys.exit(main("--write" in sys.argv))
