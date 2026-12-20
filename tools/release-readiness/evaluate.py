"""Offline regression checks for synthetic ticket summaries, without a model call."""
import json
from pathlib import Path


def evaluate(rows):
    if not rows or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Provide unique, nonempty cases")
    failures = {}
    for row in rows:
        text = row["output"].casefold()
        problems = ["missing " + s for s in row["required"] if s.casefold() not in text]
        problems += ["unexpected " + s for s in row["forbidden"] if s.casefold() in text]
        if problems:
            failures[row["id"]] = problems
    return {"cases": len(rows), "failures": failures,
            "pass_rate": 100 * (len(rows) - len(failures)) / len(rows)}


if __name__ == "__main__":
    data = Path(__file__).parent / "sample-data"
    result = evaluate(json.loads((data / "tickets.json").read_text()))
    release = json.loads((data / "release.json").read_text())
    release["metrics"]["ai_eval_pass_rate_pct"] = result["pass_rate"]
    Path("evaluated.json").write_text(json.dumps(release, indent=2))
    print(json.dumps(result, indent=2))
