#!/usr/bin/env python3
"""Scope creep detector.

Compares two versions of a requirements document and reports what was added,
removed and reworded, how much the scope churned, and which new items look
expensive. Produces a draft change-request log so changes go through change
control instead of slipping in quietly.

Usage:
    python scope_creep.py sample-data/requirements_v1.md sample-data/requirements_v2.md
    python scope_creep.py v1.md v2.md --log change_requests.csv

Requirements are lines that start with an ID like "REQ-012:" or a bullet ("- ").
Lines with IDs are matched by ID; bullets without IDs are matched by text similarity.
Standard library only.
"""
import argparse
import csv
import difflib
import re

ID_RE = re.compile(r"^\s*(?:[-*]\s*)?([A-Z]{2,6}-\d+)\s*[:.-]\s*(.+)$")
BULLET_RE = re.compile(r"^\s*[-*]\s+(.+)$")
# Words that usually signal extra effort, integration or non-functional load.
RISK_WORDS = ["all", "every", "real-time", "realtime", "integrate", "integration", "migrate",
              "multi-language", "multilingual", "languages", "offline", "audit", "compliance", "sso", "mobile",
              "export", "custom", "configurable", "sla", "99.9", "scale", "ai", "automatic"]


def parse(path):
    reqs, anon = {}, 0
    for line in open(path, encoding="utf-8"):
        m = ID_RE.match(line)
        if m:
            reqs[m.group(1)] = m.group(2).strip()
            continue
        b = BULLET_RE.match(line)
        if b:
            anon += 1
            reqs[f"~{anon}"] = b.group(1).strip()
    return reqs


def similarity(a, b):
    return difflib.SequenceMatcher(None, a.lower(), b.lower()).ratio()


def word_diff(a, b):
    sm = difflib.SequenceMatcher(None, a.split(), b.split())
    out = []
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            out.append(" ".join(a.split()[i1:i2]))
        if op in ("delete", "replace"):
            out.append("[-" + " ".join(a.split()[i1:i2]) + "-]")
        if op in ("insert", "replace"):
            out.append("{+" + " ".join(b.split()[j1:j2]) + "+}")
    return " ".join(out)


def risk_flags(text):
    words = set(re.findall(r"[a-z0-9.\-]+", text.lower()))
    return sorted(w for w in RISK_WORDS if w in words)


def compare(old, new):
    added, removed, changed, same = [], [], [], 0
    unmatched_old = dict(old)
    for k, text in new.items():
        if k in old and not k.startswith("~"):
            unmatched_old.pop(k)
            if old[k] == text:
                same += 1
            else:
                changed.append((k, old[k], text))
            continue
        # no ID match: look for a similar requirement (reworded bullet)
        best = max(unmatched_old.items(), key=lambda kv: similarity(kv[1], text), default=None)
        if best and similarity(best[1], text) >= 0.6:
            unmatched_old.pop(best[0])
            if best[1] == text:
                same += 1
            else:
                changed.append((k, best[1], text))
        else:
            added.append((k, text))
    removed = list(unmatched_old.items())
    return added, removed, changed, same


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--log", help="Write a draft change-request log CSV here")
    a = ap.parse_args()

    old, new = parse(a.old), parse(a.new)
    added, removed, changed, same = compare(old, new)
    base = max(len(old), 1)
    touched = (len(removed) + len(changed)) / base   # share of the baseline that moved
    new_share = len(added) / base                    # new work relative to the baseline

    print(f"Baseline: {len(old)} requirements | New version: {len(new)} requirements")
    print(f"Added {len(added)} · Removed {len(removed)} · Changed {len(changed)} · Unchanged {same}")
    print(f"New work: +{new_share:.0%} of baseline | Baseline changed or removed: {touched:.0%}")
    level = ("HIGH" if new_share > 0.15 or touched > 0.25
             else "MEDIUM" if new_share > 0.05 or touched > 0.10 else "LOW")
    print(f"Scope-creep risk: {level}\n")

    if added:
        print("ADDED (needs a change request and re-estimate):")
        for k, t in added:
            flags = risk_flags(t)
            print(f"  + {k}: {t}" + (f"   [effort signals: {', '.join(flags)}]" if flags else ""))
    if changed:
        print("\nCHANGED (check whether the change grows effort):")
        for k, o, n in changed:
            new_flags = [f for f in risk_flags(n) if f not in risk_flags(o)]
            print(f"  ~ {k}: {word_diff(o, n)}" + (f"   [effort signals: {', '.join(new_flags)}]" if new_flags else ""))
    if removed:
        print("\nREMOVED (confirm with the sponsor; update tests and plan):")
        for k, t in removed:
            print(f"  - {k}: {t}")

    if a.log:
        with open(a.log, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["CR id", "Requirement", "Type", "Description", "Effort signals",
                        "Estimate (days)", "Impact on date", "Requested by", "Decision", "Decided by"])
            n = 0
            for k, t in added:
                n += 1; w.writerow([f"CR-{n:03d}", k, "Added", t, ", ".join(risk_flags(t)), "", "", "", "Pending", ""])
            for k, o, t in changed:
                n += 1; w.writerow([f"CR-{n:03d}", k, "Changed", f"{o} -> {t}", ", ".join(risk_flags(t)), "", "", "", "Pending", ""])
            for k, t in removed:
                n += 1; w.writerow([f"CR-{n:03d}", k, "Removed", t, "", "", "", "", "Pending", ""])
        print(f"\nDraft change-request log written to {a.log} ({n} entries).")


if __name__ == "__main__":
    main()
