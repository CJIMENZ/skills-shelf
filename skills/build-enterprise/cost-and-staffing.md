# Cost and staffing

Source: measurements from the first enterprise run (148.6M tokens, 28 workers). Money figures are left out; price your own runs from the provider's current list.

## What the measurements say
- 94.5% of tokens are cache reads of re-read context, but cache writes cost more per token; rounds, not output, are the cost. Each tool round re-reads the whole context.
- Every general-purpose worker starts with a base of about 90k tokens (connector and skill inventory, tool schemas) that it does not use; that base was 53% of all reads. A brief cannot shrink it; a lean agent type can: measured at about 6,000 tokens (5,790 to 6,158 across three lean-builder workers) against 88,500 to 93,000 for ten general-purpose workers; one lean operations worker finished four scripted jobs in 34,000 tokens.
- 78% of tool rounds made a single call. Telling a worker to batch independent steps into one script halved tokens on a controlled task (430k to 206k, same correct answers).
- Splitting a task into two staged workers was worse (+43%) because each new worker pays a fresh base. Splitting pays only for long workers (past about 38 rounds with a heavy base; past about 15 with a lean one), handing over through a file.
- Opus was 64% of spend at twice Sonnet's price, much of it on mechanical work. Effort is a small lever (thinking was about a third of Opus output); tier is the big one.
- Large tool results are carried for every later round: directory listings, whole-file reads, schema loads and search dumps were the biggest single costs.
- Staff functions (research, finance, operations, audit, skill writing) were about 41% of spend in run one; in run two process work was 26% of worker spend. Every mid-flight message to a worker adds rounds, and so cost.

## Default staffing table
| Work | Worker type | Model / effort (Agent call `model`) |
|---|---|---|
| File shuffling, installs, counting, grep, formatting, environment check, simple collection | `lean-builder` (or a built-in narrow type) | `haiku`, low |
| Lookup and source collection | `lean-researcher` | `haiku` or `sonnet`, low to medium |
| QA, audits, rubric scoring, blind judging | `lean-judge` | `sonnet`, medium (`opus` only for disputed items) |
| Research strands, docs, scripts with a known recipe, ops, build against a contract | `lean-builder` or general-purpose if connectors are needed | `sonnet`, medium |
| Design, contracts, synthesis across many sources, ambiguous engineering, final integration | `lean-builder` (general-purpose only if it needs a connector or browser) | `opus`, medium; high only after a first attempt failed |
| Head | main session | keep its own context lean; batch notifications |
Tiers: smallest = `haiku`, standard = `sonnet`, strongest = `opus`; lean types have no fixed model, so the call's `model` decides. Effort is set in the agent definition's `effort` field where supported; if it cannot be set per call, ignore it. Never `opus` for orientation reads or installs. Never more than one strongest-tier worker on work that a cheaper one already did half of.

## Rules for every brief
Paste this paragraph at the top:

> FRUGAL PROTOCOL. Every tool round re-reads your entire context, so rounds are the cost. Do not explore when the task is specified. Put all independent steps in ONE call (one script or one parallel batch) that does the work and writes results to files; print at most 10 lines. Never read a whole large file or dump a directory or JSON: use grep, head, jq, or Read with offset/limit, and save long output to a file first. Do not re-read what you wrote. Stop the moment the deliverable file exists. For any job over about 10 rounds, keep a short CHECKPOINT.md (done / next / key paths) so a replacement can resume. Final reply: three lines, with details in the file.

- A brief that names exact paths and facts saves orientation rounds (each about 100-300k tokens); brief length is not the cost.
- Write one shared digest (repo map, price page, rules summary) once and point briefs at it instead of letting every worker re-read the source.
- Do not resume a worker when a fresh one plus a digest will do; each resume re-reads the old context.
- Cap tool results: redirect to a file, then head/grep/jq; load several tool schemas in one call; look at one contact sheet, not twenty images.

## Head habits
Record each worker's tokens when it returns; rank by cost per deliverable after every few reports; weigh each new worker against runway ("this hire shortens runway from about X to Y"); a Finance stop rule can pause hiring. Workers that spend many rounds before their first write need a tighter brief, not more of the same.

## Planning yardstick (run two)
Use these shapes when estimating a plan. Recompute from your run's own ledger once one exists, and label any money figure "API-equivalent estimate at list prices, not a bill".
- Whole run: 104 agents (head plus 103 workers), 347.6M tokens; cache reads 94.6% of tokens, output under 1%.
- Starting context: general-purpose mean 90,975 tokens (88,320 to 93,656); lean types mean 5,788 (3,924 to 6,637).
- Mean cost per worker: general-purpose about six times lean (tasks differ; not a controlled comparison).
- The head itself: 14.7% of the run's cost. Strongest-tier model: about 58% of cost.
- The dearest single workers were general-purpose builders and an auditor; the five dearest were 30% of the run.
