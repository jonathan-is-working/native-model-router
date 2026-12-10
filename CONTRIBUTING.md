# Contributing

## Local checks

Run these before opening a pull request. They need bash and Python 3.11+ (for `tomllib`).

```sh
shellcheck install.sh tests/test_install.sh
python3 -m py_compile claude/router/stats.py claude/router/bench/ab.py codex/router_stats.py
bash tests/test_install.sh
```

`tests/test_install.sh` installs, updates and uninstalls into throwaway `CLAUDE_CONFIG_DIR` and `CODEX_HOME` directories. It never touches your real configuration.

## Rules the project keeps

- **Never touch permissions.** The installer must not write `settings.json`, `config.toml`, sandbox, approval or trust settings, and must not change the main model. Subagents inherit the parent's permissions.
- **No background machinery.** No proxy, no extra paid API, no classifier or planning-only agent, no multi-agent framework. Routing is instructions plus native subagents.
- **Leave user files intact.** Instructions go in the marked block only. Any file the installer replaces is backed up and restored by `--uninstall`. Keep the installer idempotent and portable (bash 3.2, BSD and GNU tools).
- **Metadata only.** Stats and benchmark scripts read token counts, models and tool names from local logs. They never print or store message text, except benchmark answers needed to check a task.
- **Measure before changing policy.** A routing rule change needs an A/B result (`claude/router/BENCHMARK.md`) with at least 3 runs per arm and task, or a cited result that applies directly. One run is an anecdote.
- **Prices are list prices.** Update `claude/router/prices.json` from the provider's published pricing, and say in its `note` what was verified and what is assumed.

## Reporting a bug

Open an issue with the tool and version (`claude --version`, `codex --version`), the command you ran, and its output. For a routing problem, include the relevant lines of `stats.py` or `router_stats.py` output, not your conversation.

By contributing, you agree that your contributions are licensed under the project's terms (MIT OR Apache-2.0).
