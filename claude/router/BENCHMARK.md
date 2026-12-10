# Router A/B protocol (Codex and Claude Code)

Question: does the router finish more tasks correctly per unit of resource than the main model alone? Primary metric: **theoretical cost per successful task**, under a minimum quality bar. Claude: dollars at API list prices (`prices.json`). Codex: tokens, since no GPT price is assumed. Secondary metrics: success rate, time to a usable result, retries, escalations, regressions.

## Arms

Never edit the global configuration for a run.

| Arm | Claude Code | Codex |
|---|---|---|
| A | Main model alone: `--disallowedTools Agent` | Main model alone: `-c agents.enabled=false` |
| B | Previous router version (copied config directory) | Previous router version (`CODEX_HOME=<copy>`) |
| C | Current router | Current router |
| D | Cheaper main model (`--model sonnet`) + router | Stronger main model (`-m <model>`) + router |

For arm B, point the tool at a copied config directory: `CLAUDE_CONFIG_DIR=<copy>` (check that your version honours it and that the copy keeps the login) or `CODEX_HOME=<copy>` (the copy needs `auth.json`).

## Task set

Pick tasks from one real repository at a frozen commit, each with a check a script can run:

| Type | Example | Check |
|---|---|---|
| Simple search | Where is X configured? | Answer contains `file:line` |
| Repository exploration | Which files implement A, B, C? | Answer names the expected files |
| Mechanical edit | Rename a function everywhere | Old name gone, build passes |
| Ordinary debugging | Seeded bug | Tests pass, no test modified |
| Heavy exploration | Survey a feature across the repository | Required files plus a minimum of relevant ones |
| Multi-file change, refactor, architecture | Add a field end to end, extract duplicated code, design question | Tests, diff size, or a blind rubric |

Small tasks measure the fixed overhead of the routing policy: they should not delegate. Heavy reading is where delegation can pay off.

## Light A/B, ready to run

`bench/ab.py` clones the repository into `~/.cache/router-bench`, checks out the frozen commit, commits the task seed on top, runs each arm from that identical state and runs the task check afterwards.

```sh
cd ~/.claude/router/bench
cp tasks.example.json tasks.json   # then set repo, commit and your own tasks
python3 ab.py run --tool claude --tasks t5_survey --runs 3
python3 ab.py run --tool codex  --tasks t5_survey --runs 3
python3 ab.py report
```

To scale without paying for every cell, use successive halving (arXiv 2611.21515): run everything 3 times, drop the arm-task pairs that are clearly settled, spend the next runs only where results are still unresolved.

## Procedure

1. Run each arm-task pair at least 3 times: one run proves nothing for a non-deterministic agent.
2. Record per run: Claude `total_cost_usd`, `modelUsage`, `session_id`, `num_turns` and subagent meta files; Codex session logs (`router_stats.py`); for both the check result, wall time and whether a human fix was needed. `ab.py` does this.
3. Compare arms on the same tasks only. Report median and spread per task, and cost per success = total cost of all runs / successful runs.
4. Avoid selection bias: a tier that only receives tasks a cheaper tier failed cannot be compared on raw success rate. Compare arms, not tiers.
5. Change the default policy only when an arm wins on several task types with a gap larger than run-to-run spread. One win is an anecdote.
