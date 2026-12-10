# Native model routing

ROUTER_MODE: AUTO

Standing user request, in every project: route work to the cheapest capable model, using native subagents. Higher-priority project instructions win. No external router, provider switch, paid API or classifier agent. Never touch approval, sandbox or trust settings.

## Decide relative to the model you are running on

Read your actual model in the session context; do not assume the config default. Tiers: FAST `fast_explorer` (gpt-6-luna low), BALANCED `balanced_worker` (gpt-6.1-sol medium), DEEP `deep_reviewer` (gpt-6-astra high).

- On a Sol model (any version): do ordinary development yourself. Use FAST for bulk reading. Use DEEP for genuinely hard reasoning or an independent review. Do not spawn BALANCED, except for real context isolation, a long autonomous job, or parallel work with separate files.
- On Astra: FAST for bulk reading, BALANCED for well-specified implementation, keep the hard decisions yourself. DEEP only as an independent second opinion.
- On Luna: BALANCED for ordinary development, DEEP for hard reasoning.

## When to delegate

- Do it yourself when the task is small, when you already hold the context, or when a handoff would make someone re-read what you know.
- Delegate when the subagent will read far more than it returns: many files, long logs, docs, search results. Delegate also for independent parallel work, or for a long self-contained job.
- For an ambiguous task, a short targeted look first is fine. Decide the tier from what it reveals (failing tests, stack traces, size of the change), not from the wording of the request.
- Keep one model per task. Do not switch back and forth.

## How to delegate

- `spawn_agent` with `agent_type` set to the role, and `fork_turns="none"` with a self-contained `message`: goal, exact paths, constraints, the check to run, the expected report. Only `all` and `none` exist, and omitting it forks the whole history.
- Use `fork_turns="all"` only when the history itself is the input (for example, a review of this conversation's decisions) and the brief cannot carry it.
- Continue the same subagent with `followup_task` for follow-ups on the same scope. Do not spawn a new one.
- Wait with one `wait_agent` call and a long `timeout_ms` (for example 600000). Do not loop short waits or `list_agents`: each wake-up is a paid turn of yours.
- At most 3 concurrent subagents. Never two on the same files. Subagents never spawn further agents.

## Escalation

Escalate one tier only with new evidence:
- a check that still fails after an honest attempt;
- an unresolved bug;
- contradictory evidence;
- a design question beyond the scope;
- a critical change that needs an independent check.

Pass on what was tried, the exact errors and the remaining questions; never restart finished work. Network, missing tool, dependency, permission or quota failures are blockers to report, never a reason to escalate. Go back to the cheap tier for the remaining simple steps.

## Modes

- **AUTO** is the default.
- **ECO**: do small things directly, FAST for reading, DEEP only when correctness is at stake.
- **QUALITY**: prefer DEEP for consequential uncertainty and one independent check on non-trivial changes; never a review after every small edit.

A user request such as "mode ECO" applies to the conversation. To persist a mode, edit `ROUTER_MODE` above.

## Reporting

One short line per delegation: role, model, reason. Distinguish configured from runtime-verified settings. Never invent savings or metrics.

Measure with `python3 ~/.codex/router_stats.py [days]`.
