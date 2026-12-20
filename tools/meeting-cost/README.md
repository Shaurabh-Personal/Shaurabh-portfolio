# Meeting cost and decision tracker

**Problem:** Remote teams drift into meeting-heavy routines, and decisions made on calls get lost. A week later, nobody remembers who agreed to what.

**What it does:**
- `cost`: reads a calendar export and shows people-hours and cost per meeting, the yearly cost of recurring meetings, which meetings never record an outcome, and which ones should become async updates.
- `actions`: reads meeting notes and turns every `DECISION:` and `ACTION:` line into a decision log and an action tracker with overdue and due-soon flags.

## Run it
```bash
python meeting_cost.py cost sample-data/meetings.csv --rates sample-data/rates.json
python meeting_cost.py actions sample-data/notes/ --as-of 2027-01-15
```
```
Weekly status sync   2x, up to 10 people, USD 1,010 -> ~USD 24,240/year
Meetings with no recorded outcome: 5/8 (62%)
- 'Weekly status sync' never records an outcome: replace with a written async update.
| AI Eng | Add 50 multilingual cases to eval set | 2027-01-12 | 🔴 Overdue 3d |
```
Note format: `DECISION: ...`, `ACTION: owner | task | YYYY-MM-DD`, and `DONE: task` to close an action. Rates in `rates.json` are illustrative blended rates; never publish real salaries.

## The problem behind it
Recurring meetings that produce no decision are expensive and hard to see. Putting a cost on them, and tracking decisions and actions from notes, shows which meetings to cut or make async.
