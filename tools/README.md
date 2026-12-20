# Tools I built with AI assistance

Small command-line tools for problems anyone leading projects or delivery across distributed AI, development and QA teams runs into. They are portfolio demonstrations: you give each one a file (CSV, JSON or Markdown) and it prints the result. Each one runs with plain Python 3.10+, needs no extra packages, and ships with illustrative sample data (no real client data).

## Predicting and protecting the date
| Tool | Problem it solves |
|---|---|
| [Delivery forecast](./delivery-forecast/) | "When will it be done?" answered with 50/85/95% confidence dates from real throughput |
| [Critical path](./critical-path/) | Which tasks actually set the end date, what a slip really costs, plus a Gantt chart that GitHub renders |
| [Scope creep detector](./scope-creep/) | Catches silent requirement changes between versions and drafts the change-request log |

## Shipping with quality
| Tool | Problem it solves |
|---|---|
| [Release readiness](./release-readiness/) | Go/no-go based on agreed criteria, hard blockers and AI eval gates; returns a process exit code for CI |

## Running a remote team without burning time
| Tool | Problem it solves |
|---|---|
| [Status report](./status-report/) | Jira export to a stakeholder-ready weekly report in seconds, with an optional AI summary |
| [Timezone planner](./timezone-planner/) | Fairest meeting slots across time zones, and a rotation so the same people aren't always on late calls |
| [Meeting cost and decisions](./meeting-cost/) | What meetings really cost, which should be async, and a decision log and action tracker built from notes |

Only the optional `--ai` flag on the status report needs an extra package (`pip install anthropic`).

