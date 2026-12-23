---
name: choose-agent-pattern
description: Pick the right shape for a job before launching agents - one worker, a sequence, side by side, maker and checker, a small panel, a handoff, or a manager with a plan - then write its stop rule, its likely failure and where the owner decides. Use when a brief or the owner says "how many agents", "more agents", "should this be a workflow", "run these in parallel", "which pattern", "orchestrate this", "have them debate it", "who should lead this", or asks about Microsoft Agent Framework, AutoGen or Semantic Kernel. Skip for what goes inside a handoff (design-agent-handoffs), for running a squad already chosen (plan-do-check-act-squad), for a whole organisation of streams (build-enterprise), and for linking agents in different products.
---

# Choose the agent pattern

Use this before the first launch, when a job might need more than one agent. It ends in a nine-line pattern card, not in a launch.
The names and warnings come from Microsoft's design guide. The mapping to Claude Code is ours.

## 1. Try to need fewer agents

Each step up adds coordination, delay and cost (F01). Questions 1 and 2 end the search if the answer is yes, unless 5 is also a yes.

1. Can a plain script do it? Write the script. Microsoft gives the same advice (F26).
2. Can one worker do it in one sitting? Use one worker, with a cap on its loops (F02).
3. Is one worker unreliable here because the brief is too complex, there are too many tools, or access must be kept apart? Now several agents are justified (F03).
4. Are there many separate, similar items? Several agents may save time.
5. Were rival attempts or different views asked for, or are they the point? Several agents are justified. Keep the number asked for if there is room. For a debate, stay at three and tell him why (F08).

If 3, 4 or 5 is a yes, go to section 2. If none is, use one worker.

"More agents" is a wish for more finished work. If the job waits on one narrow place, more workers only wait too. On our busiest day every film waited on one render queue (F32).

## 2. Pick the shape

Split the job into stages first. Then, for each stage, take the first row that fits (F18).

| Question | Shape | In Claude Code, use | Do not use when | Usual failure |
|---|---|---|---|---|
| Are the parts independent? | Concurrent | Workers side by side, or a workflow script (section 3) | Parts build on each other, change the same thing, or nobody can settle a conflict (F05) | Contradictory results, clashing files |
| Is the order fixed, each step feeding the next? | Sequential | One worker per stage, launched by the lead after checking the last output | Work must go back and repeat, or a bad early stage cannot be stopped (F04) | An early error spreads |
| Must one thing reach a clear standard? | Maker and checker | One builder, one different checker | You cannot write a pass or fail test (F09) | Endless polishing |
| Does a decision need several views argued out? | Group chat | Two or three read-only workers, run as below | Nobody can say when it is done; more than three agents (F08) | Talk without an end |
| Will the right specialist only become clear midway? | Handoff | The worker returns to the lead, who launches the specialist | You can tell from the start who should do it: just send it there (F11) | Bouncing between agents |
| Is even the route unknown? | Manager-led ("magentic") | A squad lead with a written plan and progress list | The job is simple or urgent, or likely to stall (F13) | Slow; cost is hard to predict (F14) |

A common mix is concurrent building, then one checker, then the owner.

**Rival drafts, pick one.** Concurrent makers, then one chooser who wrote none of them. Before launch, write three to five scoring tests and a tie rule. The chooser names one winner and a runner-up, with a reason per test, and does not blend them. If none passes, allow one repair round on the best, then ask.

**Panel, or "have them debate it".** Give each a different view and the same facts. The lead writes the facts sheet first, with a source and date for each price or rule; members may not add a number without a source. Round 1: each writes its view without seeing the others. Round 2: the lead passes all views round, and each answers the strongest point against it. Then the joiner, who argued no side (the lead may do it on that condition), writes one recommendation, the best objection, and what would change it. Do not settle it by counting votes: agents fed the same facts can share a mistake. Panel members change nothing except their own view file, or return text that the lead saves (F07); one worker acts afterwards.

In a handoff only one agent holds the job at a time (F10). Say who holds it now.

## 3. Workers or a workflow script?

| | Workers launched by the lead | Workflow script |
|---|---|---|
| Who decides the next step | The lead, turn by turn (F19) | The script (F19) |
| Where results go | The lead's context (F19) | The script; the lead gets the final answer (F19) |
| Good for | Few parts, judgement between them, the owner may steer | Many alike items, no decision in the middle (F34) |
| The owner's answer midway | Possible | Not possible; make each stage its own workflow (F20) |
| Limits | The app's worker limit; workflow agents do not count toward it (F24) | 16 at once by default (F21), 1,000 agent calls a run (F22) |
| If interrupted | Resume from its checkpoint file | Resumable in the same session (F23), so also save each result to disk |

Do not use a workflow for films, a shared render queue or anything the owner must steer (F34).
To start one, ask Claude for a workflow for this job; it writes the script (F38), and the Desktop app may show a card to approve the run (F37). That prompt is for whoever runs the session: do not go round it. Try two or three items first and read the results. Then run the rest, and compare the list of items with the files on disk, because a failed agent comes back empty (F36).
Not counting toward the worker limit does not make a workflow free. It still uses the allowance and the Mac.

Check room before choosing anything wide:

