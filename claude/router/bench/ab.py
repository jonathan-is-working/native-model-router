#!/usr/bin/env python3
"""Light A/B benchmark: router V2 vs main model alone, same tasks, same repository state.

  python3 ab.py run --tool claude|codex --arms A,C --tasks t1_search,t4_debug --runs 1
  python3 ab.py report

Tasks come from tasks.json next to this file (or --tasks-file); start from tasks.example.json.

Arms (global configuration is never modified):
  claude A  main model alone: `--disallowedTools Agent` (CLAUDE.md still loads, its delegation rules cannot act)
  claude C  router V2 as installed
  codex  A  main model alone: `-c agents.enabled=false`
  codex  C  router V2 as installed
Each run starts from the same commit (task seed committed on top), in a private clone under
$BENCH_DIR (default: ~/.cache/router-bench), and runs the task's automatic check afterwards.
Results: results.jsonl next to this file, one line per run (metadata and costs only).
Claude cost = total_cost_usd reported by the CLI (API list price, not a subscription bill).
Codex has no price: tokens of the root thread and its subagents, from the session logs.
"""
import argparse
import glob
import json
import os
import re
import shutil
import statistics
import subprocess
import time

HERE = os.path.dirname(os.path.abspath(__file__))
CFG, TASKS = {}, {}
BENCH = os.environ.get("BENCH_DIR", os.path.expanduser("~/.cache/router-bench"))
RESULTS = os.path.join(HERE, "results.jsonl")
CLAUDE_HOME = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
CODEX_HOME = os.environ.get("CODEX_HOME") or os.path.expanduser("~/.codex")
ENV = dict(os.environ, CARGO_TARGET_DIR=os.path.join(BENCH, "target"))


def sh(cmd, cwd, check=True, timeout=None):
    return subprocess.run(cmd, cwd=cwd, shell=isinstance(cmd, str), env=ENV, text=True,
                          capture_output=True, check=check, timeout=timeout, stdin=subprocess.DEVNULL)


def prepare(task):
    """Fresh, identical working copy: clone at the frozen commit, task seed committed on top."""
    work = os.path.join(BENCH, "work")
    if not os.path.isdir(os.path.join(work, ".git")):
        os.makedirs(BENCH, exist_ok=True)
        sh(["git", "clone", "-q", "--no-checkout", CFG["repo"], work], BENCH)
    sh(["git", "checkout", "-q", "-f", "--detach", CFG["commit"]], work)
    sh(["git", "clean", "-qfdx", "-e", "target"], work)
    seed = task.get("seed")
    if seed:
        path = os.path.join(work, seed["file"])
        text = open(path).read()
        assert seed["old"] in text, f"seed does not apply to {seed['file']}"
        open(path, "w").write(text.replace(seed["old"], seed["new"], 1))
        sh(["git", "-c", "user.name=bench", "-c", "user.email=bench@localhost", "commit", "-qam", "bench seed"], work)
    return work


def run_claude(arm, prompt, work):
    cmd = ["claude", "-p", prompt, "--output-format", "json"]
    if arm == "A":
        cmd += ["--disallowedTools", "Agent"]
    out = sh(cmd, work, check=False, timeout=1800).stdout
    d = json.loads(out[out.index("{"):])
    sid = d.get("session_id")
    subs = [json.load(open(m)).get("agentType") + ":" + str(json.load(open(m)).get("model"))
            for m in glob.glob(os.path.join(CLAUDE_HOME, f"projects/*/{sid}/subagents/*.meta.json"))]
    return {"answer": d.get("result", ""), "cost_usd": d.get("total_cost_usd"), "turns": d.get("num_turns"),
            "models": {m: round(u.get("costUSD", 0), 4) for m, u in (d.get("modelUsage") or {}).items()},
            "subagents": subs, "session": sid}


def codex_tokens(sid):
    files = glob.glob(os.path.join(CODEX_HOME, f"sessions/**/*{sid}*.jsonl"), recursive=True)
    tot, subs = {"input": 0, "cached": 0, "output": 0}, []
    for f in glob.glob(os.path.join(CODEX_HOME, "sessions/**/*.jsonl"), recursive=True):
        if f in files:
            continue
        if os.path.getmtime(f) < time.time() - 7200:
            continue
        head = json.loads(open(f, errors="replace").readline()).get("payload") or {}
        if head.get("parent_thread_id") == sid:
            files.append(f)
            subs.append(str(head.get("agent_role")))
    for f in files:
        last = {}
        for line in open(f, errors="replace"):
            if '"token_count"' in line:
                p = json.loads(line).get("payload") or {}
                last = (p.get("info") or {}).get("total_token_usage") or last
        tot["input"] += last.get("input_tokens", 0)
        tot["cached"] += last.get("cached_input_tokens", 0)
        tot["output"] += last.get("output_tokens", 0)
    return tot, subs


