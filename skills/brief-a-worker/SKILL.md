---
name: brief-a-worker
description: Write a complete, bounded brief before dispatching any sub-agent or worker. Use when the user or orchestrator says "brief a worker", "dispatch an agent", "hire a sub-agent", "delegate this", "write a brief", or before any Task/agent call that hands off a bounded job.
---

# Brief a worker

Write the brief to a file (for example `<project>/briefs/<job>.md`) and dispatch pointing at it. Use absolute paths everywhere; workers do not share your working folder. Fill every section, one line each for a small job. Never paste secrets: say where a credential lives and who supplies it.

```markdown
You are <role> working on: <project goal, one sentence>.
Your one job: <bounded outcome, stated so it can be checked>.

## Known, assumed, ruled out
- FIXED FACTS (names, hours, prices, numbers): list them here or in one facts file named by absolute path; the worker must not invent others.
- VERIFIED: <fact> (source: <file>)
- ASSUMPTION: <claim>. If evidence contradicts it, stop and report.
- RULED OUT: <approach> because <reason>

## Where you write
</absolute/folder>/ only. One writer per file. Ask in your report for changes elsewhere.

## What you may read
<exact files>. Read-only workers and judges: list every filename exactly; do not rely on folder listing.

## Model and effort
<small | mid | large> (rule in **tempest** s6; set in the agent tool's `model` field) and effort: <your agent tool's own values; unset if unsure>

## Deliverables
- </absolute/path>: <contents, format>

## Limits
- No spending, publishing, sending, installs, settings changes or deletes outside your folder.
- Claim "installed / passes / done" only with the command output that shows it.
- Denied a permission or hit a limit: stop that part and report. Do not work around it.

## Checkpoint (jobs over about 10 rounds only; otherwise delete this section)
Keep </absolute/folder>/CHECKPOINT.md (done / next / key paths). If it exists, resume from it; verify finished steps, do not redo them.

## Reply shape
Five items, short; details in a file, in this order:
1. Blockers and anything contradicting the brief.
2. Files delivered (paths).
3. VERIFIED (how) vs INFERRED (not checked).
4. Next steps.
5. Nothing about tokens (workers cannot see them; see cost-tally).
```

Rules of thumb:
- Replace a worker with a fresh one at its checkpoint after two or three resumes or a very long context.
- Competing candidates for a build: write two briefs with different style notes and give each to its own builder.
- One brief, one job. If you write "and also", make a second brief.
