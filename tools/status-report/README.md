# Weekly status report generator

**Problem:** Building the weekly status report by hand takes hours, and stakeholders in other time zones need something they can read in two minutes without a meeting.

**What it does:** Reads a Jira or Azure DevOps CSV export and writes a Markdown report: overall RAG status with the reason, progress by epic, blocked items, overdue items, and slots for the decisions you need from stakeholders. The RAG rules are simple and visible in the code, so nobody can argue about how a status was decided.

**Optional AI summary (`--ai`):** drafts a 3-bullet executive summary with Claude. It is told to use only facts in the report, and the PM reviews it before sending. The core report works without it.

## Run it
```bash
python status_report.py sample-data/jira_export.csv --as-of 2027-01-15 --project "Demo program"

# optional AI summary
pip install anthropic
ant auth login            # or set ANTHROPIC_API_KEY
python status_report.py sample-data/jira_export.csv --as-of 2027-01-15 --ai -o report.md
```

**Your data:** export with columns `Issue key, Summary, Status, Priority, Assignee, Due Date, Epic, Flagged`, or rename the `COLUMNS` mapping at the top of the script.

## Design choices
- AI drafts and the human decides: the summary is labelled as a draft and the RAG status is rule-based, not AI-generated.
- If the AI call fails, the report still generates.
- Written-first: designed for stakeholders who read async across time zones.

## The problem behind it
At Crimson I collect daily and weekly status from team members and report to clients and executives. Much of that report is already in Jira; this tool drafts it in seconds so the time goes into the decisions and risks that need a human.
