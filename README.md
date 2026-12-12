# Skills Shelf

Two text-only skills for turning a small brief into something you can use. One gives a narrator and an illustrator a shared timeline. The other turns selected fictional notes into a short daily update with evidence for every line.

To search a folder of notes offline and cite the original file and lines, use the [offline retrieval kit](https://cjimenz.github.io/CJIMENZ/kits/#retrieval-recipes). To try the storyboard skill, follow the [Module 05 exercise](https://github.com/CJIMENZ/ai-coffee-shop-course/blob/main/labs.md#module-05) or find another task in the [agent guide](https://github.com/CJIMENZ/CJIMENZ/blob/main/AGENTS.md).

| Choose a skill | Start with | Take away |
| --- | --- | --- |
| [Narrated storyboard](skills/narrated-storyboard/SKILL.md) | A premise, a fictional cast and a running time | A timed sequence of drawable beats, spoken lines and intentional pauses |
| [Mock daily brief](skills/mock-daily-brief/SKILL.md) | An explicit selection of anonymous mock cards | A dated brief that preserves changes, discrepancies and missing details |

## Try a skill

1. Open the skill in the table and read its worked request and sample answer. A text editor is enough for the examples.
2. In a text assistant of your choice, paste the skill body and the worked request together. Leave out the sample answer on the first pass. You can also complete the exercise on paper.
3. Compare the result against the checks at the bottom of the request. Change one input and try the variation.

For installation in a skill-aware host, copy the **whole chosen folder** from `skills/` into the host's documented skill directory, keeping its name and `examples/` subdirectory. For example, in a Codex project that uses `.agents/skills/`, place `narrated-storyboard/` there, then select `$narrated-storyboard` in a fresh session and supply a premise. Manual use also works directly from this repository. [Codex skill discovery](https://learn.chatgpt.com/docs/build-skills)

## Accounts and dependencies

Version **0.1.0**. The skills, examples and acceptance checks are plain Markdown and work offline. The optional repository check uses Python 3.8+ and its standard library. From the repository root run `python3 tests/check_examples.py`. It checks the bundled examples. Use the request's acceptance checks to evaluate a new answer in your own words.

A hosted assistant may require its own account. Audio recording, image generation and publishing are outside the examples. The collection includes only original instructions, fictional data and a local test under the [MIT license](LICENSE). Any tools or assets you bring have their own terms.

## Companion

[Content Factory](https://github.com/CJIMENZ/content-factory) is the companion repository for building and testing the recipe behind a video.

For release review, use the [public review checklist](REVIEW.md).
