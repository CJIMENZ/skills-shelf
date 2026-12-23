# Worked example (lite): the first ten minutes

`/build-enterprise to: build a small browser game` (about 2 hours, one Mac). The point is how little organisation this needs.

**Minute 0-1.** Size check: two outputs can proceed in parallel (engine and content), so a small team is justified, but not a large one. Lite mode, worker budget "about 6 workers". Write `_head/INTAKE.md` and hand-write `ops/STATE.md` and `ops/RESUME.md`. Message to the owner, once:

> Goal: a single-player browser game. Done means `integration/index.html` runs from a local server on this Mac with a title screen, one core mechanic, three short levels, win and lose states, keyboard controls, mutable sound. Limits I'll assume: work only in `./enterprise-game/`, no spend, no global installs, no publishing, free assets only. Need from you (defaults in brackets, I am starting now): theme [none], local npm installs OK [yes, project-local], usage I may spend [stop and checkpoint at 3M tokens].

**Minute 1-3, one message, three cheap workers** (`lean-builder`, smallest tier, low): the reality check (`_head/ENVIRONMENT.md`: node/npm or python, whether global installs are writable, a browser, free disk, whether workers can spawn workers, where tools really are installed); a requirements scout (canvas or DOM; browser audio-autoplay and `file://` limits, so "done" becomes "runs from a local server" and audio starts on the first key press); and one standard-tier research worker for the practice, craft and how-to-make-one questions, two pages of decisions for the build leads, not five strands.

**Minute 3-6.** Reports arrive; act on each. One strongest-tier worker writes three contracts into `contracts/` (`level-format.md`, `asset-manifest.md` with `PLACEHOLDER_*` names, `game-api.md`: init, update(dt), render(ctx), events). You sign them off. Shared assumption labelled in every brief: `ASSUMPTION (unverified): plain Canvas 2D, no engine library`; the research synthesis decides it, and one correction goes to everyone if it changes.

**Minute 6-10.** Two build workers start together against the contracts (gameplay and levels, standard/strongest as the judgement needs; assets and shell on a cheaper tier with placeholders first). Gate 2 is defined: one level playable from the local server with placeholder art, before anyone widens. Auditor and Finance are not staffed: nothing paid or outward-facing, and nothing exists to audit yet. Ledger: 6 workers, 3 done, 3 running.

**What the head did not do:** open a source file, choose a sprite, write game code, or add a worker without a named output only it produces.
