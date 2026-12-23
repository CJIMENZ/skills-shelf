# Ledger template (Operations)

The Operations scripts generate LEDGER.md, USAGE.md and STATE.md from raw records, so nobody edits them by hand. The head writes only the raw facts into `ops/inbox/`, and the refresh script turns them into the views below. Keep the record format plain (one JSON or YAML file per worker), so the auditor and a fresh session can read it with simple tools.

## Raw record: `ops/records/<worker-id>.json`

```json
{
  "id": "w07",
  "name": "art-lead",
  "division": "art",
  "parent": "head",
  "kind": "lead",
  "model": "<tier/model name>",
  "effort": "high",
  "dispatched_at": "2026-01-15T14:02:00",
  "brief_file": "ops/inbox/w07-brief.md",
  "messages": [
    {"at": "2026-01-15T14:20:00", "file": "ops/inbox/w07-msg-1.md", "why": "source location corrected"}
  ],
  "status": "running | done | stopped | failed | blocked",
  "blocked_on": null,
  "writes_in": "div-art/",
  "files_written": ["div-art/sprites/player.png"],
  "report_file": "ops/inbox/w07-report.md",
  "usage": {"total_tokens": 84852, "duration_ms": 233320},
  "transcript_copied_to": "ops/transcripts/w07.jsonl",
  "learnings": "div-art/LEARNINGS.md"
}
```

`files_written` comes from the transcript or a file listing of the worker's folder after it finishes, not from the worker's own report. That is what lets the auditor catch writes outside a worker's folder.

## Generated: `ops/LEDGER.md`

```markdown
# LEDGER: <enterprise>   (generated <time>; do not edit)

| id | name | division | parent | model / effort | status | brief | msgs | files | report | tokens |
|---|---|---|---|---|---|---|---|---|---|---|
| w01 | reality-check | head | head | fast / low | done | `inbox/w01-brief.md` | 0 | 1 | `inbox/w01-report.md` | 12k |
| w07 | art-lead | art | head | strongest / high | running | `inbox/w07-brief.md` | 1 | 3 | — | — |

## Blockers
| blocker | blocks | owner who unblocks | since |
|---|---|---|---|
| Owner sign-in to <service> | audio division, gate 3 | OWNER | 14:03 |

## Decisions (mirrored from _head/DECISIONS.md)
- 14:15 Contract v1 signed off: contracts/level-format.md
```

## Generated: `ops/USAGE.md`

```markdown
# USAGE   (generated <time>; prices from ops/PRICES.md, looked up <date> from <source>)
API-equivalent ESTIMATE. The owner is on <subscription | API billing>. <If subscription: this is not money spent.>

| by model | tokens | est. cost |
|---|---|---|
| fast | 140k | $x.xx |
| standard | 610k | $x.xx |
| strongest | 1.2M | $xx.xx |

| by division | tokens | est. cost | deliverables | cost per deliverable |
|---|---|---|---|---|

Burn rate: <tokens per hour> over the last <window>. Projection: the remaining plan needs about <N> at this rate. Headroom: <known | unknown; ask the owner>.
Most expensive per deliverable: <worker or division>. <Note if this looks like churn.>
```

## Generated: `ops/STATE.md`

```markdown
# STATE: <enterprise>   (generated <time>)
Gate: <current gate> (go/no-go criteria: <link>)
Divisions: research round 2 | art running | engine done (verified) | integration waiting on slice
Waiting on the owner: <list, or none>
Blockers: <list>
Spend: <tokens and estimate> | money actually spent: <amount or none>
Last 3 decisions: ...
Next: ...
```
