# Handoff template

Folder: `handoffs/`. One file per checkpoint, named `HANDOFF-v<N>-<YYYY-MM-DD>-<slug>.md`. Never overwrite or edit an old one; a correction goes in the next version.

```markdown
# Handoff v<N>: <checkpoint name> (<date, time>)

## 1. What changed since v<N-1>
- <plain lines; "first handoff" for v1>

## 2. Where the latest deliverable is
- <absolute path>, <how to open or run it>

## 3. What a person actually watched, listened to, ran or checked
- <what> - by <owner / head / nobody>. Machine checks (tests, judges, audits) are listed separately below and do not count here.
- Machine checks passed: <list>

## 4. Decisions needed from the owner
- <decision> - default if silent: <x> - blocks: <what>

## 5. Conflicts recorded and open risks
- <from _head/CONFLICTS.md; the human-review gap first if it is open>
```

`handoffs/INDEX.md`: a table with version (linked), when, checkpoint, one-line "what changed", newest last, and a line "Latest: v<N>" plus what the next handoff is expected to be.
