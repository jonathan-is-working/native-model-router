# Guide

## Who does what

The rules depend on the model the session actually runs, and escalate only after a failing check or a real design question.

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

`CLAUDE_CONFIG_DIR` and `CODEX_HOME` are honoured. Before an A/B run, set up your own tasks as described in [`claude/router/BENCHMARK.md`](../claude/router/BENCHMARK.md). The reasons behind each rule are in [`DESIGN.md`](DESIGN.md).

Reports use list prices from local logs. A subscription is not billed per token, so read the dollars as relative weight.
