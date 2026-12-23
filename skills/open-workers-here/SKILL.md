---
name: open-workers-here
description: Open visible Codex workers for independent tasks, choose a fitting model and reasoning effort for each, and use receipts to coordinate work and track results. Use when asked to open workers here, launch one per work item, or inspect and steer a visible worker fleet.
---

# Open Workers Here

The lead coordinates the work; the workers produce it. Use durable, user-visible Codex threads attached to this conversation. Internal helpers are not a substitute when visible workers are requested.

1. Inventory the assignments, dependencies, and existing workers before starting anything. Give one worker each distinct task, the minimum relevant context, its source of truth, exclusive write ownership, acceptance checks, and what to return. Separate shared-device slots (for example, one Mac operator at a time) and order conflicting pushes, migrations, or releases.
2. **Pick model and effort before every launch.** Follow any explicit owner choice for the task. Otherwise choose the lightest available configuration likely to finish correctly without costly rework. Consider ambiguity, code breadth, reversibility, risk and cost of failure, and whether the worker needs visual or computer-use tools. Record the rationale in one line. These are starting points, not floors or ceilings. Use the exact current launcher-supported model and reasoning setting; do not silently substitute a requested configuration.
3. **Announce the launch before opening the thread.** Tell the owner the task, selected model and reasoning effort, and current Work/Codex usage or allowance remaining, with the window (for example, 77% of weekly allowance remaining). Read the live meter when available. If a batch launches together, name every worker and its model/effort and explicitly label any shared timestamped snapshot. If the meter is unavailable, say so; do not reuse an old number as current. Record the baseline and check again at useful batch checkpoints to improve estimates. Treat account-wide movement as a batch observation, not attribution to an individual worker.
4. Open the worker through the supported visible-thread launcher. Count accepted launches, queued or unconfirmed admissions, denials, and unopened items separately. For ambiguous launch results, look up the original thread before retrying. Do not count resuming a worker as a new launch. Track reported helpers separately.
5. Stay on coordination, not routine production. Delegate research, code, tests, media and targeted QA. Check the receipts, unblock or steer the same worker, hand off its evidence instead of making the next worker repeat it, and synthesize the result the owner needs. Arrange independent review where it materially helps. Keep authorization to spend, publish, merge, migrate, or use private data separate from permission to launch.
6. Keep an auditable roster by workstream: task, thread link, requested and actual model/effort, one-line reason, environment, accepted/start/finish times, status, blocker, and evidence (test output, PR/commit, or verified artifact). Use a durable follow-up when work outlasts the turn. Report usage only when the runtime exposes it: distinguish measured input, cached input, output, reasoning tokens, and provider cost when available. Mark missing fields unknown, never zero. Keep weekly quota percentages, per-worker token receipts, and media-provider credits separate; a change in account quota is not a worker token count. Track rework and retries so comparisons reward verified outcomes, not merely low usage.

## Model and effort rubric

| Task shape | Starting choice | Examples |
| --- | --- | --- |
| Clear, small, reversible, known check | GPT-6 Luna, low or medium | Inventory, sorting receipts, concise summaries, mechanical edits, routine QA against a checklist |
| Visual / UI observation is the hard part | GPT-6.1 Terra, low or medium | Screenshot comparison, layout, browser or computer-use navigation and visual QA; confirm the selected host supplies the required tools |
| Normal implementation with reliable tests | GPT-6.2 Sol, medium; high when warranted | Feature slices, fixes and local render pipelines. Raise effort for multi-file changes, tricky debugging, integration tests or uncertain source alignment |
| Complex, ambiguous or high-consequence | GPT-6.2 Astra, usually high | Multi-system architecture, conflicting evidence, messy planning, consequential changes, harder review, high-quality synthesis |
| Exceptional uncertainty or rework cost | GPT-6.2 Astra at extra high, max or ultra **if available and justified** | Conflicting reviews, fragile integrations, difficult root-cause analysis, or independent verification with high downside. Name the reason; never use it just because it is available |

A short deterministic task can use lower effort on a strong model; important hard work can start at high effort without first running a weaker model. First fix unclear instructions, missing data, wrong permissions or broken handoffs. Increase effort or change the model if the work itself warrants it; pass the current checkpoint and tests. Compare correctness first, then time, review interventions, and measured usage over matched task types.

Example: “Open workers here, one per approved item. Use the model rubric, tell me what actually started, and bring me verified results.”
