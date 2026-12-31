"""Independent reference implementation of DF-QuAD (BR-12 to BR-16) for test expectations.

Usage:
  python compute_expected.py <scenario.json>        print expected values (table)
  python compute_expected.py <scenario.json> --json print expected values as JSON
  python compute_expected.py --self-test            check the hand-computed examples of the requirements

This file is deliberately written separately from app/domain/dfquad.py and must never import it.
Aggregation uses the closed form 1 - prod(1 - v), which equals the recursive definition of BR-12.
Standard library only.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

TOL = 1e-9


def aggregate(values: list[float]) -> float:
    """BR-12 probabilistic sum; F(empty) = 0."""
    rest = 1.0
    for v in values:
        rest *= 1.0 - v
    return 1.0 - rest


def combine(v0: float, attackers: list[float], supporters: list[float]) -> float:
    """BR-13."""
    va, vs = aggregate(attackers), aggregate(supporters)
    if va >= vs:
        return v0 - v0 * (va - vs)
    return v0 + (1.0 - v0) * (vs - va)


def winner(claim_strength: float) -> str:
    """BR-15."""
    if claim_strength > 0.5 + TOL:
        return "PRO"
    if claim_strength < 0.5 - TOL:
        return "CON"
    return "TIE"


def evaluate(data: dict) -> dict:
    """Strength of every node (BR-14), impact of every argument (REQ-CALC-11), winner (BR-15)."""
    claim_id = data["claim"]["id"]
    weight = {claim_id: 0.5}  # BR-11
    target: dict[int, int] = {}
    relation: dict[int, str] = {}
    children: dict[int, list[int]] = {claim_id: []}
    for a in data.get("arguments", []):
        weight[a["id"]] = float(a["weight"])
        target[a["id"]] = a["target"]
        relation[a["id"]] = a["relation"]
        children.setdefault(a["id"], [])
    for aid in sorted(target):
        children.setdefault(target[aid], []).append(aid)

    strength: dict[int, float] = {}
    stack = [(claim_id, False)]  # explicit stack: deep chains must not hit the recursion limit
    while stack:
        node, done = stack.pop()
        if done:
            kids = children[node]
            att = [strength[k] for k in kids if relation[k] == "ATTACK"]
            sup = [strength[k] for k in kids if relation[k] == "SUPPORT"]
            strength[node] = min(1.0, max(0.0, combine(weight[node], att, sup)))
        else:
            stack.append((node, True))
            stack.extend((k, False) for k in children[node])

    impact: dict[int, float] = {}
    for aid, parent in target.items():
        others = [k for k in children[parent] if k != aid]
        att = [strength[k] for k in others if relation[k] == "ATTACK"]
        sup = [strength[k] for k in others if relation[k] == "SUPPORT"]
        impact[aid] = strength[parent] - min(1.0, max(0.0, combine(weight[parent], att, sup)))

    return {
        "claim_id": claim_id,
        "claim_strength": strength[claim_id],
        "winner": winner(strength[claim_id]),
        "strengths": strength,
        "impacts": impact,
        "weights": weight,
    }


def check_hand_values(data: dict, result: dict) -> list[str]:
    """Compare the optional hand-computed 'expected' section with the reference result."""
    exp = data.get("expected") or {}
    problems = []
    if "winner" in exp and exp["winner"] != result["winner"]:
        problems.append(f"winner: hand {exp['winner']}, reference {result['winner']}")
    if "claim_strength" in exp and abs(exp["claim_strength"] - result["claim_strength"]) > TOL:
        problems.append(f"claim_strength: hand {exp['claim_strength']}, reference {result['claim_strength']!r}")
    for key in ("strengths", "impacts"):
        for k, v in (exp.get(key) or {}).items():
            ref = result[key].get(int(k))
            if ref is None or abs(v - ref) > TOL:
                problems.append(f"{key}[{k}]: hand {v}, reference {ref!r}")
    return problems


def _scenario(args: list[tuple[int, str, int, str, float]]) -> dict:
    return {
        "name": "self_test",
        "claim": {"id": 1, "text": "claim"},
        "arguments": [
            {"id": i, "side": s, "target": t, "relation": r, "weight": w} for i, s, t, r, w in args
        ],
    }


def self_test() -> int:
    """Hand-computed examples from dfquad-result/requirements.md (REQ-CALC-1 to 5, 11)."""
    cases: list[tuple[str, float, float]] = [
        ("CALC-1 F({})", aggregate([]), 0.0),
        ("CALC-1 F({0.5})", aggregate([0.5]), 0.5),
        ("CALC-1 F({0.5, 0.5})", aggregate([0.5, 0.5]), 0.75),
        ("CALC-1 F({0.2, 0.5, 0.5})", aggregate([0.2, 0.5, 0.5]), 0.8),
        ("CALC-1 F order", aggregate([0.5, 0.2, 0.5]), 0.8),
        ("CALC-2 0.5; none; none", combine(0.5, [], []), 0.5),
        ("CALC-2 0.5; {0.5}; none", combine(0.5, [0.5], []), 0.25),
        ("CALC-2 0.5; none; {0.5}", combine(0.5, [], [0.5]), 0.75),
        ("CALC-2 0.8; {0.6}; {0.6}", combine(0.8, [0.6], [0.6]), 0.8),
        ("CALC-2 0.5; {0.5, 0.5}; {0.5}", combine(0.5, [0.5, 0.5], [0.5]), 0.375),
        ("CALC-2 0.4; {0.2}; {0.5, 0.5}", combine(0.4, [0.2], [0.5, 0.5]), 0.73),
    ]
    chain = evaluate(_scenario([(2, "PRO", 1, "SUPPORT", 0.6), (3, "CON", 2, "ATTACK", 0.8)]))
    cases += [
        ("CALC-3 chain leaf L", chain["strengths"][3], 0.8),
        ("CALC-3 chain B", chain["strengths"][2], 0.12),
        ("CALC-3 chain claim", chain["claim_strength"], 0.56),
        ("CALC-11 impact of B on claim", chain["impacts"][2], 0.06),
        ("CALC-11 impact of L on B", chain["impacts"][3], -0.48),
    ]
    empty = evaluate(_scenario([]))
    cases.append(("CALC-5 empty debate", empty["claim_strength"], 0.5))
    words = [
        ("CALC-4 0.51", winner(0.51), "PRO"),
        ("CALC-4 0.49", winner(0.49), "CON"),
        ("CALC-4 0.5", winner(0.5), "TIE"),
        ("CALC-4 0.5000000005", winner(0.5000000005), "TIE"),
        ("CALC-5 empty winner", empty["winner"], "TIE"),
        ("CALC-3 chain winner", chain["winner"], "PRO"),
    ]
    deep = _scenario([(i, "PRO", i - 1, "SUPPORT", 0.5) for i in range(2, 1002)])
    try:
        evaluate(deep)
        words.append(("CALC-3 1000-deep chain", "ok", "ok"))
    except RecursionError:
        words.append(("CALC-3 1000-deep chain", "RecursionError", "ok"))

    failed = 0
    for label, got, want in cases:
        ok = abs(got - want) <= TOL
        failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {label}: got {got!r}, expected {want}")
    for label, got, want in words:
        ok = got == want
        failed += not ok
        print(f"{'PASS' if ok else 'FAIL'}  {label}: got {got}, expected {want}")
    total = len(cases) + len(words)
    print(f"\n{total - failed}/{total} passed")
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    if argv[1:] == ["--self-test"]:
        return self_test()
    if len(argv) not in (2, 3) or (len(argv) == 3 and argv[2] != "--json"):
        print(__doc__.strip(), file=sys.stderr)
        return 2
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from validate_scenario import load, validate

    data = load(argv[1])
    errors = validate(data)
    if errors:
        print("scenario is invalid; run validate_scenario.py first", file=sys.stderr)
        return 1
    result = evaluate(data)
    problems = check_hand_values(data, result)

    if len(argv) == 3:
        out = {
            "claim_strength": result["claim_strength"],
            "winner": result["winner"],
            "strengths": {str(k): v for k, v in sorted(result["strengths"].items())},
            "impacts": {str(k): v for k, v in sorted(result["impacts"].items())},
            "hand_value_mismatches": problems,
        }
        print(json.dumps(out, indent=2))
    else:
        args = {a["id"]: a for a in data.get("arguments", [])}
        print(f"Scenario '{data['name']}': winner {result['winner']}, claim strength {result['claim_strength']:.6f}\n")
        print(f"{'node':>6}  {'side':5}  {'relation':8}  {'target':>6}  {'weight':>7}  {'strength':>9}  {'impact':>9}")
        for nid in sorted(result["strengths"]):
            a = args.get(nid)
            imp = result["impacts"].get(nid)
            print(
                f"{nid:>6}  {(a['side'] if a else 'CLAIM'):5}  {(a['relation'] if a else '-'):8}  "
                f"{(a['target'] if a else '-'):>6}  {result['weights'][nid]:>7.3f}  "
                f"{result['strengths'][nid]:>9.6f}  {('-' if imp is None else f'{imp:+.6f}'):>9}"
            )
        if problems:
            print("\nHAND VALUES DIFFER FROM THE REFERENCE:")
            for p in problems:
                print(f"- {p}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
