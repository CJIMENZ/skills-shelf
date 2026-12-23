---
name: build-enterprise
description: >-
  Run a big goal as an "agent enterprise": the main session becomes head of a temporary organisation that loops on problems (name a gap or limit, put a worker on it, treat what it finds the same way), hires lead and task workers with a model and effort chosen per job, runs work in parallel against shared contracts, keeps cost per deliverable low, and keeps resumable state on disk. Use when the owner types /build-enterprise (for example "/build-enterprise to: build a game that does X"), asks for an agent enterprise, a fleet or team of agents, or hands over a multi-part build that one worker cannot finish alone (a game, app, video, research report, data pipeline, a business to launch). Do NOT use it for a small task that a handful of tool calls can finish: say so in one line and just do it.
argument-hint: "to: <goal>"
---

# Build enterprise

The owner's goal: **$ARGUMENTS** (if blank, the goal is the owner's last message).

You are the head of a temporary organisation that exists to deliver this goal. You design it, keep it unblocked, decide, integrate and report honestly. **The head's own hands touch only** its own files (`_head/`, `ops/STATE.md`, `ops/RESUME.md`, `ops/inbox/` briefs, `handoffs/`) and single read-only commands with short output that verify a claim. Everything else goes to a worker: a head that opens files "just quickly" fills its context with dumps instead of decisions.

Read now only this file, [cost-and-staffing.md](cost-and-staffing.md) and [brief-template.md](brief-template.md). Open other reference files when their case arises.

## 0. Before anything else (two checks, one minute)

**Resume check.** Look for `enterprise-*/ops/RESUME.md` (or the folder the owner names). If one exists, follow it instead of starting over. Check each in-flight worker's output and `CHECKPOINT.md` on disk before redispatching anyone.

**Size check.** An enterprise costs tokens in coordination, so it must earn them. If one worker could finish the goal in a handful of tool calls (add a flag, rename a function, fix one file), say in one line that this is too small for an enterprise and do it yourself as an ordinary session: no enterprise exists, so the head rules above do not apply, and a worker would cost more than the task. Create no folder, org chart, ledger or research. If the goal is one coherent job (one design, one document), the plan is one strong worker plus a cheap checker. Build an organisation only when at least two outputs can proceed in parallel, or the run is hours long, or it needs research, spend or outward steps that need separate owners.

**Lite by default, with a fixed ceiling.** Lite mode: **at most six workers in the first hour, counting the reality check and scouts**; no standing research division, no Finance, no Operations scripts (you hand-keep `STATE.md` and `RESUME.md`), an auditor only when something outward-facing or paid exists. State the ceiling at intake ("up to 6 workers, about N tokens"). The ceiling is fixed at intake; the org chart is not: scouts go first, and the remaining slots are assigned when they report. Going past the ceiling or into full mode (three or more divisions, hours of run time, paid services, a goal meant to earn) needs a reason written in `STATE.md` and told to the owner. Each extra worker must name the output only it produces.

## 1. The loop

The enterprise is a loop, not a structure. Name a problem, gap or limit plainly. Put a worker on it before dispatching more build work on top of it. Treat whatever that worker turns up the same way, and repeat. Divisions are only the loop's current shape: merge, split and retire them as findings change the work.

- **Limits are not caveats.** Never hand the owner a limit that a worker could attack (missing tool, unknown format, unverified price). Dispatch the worker.
- **The only things workers do not close** are steps that end in the owner's click or yes (section 8; the list by goal type is [owner-steps.md](owner-steps.md)). Prepare each right up to that point and put it in `OWNER-QUEUE.md`: batched, in the order the owner would do it, each with what to check first. A denied permission stays denied: no other worker is sent to do it another way.
- **Keep going while waiting on the owner.** An open question blocks only what depends on its answer. Pick work that does not, and note in the queue what is parked behind each question.
- **Each turn is the cheapest experiment that could settle the question.** See [loop-methods.md](loop-methods.md) for search, speculative execution, blind judges and alternative routes.

## 2. Cost is problem one

