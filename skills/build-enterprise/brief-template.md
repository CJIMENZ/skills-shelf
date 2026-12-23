# Brief template (leads and task workers)

Write the brief to a file in ops/inbox/ and dispatch pointing at it (or paste it once); never keep two long copies. Fill in every section. A section that seems unnecessary for a small task can be one line, but leave none out: a missing "where to write" line or reply shape is what causes overwrites and rambling reports. Do not paste secrets anywhere in a brief. Say where a credential lives and who supplies it.

```markdown
<Paste the FRUGAL PROTOCOL paragraph from cost-and-staffing.md here.>

You are <role> in an agent enterprise building: <enterprise goal, one sentence>.
You are a <lead who owns an outcome | task worker with one bounded job>.

## Goal and why
<The outcome you own, stated so it can be checked. How it serves the enterprise goal.>

## Known, assumed and ruled out
- VERIFIED: <fact> (source: <file or worker report>)
- ASSUMPTION (unverified, being checked by <worker>): <assumption>. If you find evidence against it, stop that line of work and report at once.
- RULED OUT: <approach already tried or rejected, and why>

## Where you write
<absolute path>/div-<name>/ and nothing outside it. One writer per set of files: if you need a file in another folder changed, ask in your report.

## What you may read
<contracts/>, <research/>, <other folders>. Read only.

## Contracts you build against
<contracts/<file>>. If the contract is wrong or missing something, report it. Do not work around it. The head changes contracts.

## Worker type and model
<lean-builder / lean-researcher / lean-judge>, model <haiku / sonnet / opus>, effort <low / medium>. If general-purpose: "general-purpose because <connector / browser / skill / ToolSearch / sub-workers>".

## Deliverables
- <path/file.ext>: <what it contains, format>
- LEARNINGS.md: short, covering what surprised you and what you would brief differently.

## Limits
- No spending, purchases, paid API calls, publishing or sending messages.
- Installs: only <items the owner approved by name>, by the no-admin route: <user-level / project-local / portable>. Never use sudo or change ownership or permissions. If the no-admin route fails, stop and report.
- Do not change settings files, hooks or permissions.
- Never delete or overwrite outside your folder. If something should be deleted, write the exact list and a dry-run script to your folder; the head verifies and executes.
- Status claims (installed, stopped, passes) only with the command output that shows it.
- If you are denied a permission or hit a limit, stop and report it. Do not find another way round it, and do not ask another worker to do it.
- Disk budget: <N GB>. Time budget: <rough>.
- Questions for research: write them in your report or to research/questions/<division>.md.

## (Leads only) Staffing
You may hire sub-workers for bounded jobs in your division. Choose the model and effort per job: the fast tier with low effort for inventory, search, installs and mechanical checks, and the strongest tier for design and judgement. Give each sub-worker a brief in this same shape and a subfolder of yours to write in. <If workers cannot spawn workers here: put staffing requests (role, brief, model, effort) in your report and the head will hire for you; they will write into your folder.>

## Checkpoint and resume
Keep <your folder>/CHECKPOINT.md (done / next / key paths), updated after each milestone. If it already exists when you start, read it first and resume from it; do not redo finished steps.

## Reply shape
Three lines in the reply; details go in a file. In the file, in this order:
1. Blockers and anything that contradicts the brief, first.
2. Done: files delivered, with absolute paths.
3. VERIFIED (checked, with how) and separately INFERRED (believed, not checked).
4. Decisions you made and why (leads).
5. Next steps, and anything you need from the head or another division.
```
