# Design notes

## Why reading is the target

In an agent session, everything the main model reads stays in its context and is re-read on every later turn. On a strong main model, cache reads and cache writes dominate the bill, not output. In the logs this router was tuned on, cache reads were about half of the main thread's list-price cost and cache writes about a quarter.

At list prices, moving the reading of N tokens from Opus to a Haiku subagent pays off once N is above a few thousand tokens. It is 3-5x cheaper around 10k tokens and 20x or more around 100k, mostly because the main thread's one-hour cache write is the expensive term. Below that, the subagent's own startup costs more than it saves. That is why the rule is "delegate when the subagent reads far more than it returns", not "delegate everything".

## Rules and where they come from

| Rule | Reason |
| :--- | :--- |
| Decide relative to the model the session runs on | A balanced tier equal to the main model is pure overhead. In the Codex logs, most spawns were the same model as their parent |
| Fresh brief, no forked history (`fork_turns="none"`) | Codex forks the whole history by default: a forked subagent's first request was 4-9x larger than a fresh one |
| One long wait instead of polling | Each wake-up of the main model is a paid turn |
| One model per task, escalate one tier on evidence | Switching models mid-task rewrites the prompt cache. Relay-Router (arXiv 2612.10269) bounds handoffs to one |
| Return verified or inferred claims with `path:line` | The parent acts on the brief without re-reading. Scrouting (arXiv 2608.04804) finds the gain comes from the brief |
| Look briefly, then pick the tier | Routing on the request text alone is hard; a short look at failing tests or traces is better evidence. SWE-Router (arXiv 2607.00053), CodeRouteBench (arXiv 2612.10245) |
| Implementation leaves the strongest model only when it is well specified and checkable | Moving work away from the best model loses tasks. RouteMatrix (arXiv 2612.09311) |
| Change policy only after repeated A/B runs | Many cost/quality gaps between configurations are not statistically resolved. Beyond Leaderboard Ranks (arXiv 2611.21515) |

Cheap-first cascades (Timeout Cascades, arXiv 2611.24324) need a cheap main model, which this router does not change. Arm D of the benchmark tests that.

## What is measured and what is not

- `stats.py` matches the Claude CLI's own `total_cost_usd` when run on the same sessions. Each message is logged on several lines; it is counted once. Haiku prompts beyond 100k tokens are priced at the long-context rate. Applying the same multiplier to cache rates is an assumption, noted in `prices.json`.
- `router_stats.py` counts agent tool calls in root threads only, since a forked subagent log replays its parent's history. It assigns no price.
- Neither tool logs "success" or "escalation". Tier changes and test runs are the observable proxies.
- A run started from another tool (for example a launcher that calls `claude -p` or `codex exec`) still loads these instructions and agents, unless it passes `--bare`, its own system prompt, or disables the agent tool.
