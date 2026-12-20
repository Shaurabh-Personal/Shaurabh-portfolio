"""Assess supplied evidence. Only an unconditional GO returns success."""
import argparse
import json
import math
import operator
from pathlib import Path

DEFAULT = Path(__file__).with_name("criteria.json")
OPS = {">=": operator.ge, "<=": operator.le, "==": operator.eq}


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def assess(release, policy):
    if not isinstance(release, dict) or type(release.get("includes_ai_feature")) is not bool:
        raise ValueError("Explicit boolean includes_ai_feature required")
    metrics = release.get("metrics")
    if not isinstance(metrics, dict) or not isinstance(policy, dict):
        raise ValueError("Expected metrics and policy objects")
    threshold, rules = policy.get("go_threshold"), policy.get("rules")
    if not number(threshold) or not 0 < threshold <= 100 or not isinstance(rules, dict):
        raise ValueError("Invalid policy")
    required = set(json.loads(DEFAULT.read_text())["rules"])
    if not required <= rules.keys():
        raise ValueError("Policy omits a baseline rule")
    earned = total = 0
    missing, blockers, warnings = [], [], []
    for key, rule in rules.items():
        if not isinstance(rule, dict):
            raise ValueError(key)
        ai, blocker = rule.get("ai_only", False), rule.get("blocker", False)
        if type(ai) is not bool or type(blocker) is not bool:
            raise ValueError(key)
        if ai and not release["includes_ai_feature"]:
            continue
        weight, op, target = rule.get("weight"), rule.get("op"), rule.get("target")
        if not number(weight) or weight <= 0 or op not in OPS:
            raise ValueError(key)
        value = metrics.get(key)
        if type(target) is bool and op == "==":
            valid = type(value) is bool
        elif number(target):
            valid = number(value) and value >= 0
            if key.endswith("_pct"):
                valid = valid and value <= 100
            if key.endswith(("_defects", "_findings")):
                valid = valid and type(value) is int
        else:
            raise ValueError(key)
        total += weight
        if not valid:
            missing.append(key)
        elif OPS[op](value, target):
            earned += weight
        else:
            (blockers if blocker else warnings).append(
                f"{key}: {value} (required {op} {target})")
    if not total:
        raise ValueError("No applicable criteria")
    score = 100 * earned / total
    if missing:
        decision = "INSUFFICIENT EVIDENCE"
    elif blockers or score < threshold:
        decision = "NO-GO"
    elif warnings:
        decision = "PENDING APPROVAL"
    else:
        decision = "GO"
    return dict(decision=decision, score=round(score, 2), threshold=threshold,
                missing_or_invalid=missing, blockers=blockers, warnings=warnings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path)
    parser.add_argument("--criteria", type=Path, default=DEFAULT)
    args = parser.parse_args()
    try:
        report = assess(json.loads(args.release.read_text()), json.loads(args.criteria.read_text()))
    except (OSError, ValueError, TypeError, OverflowError, KeyError) as exc:
        print(json.dumps(dict(decision="INSUFFICIENT EVIDENCE", error=str(exc))))
        return 2
    print(json.dumps(report, indent=2))
    return {"GO": 0, "NO-GO": 1, "PENDING APPROVAL": 1, "INSUFFICIENT EVIDENCE": 2}[report["decision"]]


if __name__ == "__main__":
    raise SystemExit(main())
