"""Select the most useful context within a measured token budget."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

__version__ = "0.1.0"


def num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError("expected finite number")
    return float(value)


def integer(value, lo, hi):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"expected integer between {lo} and {hi}")
    return value


def rows(data, key):
    value = data[key]
    if not isinstance(value, list) or any(not isinstance(row, dict) for row in value):
        raise ValueError(f"{key} must be a list of objects")
    return value


def report(ok, summary, details):
    return {"schema_version": 1, "ok": bool(ok), "summary": summary, "details": details}


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _constant(value):
    raise ValueError(f"invalid JSON constant: {value}")


PROJECT = "ContextKnapsackLab"
TAGLINE = "Select the most useful context within a measured token budget."


def _select(candidates, groups, remaining):
    """Exact multiple-choice knapsack with an implicit skip for each group."""
    pools = {}
    for item in sorted(candidates):
        name = item[0]
        group = (True, groups[name]) if name in groups else (False, name)
        pools.setdefault(group, []).append(item)
    cap = min(remaining, sum(max(w for _, w, _ in pool) for pool in pools.values()))
    if len(candidates) * (cap + 1) > 2_000_000:
        raise ValueError("input exceeds exact DP limit")
    dp = {0: (0, ())}
    for pool in pools.values():
        # All variants read the same snapshot. No state can take two from a pool.
        previous = list(dp.items())
        for name, weight, utility in pool:
            for cost, (value, chosen) in previous:
                target = cost + weight
                if target > cap:
                    continue
                score = value + utility
                if target in dp and dp[target][0] > score:
                    continue
                ids = (
                    chosen + (name,)
                    if not chosen or chosen[-1] < name
                    else tuple(sorted((*chosen, name)))
                )
                if target not in dp or score > dp[target][0] or ids < dp[target][1]:
                    dp[target] = (score, ids)
    return min(dp.items(), key=lambda item: (-item[1][0], item[0], item[1][1]))


def analyze(data, base_dir):
    budget = integer(data["budget"], 0, 100000)
    rr = rows(data, "chunks")
    if len(rr) > 200:
        raise ValueError("input exceeds exact DP limit")
    seen = set()
    groups = {}
    locked = {}
    must = []
    optional = []
    for c in rr:
        k = c["id"]
        w = integer(c["tokens"], 1, 100000)
        v = integer(c["value"], 0, 1000000)
        req = c.get("required", False)
        if not isinstance(k, str) or not k or k in seen or not isinstance(req, bool):
            raise ValueError("invalid chunk")
        seen.add(k)
        if "alternative_group" in c:
            group = c["alternative_group"]
            if not isinstance(group, str) or not group.strip():
                raise ValueError("alternative_group must be a nonempty string")
            groups[k] = group
            if req:
                locked.setdefault(group, []).append(k)
        (must if req else optional).append((k, w, v))
    required_cost = sum(w for _, w, _ in must)
    required_value = sum(v for _, _, v in must)
    conflicts = {g: sorted(ids) for g, ids in sorted(locked.items()) if len(ids) > 1}
    if conflicts:
        return report(
            False,
            {"budget": budget, "required_tokens": required_cost},
            {"reason": "conflicting required alternatives", "groups": conflicts},
        )
    if required_cost > budget:
        return report(
            False,
            {"budget": budget, "required_tokens": required_cost},
            {"reason": "required chunks exceed budget"},
        )
    rem = budget - required_cost
    # Required chunks, impossible optional chunks and zero-utility chunks
    # do not create DP states. Positive token costs mean dropping a zero-value
    # chunk strictly improves the secondary minimum-cost objective.
    candidates = [
        (k, w, v) for k, w, v in optional if w <= rem and v > 0 and groups.get(k) not in locked
    ]
    cost, (value, chosen) = _select(candidates, groups, rem)
    ids = sorted([k for k, _, _ in must] + list(chosen))
    result = report(
        True,
        {
            "budget": budget,
            "used_tokens": cost + required_cost,
            "unused_tokens": budget - cost - required_cost,
            "total_value": value + required_value,
        },
        {"selected": ids, "omitted": sorted(seen - set(ids))},
    )

    if groups:
        result["details"]["selected_variants"] = {
            groups[name]: name for name in ids if name in groups
        }
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=TAGLINE)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("input", type=Path, help="UTF-8 JSON input")
    parser.add_argument("--json", action="store_true", help="machine-readable JSON")
    ns = parser.parse_args(argv)
    try:
        data = json.loads(
            ns.input.read_text(encoding="utf-8"),
            object_pairs_hook=_object,
            parse_constant=_constant,
        )
        if not isinstance(data, dict):
            raise ValueError("input must be JSON object")
        result = analyze(data, ns.input.parent)
        rendered = json.dumps(result, ensure_ascii=True, allow_nan=False, indent=2)
    except (ValueError, KeyError, TypeError, OverflowError, OSError, RecursionError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    if ns.json:
        print(rendered)
    else:
        print(f"{PROJECT}  |  {'PASS' if result['ok'] else 'REVIEW'}")
        for key, val in result["summary"].items():
            print(f"  {key:<26} {val}")
        print("  use --json for diagnostic details")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
