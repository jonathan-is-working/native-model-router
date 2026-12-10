#!/usr/bin/env python3
"""Claude Code routing report, offline, from usage metadata only (never message text).

Usage: python3 ~/.claude/router/stats.py [days=7]

What it reports, and what it does not:
- Tokens by category (uncached input, cache write 5m / 1h, cache read, output), main thread vs
  subagents, per model. Events are filtered by their own timestamp, not the file's mtime, and
  each API message is counted once (a message is logged on several lines; the last one wins).
- Theoretical cost at published API list prices (prices.json next to this file). It is NOT what a
  subscription costs; subscription quota use is not observable in the logs.
- Delegations (Agent tool calls) by agent type and model, follow-ups to an existing agent
  (SendMessage), subagent duration, tier changes inside a session (Explore -> worker -> reviewer),
  and test/build runs. "Escalation" and "success" are not logged by Claude Code: tier changes and
  check runs are the observable proxies, nothing more.
"""
import collections
import datetime as dt
import glob
import json
import os
import re
import sys

days = float(sys.argv[1]) if len(sys.argv) > 1 else 7
since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).isoformat()
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.join(os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude"), "projects")
prices = json.load(open(os.path.join(here, "prices.json")))["models"]
TIER = {"Explore": 1, "chore": 1, "worker": 2, "reviewer": 3}
CHECK = re.compile(r"\b(cargo (test|build|clippy|check)|pytest|npm (run )?(test|build)|pnpm (test|build)|yarn (test|build)|go (test|build|vet)|make( |$)|tsc\b|ruff|mypy|eslint|jest|vitest)")


def cost(model, u):
    """Cost of accumulated counters. Long-prompt surcharges are already folded in as 'extra'."""
    p = prices.get(model)
    if not p:
        return None
    return (u["in"] * p["input"] + u["w5m"] * p["cache_write_5m"] + u["w1h"] * p["cache_write_1h"]
            + u["read"] * p["cache_read"] + u["out"] * p["output"]) / 1e6 + u["extra_micro"] / 1e12


def long_surcharge(model, u, w5m, w1h):
    """Extra cost (in micro-dollars x 1e6) when one request's prompt passes a long-context threshold."""
    p = prices.get(model) or {}
    lc = p.get("long_context")
    prompt = u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0)
    if not lc or prompt <= lc["threshold_tokens"]:
        return 0
    base = (u.get("input_tokens", 0) * p["input"] + w5m * p["cache_write_5m"] + w1h * p["cache_write_1h"]
            + u.get("cache_read_input_tokens", 0) * p["cache_read"] + u.get("output_tokens", 0) * p["output"])
    return int(base * (lc["multiplier"] - 1) * 1e6)


usage = collections.defaultdict(collections.Counter)      # (where, model) -> token counters
sessions, delegations, followups, checks = set(), collections.Counter(), 0, collections.Counter()
switches, durations = collections.Counter(), collections.defaultdict(list)

