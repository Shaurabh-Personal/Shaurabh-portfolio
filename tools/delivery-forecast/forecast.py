#!/usr/bin/env python3
"""Monte Carlo delivery forecast.

Answers the stakeholder question "When will it be done?" with probabilities
instead of a single date, using the team's own historical weekly throughput.

Usage:
    python forecast.py sample-data/throughput.csv --backlog 60
    python forecast.py sample-data/throughput.csv --backlog 60 --start 2027-01-04 --deadline 2027-03-31

Input CSV: one row per week with a `week` column and a `completed` column
(number of work items finished that week). No third-party packages needed.
"""
import argparse
import csv
import datetime as dt
import random
import statistics
import sys


def load_throughput(path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    values = [int(r["completed"]) for r in rows if r.get("completed", "").strip()]
    if len(values) < 6:
        sys.exit("Need at least 6 weeks of history for a meaningful forecast.")
    if sum(values) == 0:
        sys.exit("History has zero completed items; cannot forecast.")
    return values


def simulate(history, backlog, runs, seed=None):
    """Return a sorted list: weeks needed to finish `backlog` items, one per run."""
    rng = random.Random(seed)
    results = []
    for _ in range(runs):
        done, weeks = 0, 0
        while done < backlog:
            done += rng.choice(history)  # sample a past week at random
            weeks += 1
        results.append(weeks)
    return sorted(results)


def percentile(sorted_values, p):
    idx = min(len(sorted_values) - 1, int(round(p / 100 * (len(sorted_values) - 1))))
    return sorted_values[idx]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv", help="Weekly throughput CSV (columns: week, completed)")
    ap.add_argument("--backlog", type=int, required=True, help="Remaining work items")
    ap.add_argument("--runs", type=int, default=10000, help="Simulations to run (default 10000)")
    ap.add_argument("--start", help="Start date YYYY-MM-DD (default: today)")
    ap.add_argument("--deadline", help="Optional committed date YYYY-MM-DD to test")
    ap.add_argument("--seed", type=int, help="Random seed for repeatable output")
    a = ap.parse_args()

    history = load_throughput(a.csv)
    start = dt.date.fromisoformat(a.start) if a.start else dt.date.today()
    results = simulate(history, a.backlog, a.runs, a.seed)

    print(f"History: {len(history)} weeks | mean {statistics.mean(history):.1f} items/week "
          f"| range {min(history)}-{max(history)}")
    print(f"Backlog: {a.backlog} items | {a.runs:,} simulations\n")
    print(f"{'Confidence':<12}{'Weeks':>6}  Finish by")
    for p in (50, 70, 85, 95):
        w = percentile(results, p)
        print(f"{str(p) + '%':<12}{w:>6}  {start + dt.timedelta(weeks=w)}")

    if a.deadline:
        deadline = dt.date.fromisoformat(a.deadline)
        weeks_avail = (deadline - start).days // 7
        hit = sum(1 for w in results if w <= weeks_avail) / len(results)
        print(f"\nChance of finishing by {deadline} ({weeks_avail} weeks): {hit:.0%}")
        if hit < 0.7:
            print("Recommendation: below 70% - reduce scope, add capacity, or reset the date now.")

    print("\nTip: commit externally to the 85% date, plan internally to the 50% date.")


if __name__ == "__main__":
    main()
