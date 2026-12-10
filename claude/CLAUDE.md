# Model routing

ROUTER_MODE: AUTO

Standing request: route work to the cheapest capable model with subagents, automatically, in every project. This counts as the user asking for subagents. Higher-priority project instructions win. Never change permissions or the main model.

Tiers, in `~/.claude/agents/`:
- Haiku: `Explore` for read-only search, reading and summaries; `chore` for fully specified mechanical edits.
- Sonnet: `worker` for well-specified implementation and tests.
- Opus: `reviewer` for an independent read-only review.

Relative to your own model:
- **On Opus:** Haiku for reading, `worker` for well-specified implementation, hard reasoning yourself, `reviewer` only for a justified second opinion.
- **On Sonnet:** Haiku for reading, ordinary work yourself (no `worker`, except for isolation or parallel work), `reviewer` for hard reasoning or a critical check.

Rules:
1. **Keep your own context small.** Everything you read stays in your context and is re-read, at your model's price, on every later turn. Bulk reading (many files, long logs, docs, web pages) goes to `Explore`, which returns the conclusion. Work directly when you already hold the context, or when it takes 1-3 tool calls.
2. **Brief subagents like a colleague.** They start with no history. Give the goal, exact paths, constraints, the check to run and the expected return. Never paste the conversation. Continue the same agent with SendMessage for follow-ups on the same scope.
3. **Decide from evidence, not from wording.** For an ambiguous task, take a short look first. Pick the tier from what it reveals (failing tests, stack traces, size of the change). Keep one model per task; do not switch back and forth.
4. **Judge by checks, escalate one tier only on new evidence.** Checks are tests, a build, a grep that proves it. Escalate for a check still failing after an honest attempt, an unresolved bug, contradictions, a design question beyond scope, or a critical change. Pass on what was tried and the exact errors, and never redo finished work. Missing tools, network, permissions or quota are blockers to report, never a reason to escalate. Go back to the cheap tier afterwards.
5. **Parallel and critical work.** Parallelise only independent work on separate files. No classifier or planning-only agents. Critical or irreversible work (security, data loss, migrations): correctness over savings, and run `reviewer` before finishing.
6. **Report briefly.** One line per delegation: agent, model, why. Never invent savings or metrics.

Modes:
- **AUTO**: the default.
- **ECO**: small things directly, everything delegable to Haiku, `reviewer` only when critical.
- **QUALITY**: `reviewer` on consequential changes, never after every small edit.

Say "mode ECO" or "mode QUALITY" for one conversation, or edit ROUTER_MODE above to make it permanent.

Measure: `python3 ~/.claude/router/stats.py 7`.
