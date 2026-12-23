# Org chart template (`_head/ORG.md`)

Only the head writes this file. Update it whenever a division is added, merged, split or retired, and note why in DECISIONS.md. Keep it to one screen. If it grows beyond that, the organisation is probably too big for its current stage.

```markdown
# ORG: <enterprise name>
Goal: <one sentence>
Definition of done: <one or two lines>
Hard limits: <must not touch / spend / install / publish / send>
Updated: <date time>

## Head
- Orchestrates, decides, integrates and reports. Writes only _head/.

## Divisions
| Division | Kind | Owner (worker id) | Model / effort | Folder (writes) | Reads | Outcome it owns | Status |
|---|---|---|---|---|---|---|---|
| Reality check | task | <id> | fast / low | _head/ENVIRONMENT.md (only file) | everything, read only | Verified environment facts | done |
| Operations | task, then scripts | <id> | standard / medium | ops/ (scripts write; head writes ops/inbox/) | everything, read only | Ledger, usage and cost estimate, transcripts, STATE, RESUME | scripts live |
| Finance | standing (if staffed) | <id> | standard / medium | finance/ | ops/, everything, read only | Cost register (actual/estimate/unknown), gate budgets and stop rules, cost per unit, scenarios, funding options | gate 1 budget set |
| Research | lead (standing) | <id> | strongest / high | research/ | contracts/, all div-* | Five strands; decision synthesis per build lead; dated updates in rounds | round 1 |
| Contracts | task | <id> | strongest / high | contracts/ | research/ | Shared schema, interfaces, asset manifest | in review |
| <Build division A> | lead | <id> | strongest / high | div-a/ | contracts/, research/ | <checkable outcome> | running |
| <Build division B> | lead | <id> | standard / medium | div-b/ | contracts/, research/ | <checkable outcome> | running |
| Growth | lead (staff when there is something to sell) | <id> | strongest / high | div-growth/ | research/, finance/, integration/ | Prepared campaigns, content, sequences, scripts, vendor and partner shortlists, measurement plans; owner performs every outward step | not staffed |
| Integration | lead | <id> | strongest / high | integration/ | all | Assembled build that meets the definition of done | waiting on slice |
| Auditor | independent | <id> | strongest / high | audit/ | all, read only | Handoffs, limits, duplicates, orphans, by gate | at gate 2 |

## Sub-workers (hired by leads)
| Parent | Role | Worker id | Model / effort | Writes in | Status |
|---|---|---|---|---|---|
| Research | Strand 1: practice | <id> | standard / medium | research/strands/1-practice/ | running |
| Research | Strand 2: official docs | <id> | standard / medium | research/strands/2-docs/ | running |
| Research | Strand 3: craft | <id> | standard / medium | research/strands/3-craft/ | running |
| Research | Strand 4: what is landing now | <id> | standard / medium | research/strands/4-now/ | running |
| Research | Strand 5: how to make one | <id> | standard / medium | research/strands/5-playbook/ | running |
| <Lead A> | <role> | <id> | fast / low | div-a/<sub>/ | done |

## Shared assumptions (each verified by one cheap worker)
| Assumption | Appears in briefs of | Verifier | Result |
|---|---|---|---|
| <e.g. source of truth is repo X> | A, B, research | <id> | REFUTED: actually in Y; corrections sent <time> |

## Restructure history
- <time> Merged <X> into <Y>: they kept needing each other's files.
- <time> Retired <Z>: outcome delivered; loose ends moved to <owner>.
```
