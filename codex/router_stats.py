#!/usr/bin/env python3
"""Codex routing report, offline, from session metadata only (never message text).

Usage: python3 ~/.codex/router_stats.py [days=7]

- Threads are filtered by their start timestamp (session_meta), not by file mtime.
- Agent tool calls are counted in root threads only, once per call_id: a forked subagent log
  replays its parent's history, so counting every file would multiply them.
- Tokens: the last token_count snapshot of each thread (they are cumulative). Input tokens are
  re-sent context and mostly cache reads: volume, not a bill. No prices: GPT subscription use
  is not billed per token and API prices are not assumed here.
- "Model" is the last turn_context of the thread (a forked log also replays the parent's).
"""
import collections
import datetime as dt
import glob
import json
import os
import sys

days = float(sys.argv[1]) if len(sys.argv) > 1 else 7
since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).isoformat()
root_dir = os.path.join(os.environ.get("CODEX_HOME") or os.path.expanduser("~/.codex"), "sessions")
AGENT_TOOLS = {"spawn_agent", "followup_task", "send_message", "wait_agent", "list_agents", "wait", "interrupt_agent", "close_agent"}

roots, subs = [], []
calls, fork, spawn_role = collections.Counter(), collections.Counter(), collections.Counter()
waits_per_spawn = []
for path in glob.glob(f"{root_dir}/**/*.jsonl", recursive=True):
    if os.path.getmtime(path) < dt.datetime.now().timestamp() - days * 86400:
        continue
    meta, model, tokens, first, last = None, None, None, None, None
    seen, n_spawn, n_wait, switches, prev = set(), 0, 0, 0, None
    own = False  # after the replayed history of a forked log
    with open(path, errors="replace") as fh:
        for line in fh:
            try:
                d = json.loads(line)
            except json.JSONDecodeError:
                continue
            t, p, ts = d.get("type"), d.get("payload") or {}, d.get("timestamp") or ""
            if t == "session_meta" and meta is None:
                meta = p
                if (p.get("timestamp") or ts) < since:
                    break
                continue
            if meta is None:
                continue
            first = first or ts
            last = ts or last
            if t == "turn_context":
                m = (p.get("model"), p.get("effort") or (p.get("reasoning") or {}).get("effort"))
                if prev and m != prev and meta.get("thread_source") != "subagent":
                    switches += 1
                prev = model = m
            elif t == "event_msg" and p.get("type") == "token_count":
                tokens = (p.get("info") or {}).get("total_token_usage") or tokens
            elif t == "response_item" and p.get("type") == "function_call" and meta.get("thread_source") != "subagent":
                name, cid = p.get("name"), p.get("call_id")
                if name not in AGENT_TOOLS or cid in seen:
                    continue
                seen.add(cid)
                calls[name] += 1
                if name == "spawn_agent":
                    n_spawn += 1
                    try:
                        a = json.loads(p.get("arguments") or "{}")
                    except json.JSONDecodeError:
                        a = {}
                    fork[a.get("fork_turns", "absent (= all)")] += 1
                    spawn_role[a.get("agent_type") or "default"] += 1
                elif name in ("wait_agent", "list_agents", "wait"):
                    n_wait += 1
    if not meta or (meta.get("timestamp") or "") < since:
        continue
    row = {"role": meta.get("agent_role"), "model": model, "tokens": tokens or {}, "switches": switches,
           "secs": (dt.datetime.fromisoformat(last.replace("Z", "+00:00")) - dt.datetime.fromisoformat(first.replace("Z", "+00:00"))).total_seconds() if first and last else 0}
    if meta.get("thread_source") == "subagent":
        subs.append(row)
    else:
        roots.append(row)
        if n_spawn:
            waits_per_spawn.append(n_wait / n_spawn)


def tok(rows):
    t = collections.Counter()
    for r in rows:
        for k in ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens"):
            t[k] += r["tokens"].get(k, 0)
    return t


print(f"Codex routing report, last {days:g} days")
print(f"root threads {len(roots)}, subagent threads {len(subs)}")
print("root models:", ", ".join(f"{m}/{e} {n}" for (m, e), n in collections.Counter(r["model"] for r in roots if r["model"]).most_common()))
print("model changes inside root threads:", sum(r["switches"] for r in roots))
print("subagents by role -> runtime model:")
for (role, m), n in collections.Counter((r["role"], r["model"]) for r in subs).most_common():
    print(f"  {str(role):16} {m[0] if m else '?'}/{m[1] if m else '?'}: {n}")
print("agent tool calls (root, deduped):", dict(calls))
print("fork_turns at spawn:", dict(fork))
print("follow-ups instead of new spawns:", calls["followup_task"], "/", calls["spawn_agent"], "spawns")
if waits_per_spawn:
    w = sorted(waits_per_spawn)
    print(f"wait/list calls per spawn, per root: median {w[len(w) // 2]:.1f}, max {w[-1]:.1f}")
for name, rows in (("roots", roots), ("subagents", subs)):
    t = tok(rows)
    print(f"tokens {name:9}: input {t['input_tokens']:,} (cached {t['cached_input_tokens']:,}), output {t['output_tokens']:,}")
by_role = collections.defaultdict(list)
for r in subs:
    by_role[r["role"]].append(r)
for role, rows in by_role.items():
    s = sorted(r["secs"] for r in rows)
    t = tok(rows)
    print(f"  {str(role):16} n={len(rows):3} input/thread {t['input_tokens'] // len(rows):,}  median duration {s[len(s) // 2]:.0f} s")
