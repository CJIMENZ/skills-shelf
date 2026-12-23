---
name: tempest
description: Run a multi-part goal with a small team of fresh Claude workers, files on disk as shared memory, "done" only with proof, and blind order-swapped judging. Use when the user says "run this as a project", "tempest", "plan and delegate", "organise workers for", "break this into workers", or hands over a goal judged by eye or taste, that waits on slow outside steps, or that will outlast one context window.
---

# Tempest: orchestrate a goal

Goal: **$ARGUMENTS** (if blank, the user's last message).

## 0. Triage first
Can one agent solve this with a program, test, measurement or search? Do that, show the proof, stop. Teams add 58-515% token overhead and on average do not beat one agent. Continue only if quality is judged by eye, outside steps are slow, or the run outlasts one context. If the user insists, say once that one agent is cheaper and faster, then proceed.

Team size:
- Default: one strong agent plus one fresh reviewer.
- Versions to choose between, or the user insists: two builders with different style notes, then two judges (4 workers).
- More only for independent parts, one writer per file.

## 1. State on disk
`START-HERE.md` (goal, folder map, first commands) and `costs.tsv`: at 4 workers or fewer, only these. Work spanning rounds adds `STATE.md` (**versioned-handoff**) and `RECORD.md`.

## 2. Proof
Accept "done" only with evidence that exists, checked by someone other than the author. Label it "verified (how)" or "reported".

## 3. Short loops
Cheapest draft first; show the user each round; one fix per round. The builder never grades its own work. First comparison of two drafts: straight to **blind-judge-swap**, no reviewer round. Later rounds: a reviewer names defects, a builder closes exactly those, then judge again.

## 4. Work record
Each defect, gap or decision is one line in `RECORD.md` with an owner and a closure test.

## 5. User-only steps
Spending, sign-ins, installs, deletes, licences and publishing belong to the user: prepare each up to the click and list it in `USER-DECISIONS.md`. Never route around a denied permission.

## 6. Model tier
Small / mid / large (today: haiku / sonnet / opus). Set it in the agent tool's `model` field, or name it in the brief.
Small: search, mechanical checks. Mid: builds to a brief, reviews, judging. Large: design, orchestration, final review.

## 7. Companion skills
Every worker: **brief-a-worker**. Every job: **cost-tally**. Choices by taste: **blind-judge-swap**. State changes: **versioned-handoff**. At 4 workers or fewer skip **preflight**, **analyst-pass** and the cold-start test.

## 8. Closing
Hand back: verified vs reported, what no person has seen, cost per deliverable, and whether this beat one agent ("untested" without a baseline). Cheap baseline: one fresh agent, same goal and facts, no skills, lettered into the same blind judging.
