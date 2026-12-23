---
name: analyst-pass
description: After each work round, turn what went wrong into one concrete, checkable rule and a short itemised edit to the instructions. Use when the user says "analyst pass", "what did we learn", "post-mortem this round", "retro", "turn this into a rule", or after any round before the next brief.
---

# Analyst pass (after every round)

**Skip at 4 workers or fewer** (it needs a fresh agent and edits the skill pack; not worth it for a one-off build). Otherwise run by a fresh agent, not the builder.

## Inputs
The round's outputs, the work record, judge verdicts and anything the user said about the round.

## Steps
1. For each problem, break it down: **round > defect > cause > rule > check**. Stop when the check could be ticked by a worker with no context: a command, a number, or yes/no on a named file.
2. If it cannot get that far, record it as an open question. Do not invent a rule.
3. Add the rule as a **small itemised edit** (add, change or remove one line) to the relevant skill or brief template. Never rewrite a whole file: in a published study (ACE), a context fully rewritten by an LLM shrank from 18,282 to 122 tokens and accuracy fell below having no context at all.
4. De-duplicate: if a rule already covers it, strengthen that line instead of adding one.
5. Retire: if a section has not changed any result, propose removing it. A study of AGENTS.md files found removing whole sections did not change accuracy but lowered cost, and LLM-written context files raised cost 20-23% without improving success.
6. Note which existing rules the round actually used.
7. Reply in 100 words or fewer.

## Worked example
- Round: version 4 picked by two blind judges.
- Defect: the user saw a leftover element appear during a transition.
- Cause: judges saw fixed still frames only.
- Rule: judge every transition in motion before calling it final.
- Check: a strip of frames every 0.25 s around each transition; question "is anything from the previous scene still visible?"

## Limits
Whether these edits make later runs better is not measured by this skill. Test with a with/without comparison (blind-judge-swap) before trusting it.
