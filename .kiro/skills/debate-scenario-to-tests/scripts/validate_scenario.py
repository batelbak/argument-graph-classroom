"""Validate a DebateBoard scenario file against the domain rules.

Usage: python validate_scenario.py <scenario.json>
Exit code 0 when valid, 1 when invalid (errors are printed), 2 on usage errors.
Standard library only.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

SIDES = {"PRO", "CON"}
RELATIONS = {"SUPPORT", "ATTACK"}
MAX_ARGUMENTS = 200  # A-14
MAX_TEXT = 500  # BR-9
NAME_RE = re.compile(r"^[a-z][a-z0-9_]{0,49}$")
REQ_RE = re.compile(r"^REQ-[A-Z]+-\d+$")


def load(path: str | Path) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def allowed_relation(author_side: str, target_side: str | None) -> str:
    """BR-20: the single relation allowed for an author side and a target (None = central claim)."""
    if target_side is None:
        return "SUPPORT" if author_side == "PRO" else "ATTACK"
    return "SUPPORT" if author_side == target_side else "ATTACK"


def _member(value: object, allowed: set[str]) -> bool:
    """True if value is one of the allowed strings. Other types (lists, numbers) are invalid, not an error."""
    return isinstance(value, str) and value in allowed


def _is_weight(value: object) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and 0 <= value <= 1
    )


def _check_text(where: str, value: object, errors: list[str], required: bool) -> None:
    if value is None:
        if required:
            errors.append(f"{where}: text is required")
        return
    if not isinstance(value, str) or not (1 <= len(value.strip()) <= MAX_TEXT):
        errors.append(f"{where}: text must be 1 to {MAX_TEXT} characters after trimming (BR-9)")


def validate(data: dict) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["scenario must be a JSON object"]

    name = data.get("name")
    if not isinstance(name, str) or not NAME_RE.match(name):
        errors.append("name: must be snake_case, start with a letter, at most 50 characters")

    reqs = data.get("requirements", [])
    if not isinstance(reqs, list) or not all(isinstance(r, str) and REQ_RE.match(r) for r in reqs):
        errors.append("requirements: must be a list of IDs like REQ-CALC-3")

    claim = data.get("claim")
    if not isinstance(claim, dict) or not isinstance(claim.get("id"), int) or isinstance(claim.get("id"), bool):
        return errors + ["claim: must be an object with an integer id"]
    claim_id = claim["id"]
    _check_text("claim", claim.get("text"), errors, required=True)

    args = data.get("arguments", [])
    if not isinstance(args, list):
        return errors + ["arguments: must be a list"]
    if len(args) > MAX_ARGUMENTS:
        errors.append(f"arguments: at most {MAX_ARGUMENTS} arguments per debate (A-14), found {len(args)}")

    by_id: dict[int, dict] = {}
    for i, arg in enumerate(args):
        where = f"arguments[{i}]"
        if not isinstance(arg, dict):
            errors.append(f"{where}: must be an object")
            continue
        aid = arg.get("id")
        if not isinstance(aid, int) or isinstance(aid, bool):
            errors.append(f"{where}: id must be an integer")
            continue
        where = f"argument {aid}"
        if aid == claim_id or aid in by_id:
            errors.append(f"{where}: id is not unique")
            continue
        by_id[aid] = arg
        if not _member(arg.get("side"), SIDES):
            errors.append(f"{where}: side must be PRO or CON")
        if not _member(arg.get("relation"), RELATIONS):
            errors.append(f"{where}: relation must be SUPPORT or ATTACK")
        if not _is_weight(arg.get("weight")):
            errors.append(f"{where}: weight must be a finite number in [0, 1] (BR-10)")
        _check_text(where, arg.get("text"), errors, required=False)

    node_ids = set(by_id) | {claim_id}
    for aid, arg in by_id.items():
        where = f"argument {aid}"
        target = arg.get("target")
        if not isinstance(target, int) or isinstance(target, bool):
            errors.append(f"{where}: target must be an integer id (BR-7)")
            continue
        if target == aid:
            errors.append(f"{where}: targets itself (BR-7)")
            continue
        if target not in node_ids:
            errors.append(f"{where}: target {target!r} does not exist (BR-7)")
            continue
        if _member(arg.get("side"), SIDES) and _member(arg.get("relation"), RELATIONS):
            target_side = None if target == claim_id else by_id[target].get("side")
            if target_side is None or _member(target_side, SIDES):
                expected = allowed_relation(arg["side"], target_side)
                if arg["relation"] != expected:
                    target_name = "the central claim" if target_side is None else f"a {target_side} argument"
                    errors.append(
                        f"{where}: a {arg['side']} argument may only {expected} {target_name}, not {arg['relation']} (BR-20)"
                    )

    # BR-7: every argument must reach the claim without a cycle.
    reaches_claim: set[int] = {claim_id}
    for start in by_id:
        path: list[int] = []
        seen: set[int] = set()
        node = start
        while node not in reaches_claim:
            if node in seen:
                errors.append(f"argument {start}: target chain contains a cycle (BR-7)")
                break
            next_node = by_id[node].get("target") if node in by_id else None
            if not isinstance(next_node, int) or isinstance(next_node, bool) or next_node not in node_ids:
                break  # invalid or missing target already reported
            seen.add(node)
            path.append(node)
            node = next_node
        else:
            reaches_claim.update(path)

    expected = data.get("expected")
    if expected is not None:
        if not isinstance(expected, dict):
            errors.append("expected: must be an object")
        else:
            if "winner" in expected and not _member(expected["winner"], {"PRO", "CON", "TIE"}):
                errors.append("expected.winner: must be PRO, CON or TIE")
            if "claim_strength" in expected and not _is_weight(expected["claim_strength"]):
                errors.append("expected.claim_strength: must be a number in [0, 1]")
            for key in ("strengths", "impacts"):
                values = expected.get(key, {})
                if not isinstance(values, dict):
                    errors.append(f"expected.{key}: must be an object keyed by node id")
                    continue
                for k, v in values.items():
                    if not k.isdigit() or int(k) not in node_ids:
                        errors.append(f"expected.{key}: unknown node id {k!r}")
                    elif not isinstance(v, (int, float)) or isinstance(v, bool):
                        errors.append(f"expected.{key}[{k}]: must be a number")
    return errors


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    try:
        data = load(argv[1])
    except (OSError, json.JSONDecodeError) as exc:
        print(f"cannot read scenario: {exc}", file=sys.stderr)
        return 1
    errors = validate(data)
    if errors:
        print(f"INVALID: {len(errors)} problem(s)")
        for e in errors:
            print(f"- {e}")
        return 1
    print(f"VALID: scenario '{data['name']}' with {len(data.get('arguments', []))} argument(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
