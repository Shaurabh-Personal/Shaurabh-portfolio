#!/usr/bin/env python3
"""Critical path and dependency finder.

Reads a task list with durations and dependencies, computes the critical path
(the chain of tasks that sets the end date), each task's slack, and the
"what if this slips?" impact. Can emit a Mermaid Gantt chart that GitHub
renders directly in Markdown.

Usage:
    python critical_path.py sample-data/plan.csv --start 2027-01-04
    python critical_path.py sample-data/plan.csv --start 2027-01-04 --slip T5=4
    python critical_path.py sample-data/plan.csv --start 2027-01-04 --mermaid > plan.md

Input CSV columns: id, name, owner, days (working days), depends_on (ids separated by ;)
Standard library only.
"""
import argparse
import csv
import datetime as dt
import sys
from graphlib import CycleError, TopologicalSorter


def load(path):
    with open(path, newline="") as f:
        tasks = {}
        for r in csv.DictReader(f):
            deps = [d.strip() for d in (r.get("depends_on") or "").split(";") if d.strip()]
            tasks[r["id"].strip()] = {"name": r["name"], "owner": r.get("owner", ""), "days": int(r["days"]), "deps": deps}
    for tid, t in tasks.items():
        for d in t["deps"]:
            if d not in tasks:
                sys.exit(f"Task {tid} depends on unknown task {d}")
    return tasks


def schedule(tasks):
    """Classic CPM forward and backward pass. Returns finish (in working days)."""
    try:
        order = list(TopologicalSorter({k: v["deps"] for k, v in tasks.items()}).static_order())
    except CycleError as e:
        sys.exit(f"Circular dependency: {' -> '.join(e.args[1])}")
    for k in order:  # forward pass: earliest start/finish
        t = tasks[k]
        t["es"] = max((tasks[d]["ef"] for d in t["deps"]), default=0)
        t["ef"] = t["es"] + t["days"]
    finish = max(t["ef"] for t in tasks.values())
    succ = {k: [j for j, t in tasks.items() if k in t["deps"]] for k in tasks}
    for k in reversed(order):  # backward pass: latest start/finish
        t = tasks[k]
        t["lf"] = min((tasks[s]["ls"] for s in succ[k]), default=finish)
        t["ls"] = t["lf"] - t["days"]
        t["slack"] = t["ls"] - t["es"]
    return order, finish


def add_workdays(start, n):
    d = start
    while n > 0:
        d += dt.timedelta(days=1)
        if d.weekday() < 5:
            n -= 1
    return d


def critical_chain(tasks, order):
    return [k for k in order if tasks[k]["slack"] == 0]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--start", default=str(dt.date.today()), help="Project start YYYY-MM-DD")
    ap.add_argument("--slip", action="append", default=[], help="What-if delay, e.g. T5=4 (repeatable)")
    ap.add_argument("--mermaid", action="store_true", help="Output a Mermaid Gantt chart instead")
    a = ap.parse_args()

    start = dt.date.fromisoformat(a.start)
    while start.weekday() >= 5:
        start += dt.timedelta(days=1)
    tasks = load(a.csv)
    order, finish = schedule(tasks)

    if a.mermaid:
        print("```mermaid\ngantt\n    dateFormat YYYY-MM-DD\n    excludes weekends\n    title Project plan (critical tasks marked crit)")
        for k in order:
            t = tasks[k]
            tag = "crit, " if t["slack"] == 0 else ""
            print(f"    {t['name']} :{tag}{k}, {add_workdays(start, t['es']) if t['es'] else start}, {t['days']}d")
        print("```")
        return

    print(f"Plan: {len(tasks)} tasks | start {start} | finish {add_workdays(start, finish - 1)} ({finish} working days)\n")
    print(f"{'ID':<5}{'Task':<44}{'Owner':<10}{'Days':>5}{'Start':>12}{'Slack':>7}")
    for k in order:
        t = tasks[k]
        flag = "  CRITICAL" if t["slack"] == 0 else ""
        print(f"{k:<5}{t['name'][:43]:<44}{t['owner'][:9]:<10}{t['days']:>5}"
              f"{str(add_workdays(start, t['es']) if t['es'] else start):>12}{t['slack']:>7}{flag}")
    chain = critical_chain(tasks, order)
    print("\nCritical path: " + " -> ".join(chain))
    print("Any delay on these moves the end date day-for-day. Protect them first.")

    if a.slip:
        for s in a.slip:
            tid, n = s.split("=")
            tasks[tid]["days"] += int(n)
        _, new_finish = schedule(tasks)
        delta = new_finish - finish
        print(f"\nWhat-if {', '.join(a.slip)}: finish moves {delta} working day(s) "
              f"-> {add_workdays(start, new_finish - 1)}" + ("  (absorbed by slack)" if delta == 0 else ""))


if __name__ == "__main__":
    main()
