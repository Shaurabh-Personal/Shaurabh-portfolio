# Delivery forecast (Monte Carlo)

**Problem:** Stakeholders ask "when will it be done?" Single-date estimates are almost always wrong, and story-point velocity hides how much week-to-week variation a team really has.

**What it does:** Uses the team's own history of items finished per week, simulates the remaining backlog 10,000 times, and returns dates at 50 / 70 / 85 / 95% confidence. Give it a committed deadline and it tells you the probability of hitting it.

## Run it
```bash
python forecast.py sample-data/throughput.csv --backlog 60 --start 2027-01-04 --deadline 2027-02-26
```
```
Confidence   Weeks  Finish by
50%              8  2027-03-01
85%              9  2027-03-08
Chance of finishing by 2027-02-26 (7 weeks): 41%
Recommendation: below 70% - reduce scope, add capacity, or reset the date now.
```

**Your data:** export completed items per week from Jira/Azure DevOps (a control chart or a simple JQL count) into `week,completed`.

## How I would use it
- Commit externally to the 85% date; plan internally to the 50% date.
- Re-run weekly; the forecast tightens as the backlog shrinks.
- If the deadline probability drops below 70%, I raise it in the status report with options, not after the date is missed.

## The problem behind it
Delivery dates are often committed from gut feel or a single average velocity, then missed. A range with a confidence level, built from the team's own throughput, gives stakeholders an honest date and shows early when a deadline is at risk.
