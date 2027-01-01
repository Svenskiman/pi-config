# Pi config

My setup for [Pi](https://github.com/earendil-works/pi). It lives in `~/.pi/agent`
and holds my settings, agents, permission rules, skills, prompts and a couple of
small extensions.

## How I use it

I run Pi inside [Herdr](https://herdr.dev). The main session is an orchestrator:
it plans, writes a short plan file for anything non-trivial, and hands the actual
work to subagents. Each subagent runs in its own Herdr terminal, so I can watch
what it is doing. The rules for the orchestrator are in `AGENTS.md`.

Subagents come from my fork of
[pi-herdr-subagents](https://github.com/Svenskiman/pi-herdr-subagents), which I
keep cloned at `~/pi-herdr-subagents`.

## Agents

| Agent | Model | Job |
|---|---|---|
| worker | NemoChonk Nano | Makes changes in its own git worktree under `~/.pi/worktrees` |
| scout | NemoChonk Nano | Reads code and reports back, changes nothing |
| reviewer | Claude Opus (via claude-bridge) | Reviews plans and diffs |
| researcher | NemoChonk Nano | Web research |

Definitions are in `agents/`. Subagents don't load my global `AGENTS.md` or skills,
only their own instructions and the project they work in.

## Packages

From `settings.json`:

- `pi-permission-system` - permission rules
- `pi-herdr-subagents` - subagents in Herdr (my fork, loaded from a local clone)
- `pi-web-access` - web search and page fetching, pointed at my local SearXNG
- `pi-llm-wiki` - a personal wiki the agent reads from and writes to
- `pi-open-artifacts` - documents, diagrams and pages I can open and edit
- `graphify` - turns a codebase into a knowledge graph
- `pi-claude-bridge` - Claude models through my Claude subscription
- `rpiv-ask-user-question` - lets the agent ask me multiple-choice questions

## Extensions

- `filechanges` - tracks every file Pi edits or creates, with commands to review
  or revert them
- `spark-metrics` - exposes token and request metrics for Prometheus

## Models

Local models run on my DGX Spark (`keats`) and are set up in `models.json`.
The default is NemoChonk Nano.

| Model | Context | Notes |
|---|---|---|
| NemoChonk Nano 95B | 512k | Default |
| DeepSeek V4.1 Flash | 1M | EXL3 1.55 bpw |
| DeepSeek V4 Flash | 384k | EXL3 3.0 bpw |
| Qwen3.8 Flash Next | 262k | NVFP4 experts, abliterated |
| Qwen3.8 27B | 262k | NVFP4, SGLang |
| Qwen3.5 122B | 262k | INT4 AutoRound |

Only one of these is loaded at a time.

## Setting it up on a new machine

1. Clone this repo to `~/.pi/agent`.
2. Clone `pi-herdr-subagents` to `~/pi-herdr-subagents` and run `npm ci` there.
3. Create the files that aren't in the repo:
   - `web-search.json` with `{ "searxngBaseUrl": "http://127.0.0.1:47823" }`
   - `extensions/pi-permission-system/config.local.json` for machine-specific rules
4. Start Herdr and run `pi` inside it.
