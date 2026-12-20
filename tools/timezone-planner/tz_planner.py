#!/usr/bin/env python3
"""Timezone overlap planner for distributed teams.

Finds the meeting slots that fit everyone's working hours best, shows who
would be outside their hours, and spreads the inconvenience fairly when no
slot works for everyone (instead of the same people always joining at night).

Usage:
    python tz_planner.py sample-data/team.csv
    python tz_planner.py sample-data/team.csv --duration 30 --date 2027-01-12 --top 5

Input CSV columns: name, role, timezone (IANA, e.g. Asia/Kolkata), start, end (local HH:MM).
Standard library only (zoneinfo).
"""
import argparse
import csv
import datetime as dt
from zoneinfo import ZoneInfo


def load(path):
    with open(path, newline="") as f:
        return [dict(r, tz=ZoneInfo(r["timezone"].strip())) for r in csv.DictReader(f)]


def stretch(person, start_utc, end_utc):
    """Minutes this person is pulled outside their working hours (0 = fully inside).

    Checks the person's working window on the previous, same and next local day
    and returns the smallest stretch, so late-night and early-morning cases both count.
    """
    day = start_utc.astimezone(person["tz"]).date()
    best = None
    for shift in (-1, 0, 1):
        d = day + dt.timedelta(days=shift)
        ws = dt.datetime.combine(d, dt.time.fromisoformat(person["start"]), person["tz"])
        we = dt.datetime.combine(d, dt.time.fromisoformat(person["end"]), person["tz"])
        early = max(dt.timedelta(0), ws - start_utc)   # starts before their day begins
        late = max(dt.timedelta(0), end_utc - we)      # ends after their day ends
        m = int((early + late).total_seconds() // 60)
        best = m if best is None else min(best, m)
    return best


def evaluate(team, t, dur):
    st = {p["name"]: stretch(p, t, t + dur) for p in team}
    # Rank by the worst single burden first (fairness), then the total burden.
    return {"start": t, "stretch": st, "worst": max(st.values()), "total": sum(st.values())}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--date", help="Meeting date YYYY-MM-DD (default: next weekday)")
    ap.add_argument("--duration", type=int, default=30, help="Minutes (default 30)")
    ap.add_argument("--top", type=int, default=3)
    a = ap.parse_args()

    team = load(a.csv)
    date = dt.date.fromisoformat(a.date) if a.date else dt.date.today() + dt.timedelta(days=1)
    while date.weekday() >= 5:
        date += dt.timedelta(days=1)
    dur = dt.timedelta(minutes=a.duration)

    slots, t = [], dt.datetime.combine(date, dt.time(0, 0), dt.timezone.utc)
    for _ in range(48):  # every 30 minutes across the UTC day
        slots.append(evaluate(team, t, dur))
        t += dt.timedelta(minutes=30)
    slots.sort(key=lambda s: (s["worst"], s["total"]))

    def describe(s):
        out = {n: m for n, m in s["stretch"].items() if m}
        if not out:
            return "everyone inside working hours"
        return "outside hours: " + ", ".join(f"{n} (+{m // 60}h{m % 60:02d})" for n, m in out.items())

    print(f"Team of {len(team)} across {len({p['timezone'] for p in team})} time zones | "
          f"{a.duration}-min meeting on {date}\n")
    for i, s in enumerate(slots[: a.top], 1):
        print(f"Option {i}: {s['start']:%H:%M} UTC  ->  {describe(s)}")
        for p in team:
            local = s["start"].astimezone(p["tz"])
            flag = "  <- outside hours" if s["stretch"][p["name"]] else ""
            print(f"    {p['name']:<10} {p['role']:<14} {local:%a %H:%M}  {p['timezone']}{flag}")
        print()

    if slots[0]["worst"] > 0:
        print("No slot fits everyone. Fair rotation for a recurring meeting:")
        plan = [slots[0]]
        for _ in range(2):
            # next week, protect whoever carried the biggest burden so far
            carried = {n: sum(s["stretch"][n] for s in plan) for n in plan[0]["stretch"]}
            protect = max(carried, key=carried.get)
            options = [s for s in slots if s["stretch"][protect] == 0 and s not in plan]
            if not options:
                break
            plan.append(min(options, key=lambda s: (s["worst"], s["total"])))
        for wk, s in enumerate(plan, 1):
            print(f"  Week {wk}: {s['start']:%H:%M} UTC, {describe(s)}")
        print("\nTip: anyone outside hours gets a written async summary and is never required to attend.")


if __name__ == "__main__":
    main()