for path in glob.glob(f"{root}/**/*.jsonl", recursive=True):
    if os.path.getmtime(path) < (dt.datetime.now().timestamp() - days * 86400):
        continue  # cheap pre-filter only: a file untouched since the window cannot hold events in it
    sub = "/subagents/" in path
    where = "subagent" if sub else "main"
    last = {}          # message id -> (model, usage)  last line wins
    first_ts = last_ts = None
    tiers = []         # agent types delegated in this main session, in order
    with open(path, errors="replace") as fh:
        for line in fh:
            if '"timestamp"' not in line:
                continue
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            ts = d.get("timestamp") or ""
            if ts < since:
                continue
            first_ts = first_ts or ts
            last_ts = ts
            if not sub and d.get("sessionId"):
                sessions.add(d["sessionId"])
            msg = d.get("message") or {}
            if msg.get("usage") and msg.get("model") and not msg["model"].startswith("<"):
                last[msg.get("id") or id(msg)] = (msg["model"], msg["usage"])
            if d.get("type") != "assistant":
                continue
            for c in msg.get("content") or []:
                if not isinstance(c, dict) or c.get("type") != "tool_use":
                    continue
                name, inp = c.get("name"), c.get("input") or {}
                if name in ("Agent", "Task") and not sub:
                    kind = inp.get("subagent_type") or "general-purpose"
                    delegations[(kind, inp.get("model") or "-")] += 1
                    tiers.append(kind)
                elif name == "SendMessage" and not sub:
                    followups += 1
                elif name == "Bash" and CHECK.search(str(inp.get("command", ""))):
                    checks[where] += 1
    for model, u in last.values():
        cc = u.get("cache_creation") or {}
        w1h = cc.get("ephemeral_1h_input_tokens", 0)
        w5m = cc.get("ephemeral_5m_input_tokens", u.get("cache_creation_input_tokens", 0) - w1h)
        c = usage[(where, model)]
        c["calls"] += 1
        c["in"] += u.get("input_tokens", 0)
        c["w5m"] += w5m
        c["w1h"] += w1h
        c["read"] += u.get("cache_read_input_tokens", 0)
        c["out"] += u.get("output_tokens", 0)
        c["extra_micro"] += long_surcharge(model, u, w5m, w1h)
        c["long"] += 1 if long_surcharge(model, u, w5m, w1h) else 0
    if sub and first_ts and last_ts:
        try:
            kind = json.load(open(path[:-6] + ".meta.json")).get("agentType", "?")
        except (OSError, json.JSONDecodeError):
            kind = "?"
        secs = (dt.datetime.fromisoformat(last_ts.replace("Z", "+00:00")) - dt.datetime.fromisoformat(first_ts.replace("Z", "+00:00"))).total_seconds()
        durations[kind].append(secs)
    for a, b in zip(tiers, tiers[1:]):
        if a in TIER and b in TIER and TIER[a] != TIER[b]:
            switches[f"{a} -> {b}"] += 1

print(f"Claude Code routing report, last {days:g} days, {len(sessions)} main sessions\n")
hdr = f"{'where':9} {'model':20} {'calls':>6} {'uncached in':>11} {'write 5m':>10} {'write 1h':>10} {'cache read':>12} {'output':>9} {'API list $':>10}"
print(hdr)
total = 0.0
for (where, model), c in sorted(usage.items(), key=lambda kv: -(cost(kv[0][1], kv[1]) or 0)):
    k = cost(model, c)
    total += k or 0
    print(f"{where:9} {model:20} {c['calls']:>6,} {c['in']:>11,} {c['w5m']:>10,} {c['w1h']:>10,} {c['read']:>12,} {c['out']:>9,} {('%.2f' % k) if k is not None else 'no price':>10}")
print(f"\nTheoretical total at API list prices: ${total:.2f} (not a subscription bill)")
longs = {m: c["long"] for (w, m), c in usage.items() if c["long"]}
if longs:
    print("  requests priced at long-prompt rates:", ", ".join(f"{m} {n}" for m, n in longs.items()))
by_where = collections.Counter()
for (where, model), c in usage.items():
    by_where[where] += cost(model, c) or 0
for w, k in by_where.items():
    print(f"  {w:9} {100 * k / (total or 1):5.1f} %")

print("\nDelegations (agent type, model override):", ", ".join(f"{a}/{m} {n}" for (a, m), n in delegations.most_common()) or "none")
print("Follow-ups to an existing agent (SendMessage):", followups)
print("Tier changes inside a session:", ", ".join(f"{k} {v}" for k, v in switches.most_common()) or "none")
print("Test/build runs (Bash):", dict(checks) or "none")
for kind, s in sorted(durations.items()):
    s.sort()
    print(f"Subagent {kind:16} runs {len(s):3}  median {s[len(s) // 2]:6.0f} s  max {s[-1]:6.0f} s")
