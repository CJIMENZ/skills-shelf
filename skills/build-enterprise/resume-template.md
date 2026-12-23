# Resume template (`ops/RESUME.md`)

This file is for a fresh session that has no memory of the enterprise: a new head after a usage limit, a reboot or the next day. The refresh script regenerates it after every report, and the head reviews it before any large dispatch and when usage is nearly gone. Write it so the new head can act within five minutes without redoing finished work, and without trusting anything that was never verified.

```markdown
# RESUME: <enterprise>   (generated <time>)

## How to resume
1. Read this file, then ops/STATE.md, then _head/ORG.md and _head/DECISIONS.md.
2. Check every worker listed under "In flight" below: did it finish? (Look for its report file and the files it was meant to write.) Do not redispatch a worker whose output exists. Verify the output instead.
3. Run `ops/scripts/refresh` and continue from "Next actions".
4. Run /build-enterprise only if you need its guidance again. Do not restart intake: the goal and limits are below.

## Goal, definition of done and hard limits
<copied verbatim from intake, including owner approvals given so far and what they cover>

## Done and verified
| deliverable | path | verified how | by |
|---|---|---|---|

## Done but not verified
| deliverable | path | what check is still needed |
|---|---|---|

## In flight when this was written
| worker | division | brief | expected output | how to tell whether it finished |
|---|---|---|---|---|

## Waiting on the owner
<sign-ins, licences, purchases, approvals: exactly what was asked and when>

## Contracts in force
<contracts/ files and versions; any pending change>

## Next actions, in order
1. <action> (owner: <division>, model/effort: <...>, brief: reuse ops/inbox/<id>-brief.md with these changes: ...)
2. ...

## Do not redo
<work that looks unfinished but is deliberately cut or superseded, and why>

## Known traps
<lessons so far: wrong assumptions, permission walls, no-admin routes that worked>

## Usage
Spent: <tokens / estimate>. Burn rate: <...>. Remaining plan needs about: <...>.
```
