# Critical path and dependency finder

**Problem:** Teams track tasks, but few know which ones actually set the end date. When something slips, the question "does this move the release?" gets answered by gut feel.

**What it does:** Runs the critical path method (forward and backward pass) on a task list with dependencies. Shows each task's slack, the critical chain, and a what-if: "if T5 slips 4 days, does the date move?" It also outputs a **Mermaid Gantt chart** that GitHub renders directly in Markdown, and it catches circular dependencies.

## Run it
```bash
python critical_path.py sample-data/plan.csv --start 2027-01-04
python critical_path.py sample-data/plan.csv --start 2027-01-04 --slip T5=4 --slip T3=2
python critical_path.py sample-data/plan.csv --start 2027-01-04 --mermaid > gantt.md
```
```
Critical path: T1 -> T2 -> T4 -> T7 -> T9 -> T10
What-if T5=4: finish moves 0 working day(s) -> 2027-02-02  (absorbed by slack)
```
Input: `id, name, owner, days, depends_on` (dependencies separated by `;`). Weekends are skipped; holidays are not (add them as tasks or extend the script).

## The problem behind it
On a busy plan, every delay looks urgent. Knowing which tasks actually set the end date tells the team where to protect capacity, and stops panic over tasks that have slack.
