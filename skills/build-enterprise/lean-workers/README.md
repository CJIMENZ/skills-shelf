# Lean worker types (the default worker)

Three agent definitions ship in this folder: `lean-builder` (local files and shell), `lean-researcher` (web search and fetch), `lean-judge` (read files and images, write one verdict). Each starts with about 6,000 tokens of context, against about 91,000 for a general-purpose worker (run two: 27 lean workers mean 5,788, 73 general-purpose mean 90,975; 15.7x). That start is re-read every round, so it is the biggest single lever on worker cost.

## Install at project level (with the owner's yes)

Installing is the owner's call: ask once, in the intake message. With a yes, from the project folder (the session's working directory):

    mkdir -p .claude/agents && cp <the folder this file is in>/lean-*.md .claude/agents/

This affects only that project and is undone by deleting the three files. Personal level (`~/.claude/agents/`, all projects) is the owner's own step.

If the skill is installed elsewhere (another folder or a plugin), copy from that folder's `lean-workers/` instead. If the session is not in a project folder, use the enterprise folder's parent as the project.

Check from the head session, not from a worker (a worker's type list may be fixed when it was spawned): look for the three types in the Agent type list. Folders added with `--add-dir` are not scanned for agents.

## Wait limit and fallback
- Do not hold the first wave for the install. Until the types load, "lean by default" means the cheapest loaded type with the tools the job needs: `web-fetch` for page reads, otherwise general-purpose at `haiku` with the frugal brief. Keep waves small while workers are expensive.
- After the yes and the copy, look again after a minute and after two. Still missing: carry on with the fallback and offer the owner a restart at the next gate. A restart drops the head's context; checkpoint and update RESUME.md first, and the new session resumes from it.
- No yes by the end of the first wave: carry on with the fallback and ask once more at the plan gate.

## Trade-off

No connectors, browser, computer use, skills, ToolSearch, sub-workers or SendMessage. The researcher has no shell; the judge cannot run code. Jobs that need those use a general-purpose worker, and its brief says why.