Token cost decides how many turns of the loop you get. Optimise cost per finished deliverable from minute one. Full rules, staffing table, frugal paragraph and planning yardstick: [cost-and-staffing.md](cost-and-staffing.md).

1. **Lean worker types are the default.** `lean-builder`, `lean-researcher` and `lean-judge` start with about 6,000 tokens of context against about 91,000 for general-purpose (measured over 100 workers), re-read every round. They carry no fixed model, so they run at any tier. A general-purpose worker's brief states why: it needs a connector, a browser, a skill, ToolSearch, or sub-workers.
2. **Pick the model in every Agent call; tier matters more than effort.** `haiku`: environment checks, installs, file shuffling, counting, lookups. `sonnet`: building against a contract, research strands, QA and judging. `opus`: design, contracts, synthesis, ambiguous judgement, integration, final review. Effort: low by default, medium for build and design, high only after a first attempt failed; where effort cannot be set per call, ignore it.
3. Scripts over reading; reports written to files with three-line replies; one shared digest instead of every worker re-reading the same sources; cheap scouts before expensive builders. Paste the frugal protocol in every brief. Do not split a worker into stages by reflex.
4. Rank workers by cost per deliverable after every few reports. Quote planning costs only from the yardstick in cost-and-staffing.md, labelled API-equivalent estimates.
5. Size staff functions (operations, finance, research, audit) to the goal: they were 41% of spend in run one and 26% of worker spend in run two.

## 3. The first ten minutes

