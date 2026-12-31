"""Generate a pytest file for a DebateBoard scenario.

Usage: python render_tests.py <scenario.json> [--out tests/unit/test_scenario_<name>.py] [--force]

Writes only under tests/ of the current directory (the repository root).
Refuses to overwrite an existing file unless --force is given. Standard library only.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from compute_expected import check_hand_values, evaluate  # noqa: E402
from validate_scenario import load, validate  # noqa: E402

TEMPLATE = HERE.parent / "assets" / "test_unit.py.tmpl"


def render(data: dict, source: str) -> str:
    result = evaluate(data)
    claim_id = data["claim"]["id"]
    nodes = [f"    EngineNode(id={claim_id}, base_weight=0.5, target_id=None, relation=None),"]
    for a in sorted(data.get("arguments", []), key=lambda a: a["id"]):
        nodes.append(
            f"    EngineNode(id={a['id']}, base_weight={float(a['weight'])!r}, "
            f"target_id={a['target']}, relation=Relation.{a['relation']}),"
        )
    strengths = [f"    {k}: {v!r}," for k, v in sorted(result["strengths"].items())]
    impacts = [f"    {k}: {v!r}," for k, v in sorted(result["impacts"].items())]
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(
        name=data["name"],
        source=source,
        requirements=", ".join(data.get("requirements", [])) or "none listed",
        claim_id=claim_id,
        nodes="\n".join(nodes),
        strengths="\n".join(strengths),
        impacts="\n".join(impacts) if impacts else "",
        claim=repr(result["claim_strength"]),
        winner=result["winner"],
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate DF-QuAD tests from a scenario.")
    parser.add_argument("scenario")
    parser.add_argument("--out")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    data = load(args.scenario)
    errors = validate(data)
    if errors:
        print("scenario is invalid:", *errors, sep="\n- ", file=sys.stderr)
        return 1
    problems = check_hand_values(data, evaluate(data))
    if problems:
        print("hand values differ from the reference; fix the scenario first:", *problems, sep="\n- ", file=sys.stderr)
        return 1

    out = Path(args.out or f"tests/unit/test_scenario_{data['name']}.py")
    tests_root = (Path.cwd() / "tests").resolve()
    if tests_root not in out.resolve().parents:
        print(f"refusing to write outside {tests_root}", file=sys.stderr)
        return 1
    if out.exists() and not args.force:
        print(f"{out} exists; use --force to regenerate", file=sys.stderr)
        return 1

    source = Path(args.scenario).as_posix()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(data, source), encoding="utf-8")
    print(f"wrote {out.as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
