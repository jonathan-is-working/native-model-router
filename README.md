<div align="center">

# 🔀 native-model-router

**Stop paying your strongest model to read files.**
_Standing instructions and native subagents that send reading to cheap models and keep hard reasoning on strong ones, in Claude Code and Codex._

[![CI](https://img.shields.io/github/actions/workflow/status/jonathan-is-working/native-model-router/ci.yml?branch=main&style=for-the-badge&logo=githubactions&logoColor=white&label=CI)](https://github.com/jonathan-is-working/native-model-router/actions/workflows/ci.yml)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-subagents-d97757?style=for-the-badge)](https://docs.claude.com/en/docs/claude-code/sub-agents)
[![Codex](https://img.shields.io/badge/Codex%20CLI-subagents-412991?style=for-the-badge)](https://github.com/openai/codex)
[![License](https://img.shields.io/badge/License-MIT%20%2F%20Apache--2.0-blue?style=for-the-badge)](#-license)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen?style=for-the-badge)](CONTRIBUTING.md)

<p align="center">
  <a href="#-features">Features</a> •
  <a href="#-quick-start">Quick Start</a> •
  <a href="#-tiers">Tiers</a> •
  <a href="#%EF%B8%8F-commands">Commands</a> •
  <a href="#-contributing">Contributing</a> •
  <a href="#-license">License</a>
</p>

</div>

---

## ✨ Features

- **Cheap reading** - bulk search and file reading go to a fast model that returns only the conclusion
- **Model-aware rules** - delegation depends on the model the session actually runs on
- **Evidence-based escalation** - a stronger tier only after a failing check or a real design question
- **Measured, not guessed** - offline reports of tokens and list-price cost per model, main thread vs subagents
- **A/B harness** - compare the router with the main model alone on identical tasks and repository states

Nothing runs in the background: no proxy, no extra API key, no classifier model. Your permissions, sandbox, approval policy and main model stay exactly as they are.

---

## 🚀 Quick Start

**Prerequisites:** Claude Code and/or Codex CLI with subagent support, bash, Python 3.9+.

```sh
git clone https://github.com/jonathan-is-working/native-model-router.git
cd native-model-router
./install.sh --dry-run   # see what would change
./install.sh             # install for every tool found
```

Then open a new session: running sessions do not reload instructions or agents.

The installer adds a marked block to `CLAUDE.md` and `AGENTS.md` and keeps your own text around it. Files it replaces are backed up under `.native-model-router-backup/`, and `--uninstall` restores them.

---

## 🧭 Tiers

| Tier | Claude Code agent | Codex agent | Used for |
| :--- | :--- | :--- | :--- |
| Fast | `Explore`, `chore` (Haiku) | `fast_explorer` (gpt-6-luna, low) | Search, reading, summaries, mechanical edits |
| Balanced | `worker` (Sonnet) | `balanced_worker` (gpt-6.1-sol, medium) | Well-specified implementation and tests |
| Deep | `reviewer` (Opus, read-only) | `deep_reviewer` (gpt-6-astra, high) | Hard bugs, risky diffs, independent review |

The Codex model ids match one ChatGPT account's catalogue: check yours with `codex` `/model` and edit `codex/agents/*.toml` before installing. Installing `Explore` replaces Claude Code's built-in Explore agent, which otherwise runs on the main model.

Switch the policy for one conversation by saying `mode ECO` or `mode QUALITY`, or edit `ROUTER_MODE` in the installed block to make it permanent.

---

## ⌨️ Commands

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

`CLAUDE_CONFIG_DIR` and `CODEX_HOME` are honoured. The benchmark protocol is in [`claude/router/BENCHMARK.md`](claude/router/BENCHMARK.md) and the design notes in [`docs/DESIGN.md`](docs/DESIGN.md).

---

## 🤝 Contributing

Issues and pull requests are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for local checks and guidelines.

---

## 📜 License

Dual-licensed under [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE), at your option.

<div align="center">
  <sub>Stats report list prices from local logs: a subscription is not billed per token, so treat dollars as relative weight.</sub>
</div>
