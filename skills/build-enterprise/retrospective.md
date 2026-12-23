# Retrospective, scoreboard, changelog

## `_head/RETROSPECTIVE.md` (one page)
A cheap worker gathers the inputs with a script (`find ... -name LEARNINGS.md -o -name CHECKPOINT.md`, audit reports, USAGE.md, finance files) and reads only short files. Table, one row per blocker or surprise:

| What happened | What it cost (time, tokens, rework) | Rule or habit that would have prevented or cheapened it | Exact change proposed to the skill, or why none |
|---|---|---|---|

Then three lines: what worked, what cost the most, what to brief differently. Propose edits as quoted text. Prefer sharpening an existing sentence to a new section; move detail into reference files; propose deleting guidance the evidence did not support.

## `RUNS.md` (beside the skill): one row per run
| date | goal | skill version | total tokens | API-equiv cost (estimate) | cost per finished deliverable | staff vs builder spend share | corrections sent mid-flight | owner actions needed | time to first verified deliverable | gates passed | top lesson |
Write "unknown" where not measured. If the run did not improve on the last, add a line saying why; do not hide it.

## `CHANGELOG.md` (beside the skill)
`version | date | change | reason (evidence)`. Bump the version with every edit; put the version in the RUNS row.
