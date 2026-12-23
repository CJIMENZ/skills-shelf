# Skills Shelf

24 skills you can hand to an AI agent: think a problem through, lead and check other agents, judge a video idea before you make it, and publish with a way back. Two of them, the narrated storyboard and the mock daily brief, come with worked fictional examples and are the easiest place to start.

In these files "the owner" means you, the person whose yes counts, and "the lead" means the session in charge. Numbers and "traps already hit" come from our own runs on one Mac. Yours will differ.

To search a folder of notes offline and cite the original file and lines, use the [offline retrieval kit](https://cjimenz.github.io/CJIMENZ/kits/#retrieval-recipes). To try the storyboard skill, follow the [Module 05 exercise](https://github.com/CJIMENZ/ai-coffee-shop-course/blob/main/labs.md#module-05) or find another task in the [agent guide](https://github.com/CJIMENZ/CJIMENZ/blob/main/AGENTS.md).

### Thinking it through

| Choose a skill | Start with | Take away |
| --- | --- | --- |
| [Jinx](skills/jinx/SKILL.md) | A vision that is still fuzzy | One friendly proposal at a time until the intent is clear |
| [Rubber duck with AI](skills/rubber-duck-with-ai/SKILL.md) | An unfamiliar problem and a need to talk | Your thoughts in order, before you choose a tool |
| [Unravel](skills/unravel/SKILL.md) | A conversation that wandered off | The live goal and the exact next step |
| [Question, then improve](skills/question-then-improve/SKILL.md) | A tool, routine or workstream that keeps running | An honest answer on whether it should exist, and one to three fixes |

### Leading agents

| Choose a skill | Start with | Take away |
| --- | --- | --- |
| [Choose agent pattern](skills/choose-agent-pattern/SKILL.md) | A job that might need more than one agent | A nine-line card with the shape and the stop rule |
| [Plan, do, check, act squad](skills/plan-do-check-act-squad/SKILL.md) | One job with separate parts | One joined result, checked by someone who did not build it |
| [Create manager](skills/create-manager/SKILL.md) | A workstream that needs a manager | A scoped handoff, checked for existing owners first |
| [Open workers here](skills/open-workers-here/SKILL.md) | A list of independent tasks in Codex | Visible workers with a fitting model and receipts |

### Briefs and handoffs

| Choose a skill | Start with | Take away |
| --- | --- | --- |
| [Design agent handoffs](skills/design-agent-handoffs/SKILL.md) | Work that passes between two or more agents | A contract, a results file and a verdict file, with a checker |
| [Hand over a worker](skills/hand-over-a-worker/SKILL.md) | A worker that is nearly full or stopped | A checkpoint page a fresh worker can start from |
| [Claude worker types](skills/claude-worker-types/SKILL.md) | A narrow job that keeps coming back | A Claude Code agent file that starts small, and a check on it |
| [Put a card to the owner](skills/put-a-card-to-the-owner/SKILL.md) | A decision only one person can make | One question under 120 words, with both sides and the undo |

### Checking and learning

| Choose a skill | Start with | Take away |
| --- | --- | --- |
| [Independent check](skills/independent-check/SKILL.md) | A finished job someone else made | Use as is, use after these fixes, or do not use |
| [Apply-ready change](skills/apply-ready-change/SKILL.md) | A change to files you may not touch | A tested set that goes in, and out, with one command |

### Scheduled jobs

| Choose a skill | Start with | Take away |
| --- | --- | --- |
| [Claude hooks and timers](skills/claude-hooks-and-timers/SKILL.md) | Something that should run by itself | A draft hook or timer, and what would stop it |

### Stories and video

| Choose a skill | Start with | Take away |
| --- | --- | --- |
| [Narrated storyboard](skills/narrated-storyboard/SKILL.md) | A premise, a fictional cast and a running time | A timed sequence of drawable beats, spoken lines and intentional pauses |
| [Scripts before renders](skills/scripts-before-renders/SKILL.md) | A pile of video ideas | Blind scores, and the few scripts worth filming |
| [Neon Relay video](skills/neon-relay-video/SKILL.md) | A scene built in a game engine | A cut that switches between the engine and photoreal AI footage |
| [Background music](skills/background-music/SKILL.md) | A narrated cut | An instrumental bed that stays under the voice |
| [YouTube API upload](skills/youtube-api-upload/SKILL.md) | An approved cut and your own uploader | A private-only pre-flight check and a safe way to resume |
| [Content recipe](skills/content-recipe/SKILL.md) | A finished video | A page someone else can rebuild it from |

### Websites and worlds

| Choose a skill | Start with | Take away |
| --- | --- | --- |
| [Vercel preview, then promote](skills/vercel-preview-then-promote/SKILL.md) | A site change to review online | The reviewed build live, and a way back |
| [Zone for a web world](skills/zone-for-a-web-world/SKILL.md) | One place in a three.js world | A folder of models that passes two checkers |

### Daily notes

| Choose a skill | Start with | Take away |
| --- | --- | --- |
| [Mock daily brief](skills/mock-daily-brief/SKILL.md) | An explicit selection of anonymous mock cards | A dated brief that preserves changes, discrepancies and missing details |

### By someone else, and worth having

**Grill Me** is by Matt Pocock and is not copied here. It interviews you about a plan until the open questions are settled. Get it from its home, [mattpocock/skills](https://github.com/mattpocock/skills), under his MIT license. Jinx, above, is our gentler take on the same need.

## Try a skill

1. Open the narrated storyboard or the mock daily brief and read its worked request and sample answer. A text editor is enough for the examples.
2. In a text assistant of your choice, paste the skill body and the worked request together. Leave out the sample answer on the first pass. You can also complete the exercise on paper.
3. Compare the result against the checks at the bottom of the request. Change one input and try the variation.

For installation in a skill-aware host, copy the **whole chosen folder** from `skills/` into the host's documented skill directory, keeping its name and everything inside it. For example, in a Codex project that uses `.agents/skills/`, place `narrated-storyboard/` there, then select `$narrated-storyboard` in a fresh session and supply a premise. Manual use also works directly from this repository. [Codex skill discovery](https://learn.chatgpt.com/docs/build-skills)

In Claude Code, copy the folder to `~/.claude/skills/`:

```bash
git clone https://github.com/CJIMENZ/skills-shelf.git
mkdir -p ~/.claude/skills
cp -Rn skills-shelf/skills/jinx ~/.claude/skills/
```

`-n` keeps a skill you already have under the same name. Skills point to each other by name; each one works alone, so copy the others only if you want them. Some of the names they mention are not on this shelf yet.

## Before you trust one

- **Read a skill before you use it.** Several bring scripts, and an agent will run them.
- **One changes files once you allow it:** `apply-ready-change` swaps in the files you name. It starts with a dry run and keeps a backup. No skill here carries a standing approval.
- **Some touch live services with your own sign-in:** `vercel-preview-then-promote` and `youtube-api-upload`. The second has a tested pre-flight check, but no upload has been made with its steps yet.
- **Some cost money at another company** if you use its service: `neon-relay-video` and `background-music`.
- **Not everything is proven.** `content-recipe` has not had a full rebuild run from it, and `claude-worker-types` has not been tried on a preloaded skill.

## Accounts and dependencies

Version **0.2.0**. The two example skills are plain Markdown and work offline. Most others are Markdown with small scripts for Python 3.9+ or `bash`; many were written for a Mac. `youtube-api-upload` needs `ffmpeg`, and `zone-for-a-web-world` needs Node.js. Nothing is installed for you.

The repository checks use Python 3.9+ and its standard library. From the repository root run `python3 tests/check_examples.py` for the bundled examples and `python3 tests/check_skills.py` for every skill's name, description, links and index entry. They check form, not whether an answer is good. Use the request's acceptance checks to evaluate a new answer in your own words.

A hosted assistant may require its own account. The collection is original work under the [MIT license](LICENSE). Any tools or assets you bring have their own terms.

## Companion

[Content Factory](https://github.com/CJIMENZ/content-factory) is the companion repository for building and testing the recipe behind a video.

For release review, use the [public review checklist](REVIEW.md).
