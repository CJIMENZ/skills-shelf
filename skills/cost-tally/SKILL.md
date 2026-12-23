---
name: cost-tally
description: Keep a manual tally sheet of what each agent job cost, summed per deliverable, so a team run can be compared with a single agent. Use when the user says "cost tally", "how much did this cost", "tokens per deliverable", "was the team worth it", or at the end of every worker job and every run.
---

# Cost tally (manual sheet)

## Why
Without a line per job, nobody can say whether extra workers paid off. Published work found multi-agent setups use 58-515% more tokens.

## What data you actually have
Workers cannot see their own token use; do not ask them. The orchestrator sees, per finished worker, the agent tool's usage line: **one total token count and a duration** (in milliseconds; divide by 1000 for the `seconds` column). There is no reliable in/out/cache split. If your client shows nothing, write `n/a`; never guess. Your own (orchestrator) tokens are usually not shown: write `n/a`.

## Steps
1. Keep `costs.tsv`, tab-separated, header once:
   `deliverable<TAB>worker<TAB>total_tokens<TAB>seconds<TAB>verdict`
   Name judge rows `judge-<n>`. Verdict is one of `kept`, `discarded`, `pending` (not judged yet) or `overhead` (the orchestrator's own row).
2. After each worker returns, copy the totals from its usage line into one row.
3. Sum at the end with the script beside this file:
```bash
awk -f cost_sum.awk costs.tsv
```
   Per deliverable it prints the token total and the seconds total, **each with its own count of `n/a` rows**, the judging share (workers named `judge...`) and the share spent on `discarded` rows. A total with `n/a` rows is a floor, not the full figure. If no token cell is a number it prints `cost unknown`.
4. Money: only with the current published price, labelled "list-price equivalent". Subscription users are not billed per token.
5. Report: cost per kept deliverable, judging share, discarded share, and the `n/a` counts.
6. A single-agent baseline for the same task, if one exists, goes beside the team total. Without one, say "no baseline run".

Filled example and its output:
```
deliverable	worker	total_tokens	seconds	verdict
csvsum	build-A	28213	44	kept
csvsum	build-B	28521	43	discarded
csvsum	judge-1	35157	n/a	kept
csvsum	judge-2	34608	n/a	kept

csvsum	126499 tokens (0 of 4 rows n/a)	87 s (2 of 4 rows n/a)	judging 55%	discarded 23%
```

## Limits
Totals may include cache reads, so they overstate effort. This sheet measures cost, not value.
