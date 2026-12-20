#!/usr/bin/env python3
"""Weekly status report generator from a Jira (or Azure DevOps) CSV export.

Turns a raw issue export into a stakeholder-ready Markdown report:
overall RAG status, progress per epic, blocked and overdue items, and
items needing a decision. Optionally drafts an executive summary with
Claude, which the PM reviews before sending.

Usage:
    python status_report.py sample-data/jira_export.csv --as-of 2027-01-15
    python status_report.py sample-data/jira_export.csv --as-of 2027-01-15 --ai   # optional AI summary
    python status_report.py export.csv -o report.md

Expected columns (rename yours or edit COLUMNS below):
    Issue key, Summary, Status, Priority, Assignee, Due Date, Epic, Flagged

The core report needs only the Python standard library. The --ai option needs
`pip install anthropic` and credentials (`ant auth login` or ANTHROPIC_API_KEY).
"""
import argparse
import csv
import sys
import datetime as dt
from collections import defaultdict

COLUMNS = {
    "key": "Issue key", "summary": "Summary", "status": "Status", "priority": "Priority",
    "assignee": "Assignee", "due": "Due Date", "epic": "Epic", "flagged": "Flagged",
}
DONE = {"done", "closed", "resolved"}
BLOCKED = {"blocked", "on hold"}


def load(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    items = []
    for r in rows:
        g = lambda k: (r.get(COLUMNS[k]) or "").strip()
        due = g("due")
        items.append({
            "key": g("key"), "summary": g("summary"), "status": g("status"),
            "priority": g("priority"), "assignee": g("assignee") or "Unassigned",
            "due": dt.date.fromisoformat(due[:10]) if due else None,
            "epic": g("epic") or "No epic", "flagged": g("flagged").lower() in {"yes", "true", "impediment"},
        })
    return items


def rag(pct_done, n_blocked, n_overdue, total):
    """Simple, explainable RAG rules. Tune them with your stakeholders."""
    if total == 0:
        return "GREY", "no items"
    if (n_overdue >= 2 and n_overdue / total > 0.15) or n_blocked >= 3:
        return "RED", f"{n_overdue} overdue, {n_blocked} blocked"
    if n_overdue or n_blocked:
        return "AMBER", f"{n_overdue} overdue, {n_blocked} blocked"
    return "GREEN", "on track"


def build_report(items, as_of, project):
    is_done = lambda i: i["status"].lower() in DONE
    is_blocked = lambda i: i["status"].lower() in BLOCKED or i["flagged"]
    is_overdue = lambda i: i["due"] and i["due"] < as_of and not is_done(i)

    done = [i for i in items if is_done(i)]
    blocked = [i for i in items if is_blocked(i) and not is_done(i)]
    overdue = [i for i in items if is_overdue(i)]
    status, why = rag(len(done) / max(len(items), 1), len(blocked), len(overdue), len(items))
    icon = {"GREEN": "🟢", "AMBER": "🟠", "RED": "🔴", "GREY": "⚪"}[status]

    out = [f"# {project}: weekly status, {as_of:%d %b %Y}", "",
           f"**Overall: {icon} {status}** ({why}) · {len(done)}/{len(items)} items done "
           f"({100 * len(done) // max(len(items), 1)}%)", "",
           "<!-- EXEC_SUMMARY -->", "", "## Progress by epic", "",
           "| Epic | Done | Total | % | Blocked | Overdue | RAG |", "|---|---|---|---|---|---|---|"]
    by_epic = defaultdict(list)
    for i in items:
        by_epic[i["epic"]].append(i)
    for epic, its in sorted(by_epic.items()):
        d = sum(map(is_done, its)); b = sum(1 for i in its if is_blocked(i) and not is_done(i))
        o = sum(1 for i in its if is_overdue(i)); r, _ = rag(d / len(its), b, o, len(its))
        out.append(f"| {epic} | {d} | {len(its)} | {100 * d // len(its)}% | {b} | {o} | {r} |")

    def section(title, rows, empty):
        out.extend(["", f"## {title}", ""])
        if not rows:
            out.append(f"_{empty}_")
        for i in rows:
            due = f", due {i['due']:%d %b}" if i["due"] else ""
            out.append(f"- **{i['key']}** {i['summary']} ({i['priority']}, {i['assignee']}{due})")

    section("Blocked: needs help", blocked, "Nothing blocked.")
    section("Overdue", sorted(overdue, key=lambda i: i["due"]), "Nothing overdue.")
    out.extend(["", "## Decisions needed from stakeholders", "", "- [Owner to add: decision, options, recommendation, by when]",
                "", "## Next week", "", "- [Owner to add]"])
    return "\n".join(out)


def ai_summary(report_md):
    """Draft a 3-bullet executive summary with Claude. The PM edits before sending."""
    import anthropic  # optional dependency, imported only when --ai is used
    client = anthropic.Anthropic()
    response = client.beta.messages.create(
        model="claude-opus-5-5",
        max_tokens=16000,
        output_config={"effort": "low"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        system=("You write executive summaries of project status reports for senior stakeholders "
                "in other time zones who read them asynchronously. Use only facts in the report. "
                "Never invent numbers, names or dates."),
        messages=[{"role": "user", "content":
                   "Write exactly 3 short bullets: overall status and why, the biggest risk, "
                   "and what help is needed. Plain Markdown bullets, no heading.\n\n" + report_md}],
    )
    if response.stop_reason == "refusal":
        return "_AI summary unavailable for this report._"
    return "".join(b.text for b in response.content if b.type == "text").strip()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv")
    ap.add_argument("--as-of", help="Report date YYYY-MM-DD (default today)")
    ap.add_argument("--project", default="Project")
    ap.add_argument("--ai", action="store_true", help="Add an AI-drafted executive summary (needs anthropic)")
    ap.add_argument("-o", "--output", help="Write Markdown to this file instead of stdout")
    a = ap.parse_args()

    as_of = dt.date.fromisoformat(a.as_of) if a.as_of else dt.date.today()
    report = build_report(load(a.csv), as_of, a.project)
    summary = ""
    if a.ai:
        try:
            summary = "## Executive summary (AI draft, reviewed by PM)\n\n" + ai_summary(report)
        except ImportError:
            print("--ai needs the anthropic package: pip install anthropic", file=sys.stderr)
        except Exception as e:  # auth, network or API error: keep the core report
            print(f"AI summary skipped ({type(e).__name__}): {e}", file=sys.stderr)
    report = report.replace("<!-- EXEC_SUMMARY -->\n\n", summary + "\n\n" if summary else "")
    if a.output:
        open(a.output, "w").write(report + "\n")
        print(f"Wrote {a.output}")
    else:
        print(report)


if __name__ == "__main__":
    main()
