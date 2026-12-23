# Facts behind claude-worker-types

Each line: the fact in our words, where it was read, and when. Pages change: read the page again before you rely on a line.

## files
- **F01** A type file in a project's .claude/agents/ serves that project; one in ~/.claude/agents/ serves every project. The project file wins when both use one name. [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23
- **F02** Adding or editing a type file is noticed within a few seconds and the next launch uses it, without a restart (folders added with --add-dir are an exception). [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23
- **F03** Only name and description are required. Field names are camelCase and a misspelled one is ignored with no error. [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23
- **F04** A file is skipped, with only a debug log entry, if its name is illegal, its description is missing or its YAML does not parse. [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23
- **F05** claude plugin validate, pointed at an agents folder, finds front matter that does not parse, but not a file that lacks a name. [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23

## tools
- **F06** With no tools line a type inherits every tool open to workers. For preloading, the docs say use the skills field, not a Skill entry in tools. [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23
- **F07** A background worker keeps only a published set of built-in tools, plus connector tools; others listed in tools are mostly dropped without an error. [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23
- **F08** disallowedTools with mcp__* takes away every connector tool. [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23
- **F09** Bash(git push *) in disallowedTools removes the whole shell. Blocking one command while keeping the shell takes a deny rule in settings, which also binds the main session. [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23
- **F10** On macOS a type gets Grep and Glob back only if it lists them and leaves out Bash. [page](https://code.claude.com/docs/en/tools-reference.md) read 2026-12-23
- **F11** The hand-back tool is added to a worker, where its conditions hold, even when the tools line leaves it out. [page](https://code.claude.com/docs/en/tools-reference.md) read 2026-12-23

## skills
- **F12** Each skill listed under skills is put in the worker's context in full at the start, up to 32 names. The list does not limit access: the Skill tool does that. [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23
- **F13** A skill that sets disable-model-invocation true cannot be preloaded. [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23
- **F14** A listed skill that is missing or disabled is skipped, with a warning only in the debug log. [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23
- **F15** Built-in worker types do not preload skills. [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23

## model
- **F16** Model order: the launch parameter (an alias only), then the type's model field, then CLAUDE_CODE_SUBAGENT_MODEL, then the model of whoever launched it. [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23
- **F17** A family alias such as opus follows the parent's exact version when the parent is in the same family; a full model ID in the file fixes the version. [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23
- **F18** On the Anthropic API today opus means Opus 5.6, sonnet Sonnet 5.6 and haiku Haiku 5.5. Aliases move over time; a full name pins one. [page](https://code.claude.com/docs/en/model-config.md) read 2026-12-23

## effort
- **F19** An effort parameter at launch beats the type's effort field, and the CLAUDE_CODE_EFFORT_LEVEL variable beats both. The launch parameter needs version 2.1.292 or later. [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23
- **F20** The session's chosen effort reaches a worker only when it runs on the main conversation's model. On another model, set effort in the type. [page](https://code.claude.com/docs/en/model-config.md) read 2026-12-23
- **F21** Default effort is medium for Fable 5.2, Opus 5.5 and later, Sonnet 5.5 and later, and Haiku 5.5. [page](https://code.claude.com/docs/en/model-config.md) read 2026-12-23

## start
- **F22** A worker starts fresh: it does not see the conversation, skills already used there, or files already read. [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23
- **F23** omitClaudeMd true starts the worker without the user, project and local CLAUDE.md files; managed policy files still load. Needs 2.1.271 or later. [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23

## launch
- **F24** When the main session is in auto mode, a type's permissionMode is ignored and the worker runs in auto mode too. [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23
- **F25** Worker logs are kept under ~/.claude/projects/PROJECT/SESSION/subagents/ as agent-ID.jsonl. [page](https://code.claude.com/docs/en/sub-agents.md) read 2026-12-23

## setup
- **F26** First reading we measured: catch-all about 91,500 tokens, a files-and-shell type 6,300 to 6,700, a read-only judge 3,800 to 5,700. Turn two adds about 10,000 more to any type. (our own reading, one Mac) read 2026-12-23
- **F27** Skills named in a brief were loaded 20 of 25 times; when not named, 9 of 111. (our own reading, one Mac) read 2026-12-23