def run_codex(arm, prompt, work):
    last = os.path.join(BENCH, "last.txt")
    cmd = ["codex", "exec", "--skip-git-repo-check", "-o", last]
    if arm == "A":
        cmd += ["-c", "agents.enabled=false"]
    res = sh(cmd + [prompt], work, check=False, timeout=1800)
    m = re.search(r"session id: (\S+)", res.stdout + res.stderr)
    sid = m.group(1) if m else None
    tokens, subs = codex_tokens(sid) if sid else ({}, [])
    answer = open(last).read() if os.path.exists(last) else ""
    return {"answer": answer, "tokens": tokens, "subagents": subs, "session": sid}


def check(task, work, answer):
    if task["check"] == "answer_has_all":
        return all(e in answer for e in task["expect"])
    if task["check"] == "answer_has_min":  # open survey: required files + at least N relevant ones
        return all(e in answer for e in task["expect"]) and sum(e in answer for e in task["expect_any"]) >= task["expect_min"]
    return sh(task["shell"], work, check=False, timeout=1800).returncode == 0


def load_tasks(path):
    if not os.path.exists(path):
        raise SystemExit(f"{path} not found: copy tasks.example.json to tasks.json and point it at your repository")
    CFG.update(json.load(open(path)))
    CFG["repo"] = os.path.expanduser(CFG["repo"])
    TASKS.update({t["id"]: t for t in CFG["tasks"]})


def run(args):
    load_tasks(args.tasks_file)
    for _ in range(args.runs):
        for tid in (args.tasks or ",".join(TASKS)).split(","):
            task = TASKS[tid]
            for arm in args.arms.split(","):
                work = prepare(task)
                t0 = time.time()
                r = (run_claude if args.tool == "claude" else run_codex)(arm, task["prompt"], work)
                secs = round(time.time() - t0)
                ok = check(task, work, r.get("answer", ""))
                diff = sh(["git", "diff", "--stat"], work, check=False).stdout.strip().splitlines()[-1:] or [""]
                row = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "tool": args.tool, "arm": arm, "task": tid,
                       "ok": ok, "secs": secs, "diff": diff[0], **{k: v for k, v in r.items() if k != "answer"},
                       "answer": (r.get("answer") or "")[:2000]}
                with open(RESULTS, "a") as fh:
                    fh.write(json.dumps(row) + "\n")
                print(json.dumps({k: row[k] for k in ("tool", "arm", "task", "ok", "secs")} | {"cost_usd": row.get("cost_usd"), "tokens": row.get("tokens"), "subagents": row.get("subagents")}), flush=True)


def report(_):
    rows = [json.loads(l) for l in open(RESULTS)] if os.path.exists(RESULTS) else []
    groups = {}
    for r in rows:
        groups.setdefault((r["tool"], r["task"], r["arm"]), []).append(r)
    print(f"{'tool':6} {'task':11} {'arm':3} {'runs':>4} {'ok':>3} {'median s':>8} {'median cost':>14} {'cost / success':>15}  subagents")
    for (tool, task, arm), rs in sorted(groups.items()):
        ok = sum(r["ok"] for r in rs)
        if tool == "claude":
            costs = [r.get("cost_usd") or 0 for r in rs]
            med, per = f"${statistics.median(costs):.3f}", (f"${sum(costs) / ok:.3f}" if ok else "-")
        else:
            costs = [(r.get("tokens") or {}).get("input", 0) - (r.get("tokens") or {}).get("cached", 0) + (r.get("tokens") or {}).get("output", 0) for r in rs]
            med, per = f"{int(statistics.median(costs)):,} tok", (f"{int(sum(costs) / ok):,} tok" if ok else "-")
        subs = sorted({s for r in rs for s in r.get("subagents") or []})
        print(f"{tool:6} {task:11} {arm:3} {len(rs):>4} {ok:>3} {statistics.median(r['secs'] for r in rs):>8.0f} {med:>14} {per:>15}  {', '.join(subs) or '-'}")
    print("\nCodex cost proxy = uncached input + output tokens (cached input is far cheaper and not priced here).")
    print("One run per cell is a smoke test, not evidence: compare arms only with >= 3 runs per task.")


p = argparse.ArgumentParser()
sp = p.add_subparsers(dest="cmd", required=True)
r = sp.add_parser("run")
r.add_argument("--tool", choices=["claude", "codex"], required=True)
r.add_argument("--arms", default="A,C")
r.add_argument("--tasks", help="comma-separated task ids (default: all)")
r.add_argument("--tasks-file", default=os.path.join(HERE, "tasks.json"))
r.add_argument("--runs", type=int, default=1)
r.set_defaults(fn=run)
sp.add_parser("report").set_defaults(fn=report)
a = p.parse_args()
a.fn(a)
