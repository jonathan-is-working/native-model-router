<div align="center">

# 🔀 native-model-router

**Stop paying your strongest model to read files.**

[![CI](https://github.com/jonathan-is-working/native-model-router/actions/workflows/ci.yml/badge.svg)](https://github.com/jonathan-is-working/native-model-router/actions/workflows/ci.yml)
[![License: MIT or Apache-2.0](https://img.shields.io/badge/license-MIT%20%2F%20Apache--2.0-blue)](#license)

native-model-router is a set of standing instructions and native subagents for Claude Code and Codex CLI.
Reading goes to cheap models, and hard reasoning stays on strong ones.

</div>

## Features

- **Keep bulk reading out of your main context.** A fast subagent does the search and file reading, and returns only the conclusion.
- **Delegate according to the model you are on.** The rules depend on the model the session actually runs, and escalate only after a failing check or a real design question.
- **Add nothing that runs in the background.** No proxy, extra API key or classifier model. Your permissions, sandbox, approval policy and main model stay as they are.
- **Check what it changes.** Offline reports show tokens per model (with list-price cost for Claude Code), and an A/B harness compares the router with the main model alone.

## Install

You need Git, bash, and Claude Code or Codex CLI (or both) with subagent support. The reports and the benchmark need Python 3.9 or later. CI tests the installer on Linux and macOS.

```sh
git clone https://github.com/jonathan-is-working/native-model-router.git
cd native-model-router
./install.sh --dry-run   # see what would change
./install.sh             # install for every tool found
```

Then open a new session: running sessions do not reload instructions or agents.

The installer adds a marked block to `CLAUDE.md` and `AGENTS.md` and keeps your own text around it. Files it replaces are backed up under `.native-model-router-backup/`. `./install.sh --uninstall` removes the router and restores them.

## Who does what

| Tier | Claude Code agent | Codex agent | Used for |
| :--- | :--- | :--- | :--- |
| Fast | `Explore`, `chore` (Haiku) | `fast_explorer` (gpt-6-luna, low) | Search, reading, summaries, mechanical edits |
| Balanced | `worker` (Sonnet) | `balanced_worker` (gpt-6.1-sol, medium) | Well-specified implementation and tests |
| Deep | `reviewer` (Opus, read-only) | `deep_reviewer` (gpt-6-astra, high) | Hard bugs, risky diffs, independent review |

The Codex model ids match one ChatGPT account's catalogue: check yours with `/model` in `codex` and edit `codex/agents/*.toml` before installing. Installing `Explore` replaces Claude Code's built-in Explore agent, which otherwise runs on the main model.

Switch the policy for one conversation by saying `mode ECO` or `mode QUALITY`, or edit `ROUTER_MODE` in the installed block to make it permanent.

## Commands

| Command | Description |
| :--- | :--- |
| `./install.sh` | Install or update for every tool found |
| `./install.sh --claude` / `--codex` | Limit to one tool |
| `./install.sh --dry-run` | Print the changes without making them |
| `./install.sh --uninstall` | Remove the router and restore replaced files |
| `python3 ~/.claude/router/stats.py 7` | Claude Code tokens and list-price cost, last 7 days |
| `python3 ~/.codex/router_stats.py 7` | Codex models, spawns, forks, waits and tokens, last 7 days |
| `python3 ~/.claude/router/bench/ab.py run --tool claude --runs 3` | A/B run: router vs main model alone |
| `python3 ~/.claude/router/bench/ab.py report` | Median cost, time and success per task and arm |

`CLAUDE_CONFIG_DIR` and `CODEX_HOME` are honoured. Before an A/B run, set up your own tasks as described in [`claude/router/BENCHMARK.md`](claude/router/BENCHMARK.md). The reasons behind each rule are in [`docs/DESIGN.md`](docs/DESIGN.md).

Reports use list prices from local logs. A subscription is not billed per token, so read the dollars as relative weight.

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for local checks and guidelines.

## License

[MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE), at your option.
