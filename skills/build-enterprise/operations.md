# Operations (full mode only)

In lite mode you keep `ops/STATE.md` and `ops/RESUME.md` by hand (a few lines: gate, who is running, what is done, what is next, what the owner owes). Move to full mode when there are many workers or hours of run time.

In full mode, a standard-tier worker writes small scripts into `ops/scripts/` once and steps back; afterwards you run one refresh command after each report. Scripts regenerate everything from raw records, so nothing is kept in sync by hand.

You record raw facts in `ops/inbox/`: each worker's exact brief with division, model and effort before dispatch; every later message; its final report and usage (tokens, duration) on return. The scripts produce:
- **LEDGER.md**: every worker, division, parent, model, effort, brief, status, files written (from a listing or transcript, not the worker's claim), report. [ledger-template.md](ledger-template.md).
- **USAGE.md**: tokens per worker, division and model, an API-equivalent cost estimate from prices read from the provider's pricing page with date and source in `ops/PRICES.md` (never from memory; labelled an estimate, not money spent, on a subscription), burn rate, projection, a ranking by cost per deliverable, and a staff-versus-builder split.
- **Transcripts** copied as soon as a worker finishes (temporary directories get wiped).
- **STATE.md** (one screen: gate, divisions, blockers, owner queue, spend, latest decisions) and **RESUME.md** ([resume-template.md](resume-template.md)).
- **Guard**: disk floor (against the largest planned install or render, counting the enterprise's own caches, clones and mirrors), usage-window floor and worker-count checks, run before each wave; near a floor, dispatch a few at a time. At a floor, stop dispatching and checkpoint.

Budget behaviour: prefer the cheaper model; checkpoint before large waves; when usage is nearly gone, stop dispatching, tell running workers to write a checkpoint, make RESUME.md accurate, and tell the owner where things stand.

Not captured by transcripts: out-of-band calls (web-fetch summariser model, permission classifier) and web searches may be missing from totals. Say so in USAGE.md rather than presenting totals as complete (run one under-counted 126 searches).
