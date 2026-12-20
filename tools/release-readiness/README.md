# Can this build ship?

The original sample passed with five high-severity defects and 910 ms p95 latency. The revised gate returns **PENDING APPROVAL** at 85.71/100. A score cannot accept risk on a person's behalf.

Run from this folder with Python 3.10+.

```sh
python -m unittest -v
python readiness.py sample-data/release.json
python evaluate.py
python readiness.py evaluated.json
```

The two readiness commands deliberately exit 1. The first checks the supplied sample. The second uses the evaluation result written by evaluate.py. Inspect the JSON before deciding what to fix.

| Decision | Exit | Action |
|---|---:|---|
| GO | 0 | Continue to the next deployment control |
| PENDING APPROVAL | 1 | Resolve the warning or route it to a separate, controlled exception process |
| NO-GO | 1 | Fix blockers or bring the score up to the threshold, then reassess |
| INSUFFICIENT EVIDENCE | 2 | Correct the evidence or policy |

[Default policy](criteria.json) requires stakeholder sign-off, tested rollback, a clean critical-defect and security check, and at least 98% regression pass rate. AI releases also require human review and at least 90% evaluation success. Scores use applicable weights only. The unrounded score controls the threshold.

## What the evaluation caught

[20 fictional tickets](sample-data/tickets.json) contain hand-authored outputs. T02 invents a refund, T09 exposes an internal marker, and T16 omits a required detail. The result is 17/20, so the AI rule blocks release. Replace the outputs with captured responses when evaluating a real model. Exact phrase checks can miss paraphrases and flag valid rewrites. Have a reviewer adjudicate disagreements and keep critical privacy failures as independent blockers in production.

## Limits and operating policy

This exercise trusts its input files. Booleans do not authenticate approvers. A real deployment should protect policy changes and bind test reports, sign-off and exceptions to the same build. Record approver, reason, affected customers, mitigation, ticket and expiry in the change system. Re-run after any build change. This demo has no waiver bypass or deployment credentials.

The CLI now emits JSON and fails closed on warnings. Consumers of the old text format should read the decision property instead.