```
uptime
grep -o '"CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS"[^,}]*' ~/.claude/settings.json   # prints this one setting only
```

The limit can change from day to day (F31). Read it, do not remember it. No line printed means the app's default applies. `uptime` shows load; compare it with your number of cores before launching more. Run heavy steps two or three at a time through one shared limit, whatever the shape.

## 4. Write the stop rule

Every loop needs three stops, because a loop can fail in three ways, and a clock stop as well when there is a deadline. The numbers are our starting values, not documented best ones.

- **Done:** a test that can fail. "All 28 rows have a verdict and a source line", not "looks good".
- **Cap:** Concurrent, one try each and one retry for a failed part. Sequential, one retry per stage. Maker and checker, 2 rounds. Panel, 2 rounds. Handoff, 3 transfers, and never back to the same agent without new facts. Manager-led, 10 rounds.
- **Stalled:** two rounds with nothing new on disk. Stop and say what is missing.
- **Clock:** a round cap does not stop a slow worker. If the owner gave a time, write it in CAP, with an earlier time when the joiner starts with whatever has arrived. If the time is already close, run one round and say so.

Say in advance how many parts are enough. Rival drafts: go on with those that arrived, at least two, and say who is missing. Panel: both main sides must be present; name a missing third view in the answer. Sorting or checking a list: every item counts, so a missing one means not done.
Then say what happens at the cap: send the best version with its faults listed, or ask a person (F09). Microsoft's manager-led example also has separate stops for rounds, stalls and new plans (F29).

Between stages, the lead opens the output and checks it before the next launch. If it fails: retry once, ask, or halt (F15).

## 5. Place the owner's decision

Name the exact point, whether work must wait, and whether you need a yes or his feedback (F16).
Use `put-a-card-to-the-owner` to write the card. Save the state to disk first, end that stage, and start the next one only after his own recorded answer. Another agent saying yes is not his yes.
Keep moving only the parts that do not depend on his answer.

Write what each answer does before you ask:
- **Yes:** start the next stage from the exact file he approved. If that file changes later, ask again.
- **Changes:** one repair round on that file, then a new card.
- **No:** stop that stage and keep the work. Offer the runner-up if there is one, or ask for a new direction.
- **No answer:** it stays waiting. Silence is not a yes.

## 6. Fill in the pattern card

Put this at the top of the job's brief:

```
JOB        one line, and the file it ends in
SHAPE      e.g. concurrent, then one checker
WHY NOT ONE WORKER   the real reason
PARTS      who does what; which folder each may write in
JOINER     who combines or chooses, and by what rule; made none of the parts
DONE WHEN  a test that can fail
CAP        rounds or transfers, the clock time if there is one, and what happens at each
STALLED    what counts as stuck, and who is told
OWNER      none, or the exact point, the question, and what yes, changes and no each do
```

Example 1: 28 old jobs need sorting. Shape: concurrent, five workers, then one checker. Each writes only its own table. The joiner applies one rule for clashes: the newer dated source wins, otherwise mark "unclear". Done when 28 different job numbers each have one verdict and a source. One repair round, then list what is left. OWNER: none.

Example 2: six film scripts, one gets built. Stage 1, concurrent: six writers, one draft folder each. Stage 2: one chooser who wrote none, five scoring tests, ties go to the script with fewer new sets. Stop: one retry per missing draft, two repair rounds on the winner. Then the card to the owner: "Build shots from this script?" Stage 3 starts only on his yes, from that file. It joins the one render queue, so more builders do not speed it up.

Panel, done when: the file names one choice, the best objection and what would change it, and every number has a source.

Next: `brief-temporary-worker` for each brief, `plan-do-check-act-squad` to run a squad, `design-agent-handoffs` for what passes between them.

## Traps

- **Parts passed, whole untested.** Four fixes merged and passed 132 tests, but nobody had built or clicked them together (F33). The joiner must open the joined thing.
- **The lead as post office.** About 18% of one night's messages were routine carrying (F32). If the lead decides nothing between steps, consider a workflow.
- **Shared files.** Agents working at once can leave shared data inconsistent (F17). One writer per file.
- **Too many layers.** Workers can launch workers, three layers deep by default (F25). Say in each brief whether they may.
- **Splitting by job title.** "Researcher, writer, editor" is no reason for three agents. Split where the work separates.

## Would we use Microsoft's framework?

Not for daily work. It is a kit for building an agent program, and Claude Code already runs our workers. 
Consider it only when we are building a product that must run without Claude Code, mix model makers (F27), and save and resume its own state. It can save checkpoints to local disk (F28).
If we do, turn plan review on yourself: it is off by default in Python and on in .NET (F30). Installing it and choosing a paid model service both need the owner's yes.

## Needs the owner's yes

Installing a framework, raising any agent limit or changing settings, spending, and anything public, sent to a person or deleted. Choosing a shape does not.

## Prove it worked

Before launch: all nine lines are filled, no two parts write the same file, and DONE WHEN can fail.
After: run the DONE test on the joined result, count finished parts against planned parts, and write one line: rounds used, cap hit or not, and whether one worker would have done.

Sources, limits and dates: `references/facts.md`.
