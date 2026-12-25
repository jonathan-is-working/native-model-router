<div align="center">

# 🔀 native-model-router

**Stop paying your strongest model to read files.**

[![CI](https://github.com/jonathan-is-working/native-model-router/actions/workflows/ci.yml/badge.svg)](https://github.com/jonathan-is-working/native-model-router/actions/workflows/ci.yml)
[![License: MIT or Apache-2.0](https://img.shields.io/badge/license-MIT%20%2F%20Apache--2.0-blue)](#license)

native-model-router is a set of standing instructions and native subagents for Claude Code and Codex CLI.
Reading goes to cheap models, and hard reasoning stays on strong ones.

</div>

## Features

- **Keep your main context clean** - helpers do the searching and bring back the answer.
- **Save strong models for hard problems** - escalation waits for a real reason.
- **Nothing extra to run** - no proxy, no extra API key, no classifier model.
- **Judge it on your own work** - compare your tasks with and without the router.

## Quick Start

You need Git, bash, and Claude Code or Codex CLI (or both) with subagent support. The reports and the benchmark need Python 3.9 or later. CI tests the installer on Linux and macOS.

```sh
git clone https://github.com/jonathan-is-working/native-model-router.git
cd native-model-router
./install.sh --dry-run   # see what would change
./install.sh             # install for every tool found
```

Then open a new session: running sessions do not reload instructions or agents.

The installer adds a marked block to `CLAUDE.md` and `AGENTS.md` and keeps your own text around it. Files it replaces are backed up under `.native-model-router-backup/`, and `./install.sh --uninstall` removes the router and restores them. Your permissions, sandbox, approval policy and main model stay as they are.

The installed `Explore` agent replaces Claude Code's built-in one. The Codex model ids match one ChatGPT account's catalogue: [check yours](docs/guide.md#who-does-what) before installing.

[Guide and commands](docs/guide.md) | [Why each rule](docs/DESIGN.md) | [Benchmark](claude/router/BENCHMARK.md)

## Contributing

Issues and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md) for local checks and guidelines.

## License

[MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE), at your option.
