# Timezone overlap planner

**Problem:** With a team split across India, North America, the Gulf and Singapore, someone always ends up on a midnight call, usually the same people every week. That burns people out quietly.

**What it does:** Takes each person's time zone and working hours, scores every 30-minute slot in the day by how far it pushes people outside their hours, and shows the fairest options. When no slot works for everyone, it builds a rotation that protects whoever carried the burden last week.

## Run it
```bash
python tz_planner.py sample-data/team.csv --date 2027-01-12 --duration 30
```
```
Option 1: 13:00 UTC  ->  outside hours: Client (+1h00), Eng Lead (+3h00), Data (+3h30)
    PM         Delivery PM    Tue 18:30  Asia/Kolkata
    Client     Sponsor        Tue 08:00  America/Toronto  <- outside hours
No slot fits everyone. Fair rotation for a recurring meeting: ...
```
Input: `name, role, timezone (IANA), start, end`. Handles daylight saving automatically (Python `zoneinfo`; on Windows run `pip install tzdata` once).

## How I would use it
- It often proves there is *no* good slot for everyone. That is the argument for async-first: written updates for everyone, and a short live call only for the people who need to decide.

## The problem behind it
In a team spread across time zones, the same people tend to take every late or early call. Picking the fairest slot and rotating the inconvenience keeps recurring meetings sustainable.
