# Facts behind choose-agent-pattern

Each line: the fact in our words, where it was read, and when. Pages change: read the page again before you rely on a line.

## level
- **F01** Every step up in agent structure adds coordination, delay and cost, so use the simplest level that reliably does the job [page](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) read 2026-12-23
- **F02** One agent with tools is often the right default; it is easier to test than several, and needs a cap on its loops [page](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) read 2026-12-23
- **F03** Several agents are justified when one cannot do the job reliably because of prompt complexity, too many tools or security needs [page](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) read 2026-12-23

## sequential
- **F04** Avoid a sequence when stages could run in parallel, when a bad early stage cannot be stopped from feeding later ones, or when work must go back and repeat [page](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) read 2026-12-23

## concurrent
- **F05** Avoid concurrent agents when they build on each other's work, cannot safely change shared state together, or there is no plan for settling conflicting results [page](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) read 2026-12-23
- **F06** Avoid concurrent agents when a resource limit such as model quota makes parallel work inefficient [page](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) read 2026-12-23

## group-chat
- **F07** Agents in a group chat are typically read-only and do not change running systems [page](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) read 2026-12-23
- **F08** Avoid group chat when the manager has no objective test for done; consider keeping it to three agents or fewer [page](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) read 2026-12-23

## maker-checker
- **F09** A maker-checker loop needs clear acceptance criteria, a cap on rounds, and a stated fallback at the cap such as a human reviewer or best result with a warning [page](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) read 2026-12-23

## handoff
- **F10** In a handoff, full control passes from one agent to another, and the agents do not typically work in parallel [page](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) read 2026-12-23
- **F11** Avoid handoff when the right agent is known from the input (use a simple dispatcher), or when endless bouncing would be hard to prevent [page](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) read 2026-12-23

## manager-led
- **F12** Manager-led (magentic) fits open-ended work with no known path, where a person may want to review a full plan [page](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) read 2026-12-23
- **F13** Avoid manager-led for simple or time-sensitive work, or where frequent stalls with no way out are expected [page](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) read 2026-12-23
- **F14** Manager-led cost is the hardest to predict, because the manager iterates until its plan is viable [page](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) read 2026-12-23

## shared
- **F15** Check an agent's output before passing it on; then retry, ask for clarification or halt, so that errors do not cascade [page](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) read 2026-12-23
- **F16** Decide where a human is needed, whether it is optional or mandatory, and whether the answer is approval or feedback; save state at mandatory gates [page](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) read 2026-12-23
- **F17** Shared changeable state between concurrent agents can leave inconsistent data [page](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) read 2026-12-23
- **F18** Different stages of one job can use different patterns [page](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) read 2026-12-23

## workflow
- **F19** In a Claude Code workflow the script decides what runs next and holds the intermediate results; with subagents Claude decides turn by turn and results land in its context [page](https://code.claude.com/docs/en/workflows) read 2026-12-23
- **F20** A workflow takes no user input mid-run; for sign-off between stages, run each stage as its own workflow [page](https://code.claude.com/docs/en/workflows) read 2026-12-23
- **F21** A workflow runs up to 16 agents at once by default, fewer if fewer CPUs are available [page](https://code.claude.com/docs/en/workflows) read 2026-12-23
- **F22** A workflow run is capped at 1,000 agent calls [page](https://code.claude.com/docs/en/workflows) read 2026-12-23
- **F23** A workflow run is resumable within the same session [page](https://code.claude.com/docs/en/workflows) read 2026-12-23
- **F34** Our own advice: workflows are for alike jobs with no decisions in the middle, not for films, a shared render queue or anything the owner must steer (our own reading, one Mac) read 2026-12-23
- **F36** A workflow agent that is stopped or hits an unrecoverable API error returns null, so its slot comes back empty [page](https://code.claude.com/docs/en/workflows) read 2026-12-23
- **F37** In the Desktop app the workflow run is approved from a card showing its name [page](https://code.claude.com/docs/en/workflows) read 2026-12-23
- **F38** Claude writes the workflow script for the task; the agents' tool calls get the same permission checks as any other [page](https://code.claude.com/docs/en/workflows) read 2026-12-23

## workers
- **F24** Workflow agents and agent team teammates do not count toward the concurrent subagent limit [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23
- **F25** By default subagents can nest up to three layers below the main conversation [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23

## framework
- **F26** Microsoft's own advice is to write a function instead of using an agent when a function can do the task [page](https://learn.microsoft.com/en-us/agent-framework/overview/) read 2026-12-23
- **F27** Agent Framework agents support several model providers, including Anthropic, OpenAI and Ollama [page](https://learn.microsoft.com/en-us/agent-framework/overview/) read 2026-12-23
- **F28** Its file checkpoint storage saves to local disk and suits single-machine workflows [page](https://learn.microsoft.com/en-us/agent-framework/workflows/checkpoints) read 2026-12-23
- **F29** The Python manager-led example sets three separate stops: 10 rounds, 3 stalls, 2 plan resets; these are example values [page](https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/magentic) read 2026-12-23
- **F30** Plan review before execution is off by default in Python and on by default in .NET [page](https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/magentic) read 2026-12-23

## fleet
- **F31** The app's worker limit is a setting: we read 64 one night and 100 the next morning (our own reading, one Mac) read 2026-12-23
- **F32** One busy night: of 471 lead messages about 18% were routine carrying, and every film waited on one render queue, so more film workers would only wait (our own reading, one Mac) read 2026-12-23

## squad
- **F33** Four website fixes merged cleanly and passed 132 tests, but nobody had built or clicked them together (our own reading, one Mac) read 2026-12-23