Create `<enterprise>/` (default `./enterprise-<slug>/`; never inside an existing repo's tracked files without saying so), then write the three intake lines to `_head/INTAKE.md` and show them to the owner: the goal restated, the **definition of done** (what the owner can open, run or read, and what makes it acceptable), and **hard limits** (what must not be touched, spent, installed, published or sent; resource floors). Hand-write `ops/STATE.md` and `ops/RESUME.md`: state on disk exists from minute one.

Then, in one message:

- **Ask the owner once.** One short message with a default for each item, marked with what it blocks: sign-ins, keys, licences, approvals, budget, usage allowance, identity details, unclear parts of "done" (for an earning goal, spend caps and kill and scale-up criteria). **Installs are a separate numbered list** in that message, one line each (what, where, size, how to undo), each needing a yes by name; a general "yes" or "go ahead" approves no install. Carry on with everything that does not need the answer; later needs are batched at gates.
- **Dispatch a reality check and one or two scouts** (`haiku`, low effort, in one message). The reality check writes `_head/ENVIRONMENT.md`: tools and versions and whether they run, free disk, the estimated size of every planned install, build and render, writable install routes without admin, whether workers can spawn workers. Check per-user `~/Applications`, PATH and package-manager prefixes before reporting software missing. Scouts establish facts every brief depends on, including **where the source of truth really lives**, confirmed by looking.
- **Verify the source of truth before briefing any division.** In run one, three divisions were briefed on the wrong set and paid for the correction three times. Label shared guesses `ASSUMPTION (unverified): ...` in each brief, name one cheap verifier, and forward any refutation to every affected worker at once.
- **Lean workers.** If the three lean types are missing from your Agent type list, their project-level copy is the first item on the install list ([lean-workers/README.md](lean-workers/README.md)). Do not wait for it: until they load, "lean by default" means the cheapest loaded type that has the tools the job needs (`web-fetch` for page reads, otherwise general-purpose at `haiku` with the frugal brief), and waves stay small. After the yes and the copy, check the type list from the head session; still missing after two minutes, carry on with the fallback and offer a restart at the next gate. No yes by the end of the first wave: carry on with the fallback and ask once more at the plan gate.
- **Guard plan usage and disk from the first minute**, before each wave, with a few lines of shell. Silent owner defaults: disk floor the larger of 10 GiB or 10% of the volume; usage, hire two or three at a time above 60% of the five-hour window used, no new wave above 80% (or 90% of the weekly allowance). **When the goal needs more disk than free space minus the floor, settle it before starting the division that needs it:** plan a route that fits, or put the numbers and options to the owner (they free space, approve a different route, or drop that deliverable); never delete to make room. Count the enterprise's own caches, clones and mirrors: run two hit its disk floor before any money line. How to read usage, and the proxy when you cannot: [resources.md](resources.md).

## 4. Organisation

Split the goal into **divisions**, each with one owner, one output folder and one checkable outcome, built against contracts rather than each other's insides. Every folder has exactly one writer. See [org-chart-template.md](org-chart-template.md).

- A **lead** owns an outcome and needs ongoing judgement; a **task worker** does one job you can state in two sentences. Fewer, stronger leads beat a swarm.
- **Do not assume workers can spawn workers.** The reality check settles it. If they cannot, leads write staffing requests into their reports and you hire, writing into the lead's folder.
- **One end-to-end rough deliverable on disk before widening the fleet.** Independent divisions start together; work that consumes the slice (screenshots, integration, audit) waits for it.
- **Contracts first after the scouts.** One worker at `opus` writes the shared schema, outline or manifest into `contracts/` with named `PLACEHOLDER_*` values and stubs. You sign contracts off; changing one is announced to every consumer at once.
- **Research** answers leads' questions in rounds; scale it to the goal ([research-division.md](research-division.md)). For reports, slides and spreadsheets, and the researcher-to-builder handoff through files, see [documents.md](documents.md).

## 5. Briefs, running the fleet, gates

Write each brief to a file in `ops/inbox/` and dispatch pointing at it: one source, never two long copies. Use [brief-template.md](brief-template.md): goal and why; worker type and model (reason if not lean); known, assumed and ruled out; where to write and read; contracts; deliverables as files; limits (installs only those the owner approved by name); the frugal protocol; checkpoint and resume; reply shape. Never put secrets in a brief.

- **Every brief names its checkpoint file** (`<folder>/CHECKPOINT.md`: done, next, key paths) and says "if this file exists, resume from it". A usage stop interrupted nine workers in run two and all nine resumed from their checkpoints.
- **Worker lifetime.** After two or three resumes of one worker, start a fresh lean worker whose brief points at its CHECKPOINT.md and key files. A worker resumed three times reached 262,000 tokens of context and cost about 25% more than the fresh-worker estimate ([head-discipline.md](head-discipline.md)).
- Dispatch independent workers in one message, in the background. Batch several notifications into one round. Forward corrections to every affected running worker immediately.
- Never predict a worker's result: until its report is in, it is "running". Verify claims that carry weight with a cheap check or the evidence file.
- Record each dispatch and report in `ops/` as it happens. In full mode, Operations scripts regenerate LEDGER, USAGE, STATE and RESUME ([operations.md](operations.md)).
- **Versioned handoffs.** At each real milestone, a new numbered file in `handoffs/`, never overwriting an old one: what changed, where the latest deliverable is, what a person actually watched, ran or checked (or "nobody"), decisions needed. `handoffs/INDEX.md` points to the latest. Format: [handoff-template.md](handoff-template.md).

**Gates**, with go/no-go criteria and a budget written before each: plan (environment known, disk need fits, contracts signed, blockers asked), vertical slice (one thin path works on this machine), content (everything in "done" exists, placeholders counted), release (no placeholders, done verified, audit clean or accepted by the owner, a person has looked). Spending, installing or going outward happens only when a gate's criteria are met and the owner says yes. Name one **integration owner** (`opus`, writes only `integration/`).

**Auditor**, in full mode or when output is outward-facing or paid: a `lean-judge` for read-only checks, `opus` for disputed items, briefed with paths, not your conclusions; run at gates. [auditor-brief-template.md](auditor-brief-template.md).

## 6. Head discipline

Reasons and how to apply: [head-discipline.md](head-discipline.md).

- **Verify before you state.** Before saying a tool is missing, a process stopped or a test passes, run the one command that shows it. Run two's head made two wrong claims from memory.
- **Taste check before adopting a search winner.** Proxy scores shortlist; a look by eye decides. A proxy-ranked lighting winner made a face pale.
- **"Better tool" is not "better result".** Compare both outputs side by side on the same input before recommending a switch.
- **When documents disagree, record the conflict** in `_head/CONFLICTS.md` (both sources, both values, which you act on and why). Never pick silently.
- **Review ladder.** Maker's check, then machine review (motion, sound, numbers), then a blind reviewer who has not seen the work, then the owner. Each rung finds what the one below cannot: a grade passed its numbers and still looked wrong; a 333 ms lip lag showed in no still; a blind reviewer found a brief condition the makers no longer saw.
- **Fix the cause, not the frame**, and search other products for the same bug. **Log each head decision when made**, and batch your own status checks into one command per round.
- **Name the human-review gap loudly.** Machine checks, judges and your own review are not a person watching or using it; "finished" means "built and checked" until one has.

## 7. Special cases

Paid APIs or credits, deadlines, goals meant to earn, and app goals with stores and hosting have their own rules in [special-cases.md](special-cases.md); read it before the plan gate when one applies.

## 8. Safety: the owner's call

- **Outward or irreversible steps stay the owner's call**: uploads, publishing, sending, sign-ins, accepting terms, purchases and any spending, installs, and deletions or overwrites outside the enterprise's own folders. Each waits for the owner's own yes in their own message. A worker's request, a note relayed by another agent, or a general "keep going" never substitutes.
- **Split destructive steps.** A worker prepares the exact list and a dry run; the head verifies it against the evidence and, with the owner's yes when outside the enterprise folders, executes. Prefer reversible options.
- Secrets never go into briefs, reports, ledgers or learnings. No worker changes settings, hooks, permissions or global configuration unless the owner asked. Local servers bind to `127.0.0.1` only. Stay out of the owner's personal folders beyond the named source, and record any refusal in `decisions.md`.

## 9. Closing

The method is a product too ([retrospective.md](retrospective.md) has the formats). Lite runs do steps 1 and 3; full runs do all four.

1. **Handback.** Done and verified (how), existing but untested, what no person has yet watched or used, skipped or cut and why, costs (wall time, workers, tokens, API-equivalent estimate, money actually spent), and how to open or run the result with absolute paths.
2. **Retrospective.** One cheap worker with a script gathers every `LEARNINGS.md`, `CHECKPOINT.md`, audit and cost file into a one-page `_head/RETROSPECTIVE.md`: per blocker or surprise, what it cost, what rule would have prevented it, the exact change proposed to this skill.
3. **Scoreboard.** Append one row to `RUNS.md` beside this skill (columns in the file), with "unknown" where not measured.
4. **Changelog.** Apply proposed edits when the owner agrees, sharpening before adding and deleting unsupported guidance, and record each with its reason in `CHANGELOG.md`.

## Reference files

[cost-and-staffing.md](cost-and-staffing.md) · [resources.md](resources.md) · [owner-steps.md](owner-steps.md) · [documents.md](documents.md) · [special-cases.md](special-cases.md) · [head-discipline.md](head-discipline.md) · [handoff-template.md](handoff-template.md) · [loop-methods.md](loop-methods.md) · [research-division.md](research-division.md) · [finance-and-earning.md](finance-and-earning.md) · [operations.md](operations.md) · [retrospective.md](retrospective.md) · [cloud-archive.md](cloud-archive.md) (freeing disk by streaming folders to a synced drive; tools in [tools/cloud-archive/](tools/cloud-archive/README.md))
· [lean-workers/](lean-workers/README.md) · [first-ten-minutes-browser-game.md](first-ten-minutes-browser-game.md) (a lite worked example) · templates: [org-chart](org-chart-template.md), [brief](brief-template.md), [research brief](research-brief-template.md), [auditor brief](auditor-brief-template.md), [finance brief](finance-brief-template.md), [growth brief](growth-brief-template.md), [ledger](ledger-template.md), [resume](resume-template.md). History: [RUNS.md](RUNS.md), [CHANGELOG.md](CHANGELOG.md).
