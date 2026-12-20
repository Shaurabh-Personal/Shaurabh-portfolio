# Scope creep detector

**Problem:** Scope rarely grows through a formal change request. It grows when version 2 of the requirements doc quietly says "real-time" instead of "within 10 seconds", or "all languages" instead of "English only".

**What it does:** Compares two versions of a requirements document. Lists added, removed and reworded requirements with a word-level diff, measures new work and baseline churn, flags wording that usually means more effort ("integrate", "real-time", "all", "export"...), and writes a **draft change-request log** (CSV) ready for change control.

## Run it
```bash
python scope_creep.py sample-data/requirements_v1.md sample-data/requirements_v2.md --log change_requests.csv
```
```
New work: +43% of baseline | Baseline changed or removed: 57%
Scope-creep risk: HIGH
  + REQ-009: Integrate summaries into the CRM customer timeline.   [effort signals: integrate]
  ~ REQ-003: Summaries are generated [-within 10 seconds of-] {+in real-time as the+} ticket ...
```
Input: Markdown or text where requirements are lines like `REQ-012: ...` or bullets. IDs are matched exactly; bullets without IDs are matched by text similarity.

## The problem behind it
Requirements change quietly between document versions, and the extra work lands in the sprint without a re-estimate or a sponsor decision. Comparing versions makes every change visible and turns it into a change request.
