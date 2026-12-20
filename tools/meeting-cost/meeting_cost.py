#!/usr/bin/env python3
"""Meeting cost and decision tracker.

Two jobs a remote PM does every week, in one script:

  cost     Reads a calendar export and shows what meetings really cost in
           people-hours and money, which recurring meetings to cut or make
           async, and which meetings ended without a recorded outcome.
  actions  Reads meeting notes, pulls out every DECISION and ACTION line,
           and builds a decision log and an action tracker with overdue flags.

Usage:
    python meeting_cost.py cost sample-data/meetings.csv --rates sample-data/rates.json
    python meeting_cost.py actions sample-data/notes/ --as-of 2027-01-15

Notes format (any .md/.txt file): lines starting with
    DECISION: <what was decided>
    ACTION: <owner> | <task> | <due YYYY-MM-DD>
Standard library only.
"""
import argparse
import csv
import datetime as dt
import json
import pathlib
import re
from collections import defaultdict


def cost(a):
    rates = json.load(open(a.rates))
    currency, default_rate = rates.get("currency", "USD"), rates.get("default", 50)
    rows = list(csv.DictReader(open(a.csv, newline="")))
    total_hours = total_cost = 0.0
    by_title = defaultdict(lambda: {"hours": 0.0, "cost": 0.0, "n": 0, "recurring": False, "people": 0})
    no_outcome, big = [], []
    for r in rows:
        people = [p.strip() for p in r["attendees"].split(";") if p.strip()]
        hrs = int(r["duration_min"]) / 60
        c = sum(hrs * rates["roles"].get(p, default_rate) for p in people)
        total_hours += hrs * len(people); total_cost += c
        t = by_title[r["title"]]
        t["hours"] += hrs * len(people); t["cost"] += c; t["n"] += 1
        t["recurring"] |= r.get("recurring_weekly", "").lower() in {"yes", "true", "y"}
        t["people"] = max(t["people"], len(people))
        if not r.get("outcome", "").strip():
            no_outcome.append(r)
        if len(people) >= 8:
            big.append(r)

    weeks = max(1, a.weeks)
    print(f"{len(rows)} meetings over {weeks} week(s) | {total_hours:.0f} people-hours | "
          f"{currency} {total_cost:,.0f} ({currency} {total_cost / weeks:,.0f}/week)\n")
    print("Most expensive meetings (annualized if weekly):")
    ranked = sorted(by_title.items(), key=lambda kv: kv[1]["cost"], reverse=True)
    for title, t in ranked[:5]:
        yearly = f" -> ~{currency} {t['cost'] / weeks * 48:,.0f}/year" if t["recurring"] else ""
        print(f"  {title:<32} {t['n']}x, up to {t['people']} people, {currency} {t['cost']:,.0f}{yearly}")

    print(f"\nMeetings with no recorded outcome: {len(no_outcome)}/{len(rows)} "
          f"({100 * len(no_outcome) // max(len(rows), 1)}%)")
    for r in no_outcome[:5]:
        print(f"  - {r['date']} {r['title']}")
    print("\nSuggestions:")
    for title, t in ranked:
        n_no = sum(1 for r in no_outcome if r["title"] == title)
        if t["recurring"] and n_no == t["n"]:
            print(f"  - '{title}' never records an outcome: replace with a written async update.")
        elif t["people"] >= 8:
            print(f"  - '{title}' has {t['people']} attendees: keep deciders, send notes to the rest.")


ACTION_RE = re.compile(r"^\s*[-*]?\s*ACTION:\s*(.+?)\s*\|\s*(.+?)\s*\|\s*(\d{4}-\d{2}-\d{2})", re.I)
DECISION_RE = re.compile(r"^\s*[-*]?\s*DECISION:\s*(.+)$", re.I)


def actions(a):
    as_of = dt.date.fromisoformat(a.as_of) if a.as_of else dt.date.today()
    done_keys = set()
    decisions, acts = [], []
    for f in sorted(pathlib.Path(a.notes).glob("*")):
        if f.suffix not in {".md", ".txt"}:
            continue
        for line in f.read_text(encoding="utf-8").splitlines():
            if m := DECISION_RE.match(line):
                decisions.append((f.stem, m.group(1).strip()))
            elif m := ACTION_RE.match(line):
                acts.append({"src": f.stem, "owner": m.group(1), "task": m.group(2),
                             "due": dt.date.fromisoformat(m.group(3))})
            elif line.strip().upper().startswith("DONE:"):
                done_keys.add(line.split(":", 1)[1].strip().lower())

    print(f"# Decision log and action tracker (as of {as_of})\n\n## Decisions ({len(decisions)})\n")
    print("| # | Meeting | Decision |\n|---|---|---|")
    for i, (src, d) in enumerate(decisions, 1):
        print(f"| D{i} | {src} | {d} |")
    print(f"\n## Actions ({len(acts)})\n\n| Owner | Action | Due | Status | From |\n|---|---|---|---|---|")
    overdue = defaultdict(int)
    for x in sorted(acts, key=lambda x: x["due"]):
        if x["task"].lower() in done_keys:
            status = "✅ Done"
        elif x["due"] < as_of:
            status = f"🔴 Overdue {(as_of - x['due']).days}d"; overdue[x["owner"]] += 1
        elif (x["due"] - as_of).days <= 2:
            status = "🟠 Due soon"
        else:
            status = "Open"
        print(f"| {x['owner']} | {x['task']} | {x['due']} | {status} | {x['src']} |")
    if overdue:
        print("\nFollow up today: " + ", ".join(f"{o} ({n} overdue)" for o, n in overdue.items()))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("cost"); c.add_argument("csv"); c.add_argument("--rates", required=True)
    c.add_argument("--weeks", type=int, default=2, help="Weeks covered by the export (default 2)")
    n = sub.add_parser("actions"); n.add_argument("notes"); n.add_argument("--as-of")
    a = ap.parse_args()
    cost(a) if a.cmd == "cost" else actions(a)


if __name__ == "__main__":
    main()
