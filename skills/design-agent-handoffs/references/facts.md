# Facts behind design-agent-handoffs

Each line: the fact in our words, where it was read, and when. Pages change: read the page again before you rely on a line.

## One agent or more
- **F01** Start with the simplest design that works and add agents only when needed; agentic systems usually pay in time and cost for better results. [page](https://www.anthropic.com/engineering/building-effective-agents) read 2026-12-23
- **F02** In Anthropic's own data, multi-agent systems used about 15 times the tokens of a chat and single agents about 4 times, so the task must be worth it. [page](https://www.anthropic.com/engineering/multi-agent-research-system) read 2026-12-23
- **F03** Poor fit: work where every agent needs the same context or the parts depend on each other, which includes most coding. Good fit: heavy parallel work, more information than one context holds, many complex tools. [page](https://www.anthropic.com/engineering/multi-agent-research-system) read 2026-12-23
- **F04** Independent subagents running together take about as long as the slowest one, not the sum of all. [page](https://code.claude.com/docs/en/agent-sdk/subagents.md) read 2026-12-23

## The brief
- **F05** Each subagent needs an objective, an output format, guidance on tools and sources, and clear boundaries; short vague instructions led agents to repeat each other's work or leave gaps. [page](https://www.anthropic.com/engineering/multi-agent-research-system) read 2026-12-23
- **F06** Apart from a fork, a subagent must be given the file paths, error messages and decisions it needs in its prompt. [page](https://code.claude.com/docs/en/agent-sdk/subagents.md) read 2026-12-23
- **F07** A subagent gets its own system prompt and the launch prompt, not the parent's conversation history. [page](https://code.claude.com/docs/en/agent-sdk/subagents.md) read 2026-12-23

## Effort
- **F08** Agents judge effort badly, so Anthropic's research system wrote it into the prompt: simple fact-finding 1 agent with 3 to 10 tool calls, a comparison 2 to 4 subagents with 10 to 15 calls each, complex research more than 10 with divided duties. [page](https://www.anthropic.com/engineering/multi-agent-research-system) read 2026-12-23
- **F09** An SDK agent definition can cap turns with maxTurns; at the cap the output comes back marked partial and the agent can be resumed (the marking needs Claude Code 2.1.246 or later). [page](https://code.claude.com/docs/en/agent-sdk/subagents.md) read 2026-12-23

## The handoff
- **F10** Have subagents save their work outside the conversation and pass back a light reference; this avoids losing detail through retelling and saves tokens. [page](https://www.anthropic.com/engineering/multi-agent-research-system) read 2026-12-23
- **F11** A subagent may use tens of thousands of tokens but hand back only a condensed summary, often 1,000 to 2,000 tokens. [page](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents) read 2026-12-23
- **F12** Only a subagent's final message goes back to the parent; its tool calls and their results stay inside it. [page](https://code.claude.com/docs/en/agent-sdk/subagents.md) read 2026-12-23
- **F13** For a pass or fail feature list, Anthropic settled on JSON because the model was less likely to wrongly change or overwrite it than Markdown, and let agents change only the passes field. [page](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) read 2026-12-23
- **F14** In Anthropic's three-agent harness the agents communicated through files: one writes, the other reads and answers in that file or a new one. [page](https://www.anthropic.com/engineering/harness-design-long-running-apps) read 2026-12-23
- **F15** The Agent SDK can validate an agent's final output against a JSON Schema and re-prompt on a mismatch; past the retry limit the result is an error, not data. [page](https://code.claude.com/docs/en/agent-sdk/structured-outputs.md) read 2026-12-23
- **F16** Keep output schemas small and shallow, and make a field optional when the task may not be able to fill it. [page](https://code.claude.com/docs/en/agent-sdk/structured-outputs.md) read 2026-12-23

## Checking
- **F17** Before each chunk of work the builder and the evaluator agreed what done meant and how it would be verified. [page](https://www.anthropic.com/engineering/harness-design-long-running-apps) read 2026-12-23
- **F18** Separating the judge from the builder helps, though the judge is still inclined to be generous; making a separate judge sceptical is easier than making a builder critical of itself. [page](https://www.anthropic.com/engineering/harness-design-long-running-apps) read 2026-12-23
- **F19** The evaluator used the running app as a user would, and each criterion had a hard threshold; one miss failed the chunk and sent back detailed feedback. [page](https://www.anthropic.com/engineering/harness-design-long-running-apps) read 2026-12-23
- **F20** With a stronger model the evaluator moved to one pass at the end; it was needless overhead for tasks the builder did reliably alone, and still useful at the edge of its ability. [page](https://www.anthropic.com/engineering/harness-design-long-running-apps) read 2026-12-23
- **F21** For agents that change things over many turns, judge the final state, with checkpoints for complex work, rather than every step taken. [page](https://www.anthropic.com/engineering/multi-agent-research-system) read 2026-12-23

## Resuming
- **F22** Agents that tried to do everything at once ran out of context midway and left half-built, undocumented work for the next session to guess at. [page](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) read 2026-12-23
- **F23** Leave a clean state after each change: a descriptive git commit and a progress file, so bad changes can be reverted. [page](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) read 2026-12-23
- **F24** A fresh agent gets a clean slate that compaction does not give, but only works if the handoff file holds enough state; it also adds tokens, delay and complexity. [page](https://www.anthropic.com/engineering/harness-design-long-running-apps) read 2026-12-23
- **F25** A resumed subagent keeps its full history, including earlier tool calls and results. [page](https://code.claude.com/docs/en/agent-sdk/subagents.md) read 2026-12-23
- **F26** A saved session holds the conversation, not the state of the files. [page](https://code.claude.com/docs/en/agent-sdk/sessions.md) read 2026-12-23
- **F27** Passing the captured results into a fresh session is often sturdier than moving transcript files between machines. [page](https://code.claude.com/docs/en/agent-sdk/sessions.md) read 2026-12-23
- **F28** A foreground subagent cut off by a rate limit, overload or server error returns any text it had, with a note that it did not finish. [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23

## Limits
- **F29** By default subagents can nest three layers deep and up to 64 can run at once; both have environment-variable limits. [page](https://code.claude.com/docs/en/agent-sdk/subagents.md) read 2026-12-23

## Our own runs
- **F30** A full worker starts at about 125,000 tokens before any work and hands over at 300,000. (our own reading, one Mac) read 2026-12-23
- **F31** On one busy night finished results ran at about 1 to 2 per active worker per hour, and the app refused launches at 64 running. (our own reading, one Mac) read 2026-12-23
- **F32** About 18 percent of the lead's 471 messages that night were routine carrying between workers. (our own reading, one Mac) read 2026-12-23
- **F33** In one job all 17 parts passed alone but the joined result missed its speed target. (our own reading, one Mac) read 2026-12-23
