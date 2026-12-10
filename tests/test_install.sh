#!/usr/bin/env bash
# End-to-end checks of install.sh in throwaway config directories.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
export CLAUDE_CONFIG_DIR="$T/claude" CODEX_HOME="$T/codex"
fails=0
ok() { printf 'ok   %s\n' "$1"; }
ko() { printf 'FAIL %s\n' "$1"; fails=$((fails + 1)); }
check() { if eval "$2"; then ok "$1"; else ko "$1"; fi; }

# Existing user state the router must keep.
mkdir -p "$CLAUDE_CONFIG_DIR/agents" "$CODEX_HOME"
printf '# My rules\n\nAlways answer in French.\n' >"$CLAUDE_CONFIG_DIR/CLAUDE.md"
printf 'my own agent\n' >"$CLAUDE_CONFIG_DIR/agents/worker.md"
printf '{"permissions":{"defaultMode":"auto"}}\n' >"$CLAUDE_CONFIG_DIR/settings.json"
printf 'approval_policy = "never"\nsandbox_mode = "danger-full-access"\n' >"$CODEX_HOME/config.toml"
cp "$CLAUDE_CONFIG_DIR/settings.json" "$T/settings.orig"
cp "$CODEX_HOME/config.toml" "$T/config.orig"

# Dry run changes nothing.
"$ROOT/install.sh" --dry-run >/dev/null
check "dry run leaves CLAUDE.md alone" "! grep -q native-model-router '$CLAUDE_CONFIG_DIR/CLAUDE.md'"
check "dry run creates no agent" "[ ! -e '$CODEX_HOME/agents' ]"

# Install.
"$ROOT/install.sh" --claude --codex >/dev/null
check "user text kept in CLAUDE.md" "grep -q 'Always answer in French.' '$CLAUDE_CONFIG_DIR/CLAUDE.md'"
check "router block in CLAUDE.md" "grep -q 'ROUTER_MODE: AUTO' '$CLAUDE_CONFIG_DIR/CLAUDE.md'"
check "router block in AGENTS.md" "grep -q 'ROUTER_MODE: AUTO' '$CODEX_HOME/AGENTS.md'"
for f in Explore chore worker reviewer; do
  check "claude agent $f installed" "cmp -s '$ROOT/claude/agents/$f.md' '$CLAUDE_CONFIG_DIR/agents/$f.md'"
done
for f in fast_explorer balanced_worker deep_reviewer; do
  check "codex agent $f installed" "cmp -s '$ROOT/codex/agents/$f.toml' '$CODEX_HOME/agents/$f.toml'"
done
check "stats scripts executable" "[ -x '$CLAUDE_CONFIG_DIR/router/stats.py' ] && [ -x '$CODEX_HOME/router_stats.py' ]"
check "replaced agent backed up" "grep -rqx 'my own agent' '$CLAUDE_CONFIG_DIR/.native-model-router-backup'"
check "settings.json untouched" "cmp -s '$T/settings.orig' '$CLAUDE_CONFIG_DIR/settings.json'"
check "config.toml untouched" "cmp -s '$T/config.orig' '$CODEX_HOME/config.toml'"

# Idempotent.
cp "$CLAUDE_CONFIG_DIR/CLAUDE.md" "$T/claude.md.1"
"$ROOT/install.sh" --claude --codex >/dev/null
check "second install changes nothing" "cmp -s '$T/claude.md.1' '$CLAUDE_CONFIG_DIR/CLAUDE.md'"
check "one router block only" "[ \"\$(grep -c 'native-model-router:begin' '$CLAUDE_CONFIG_DIR/CLAUDE.md')\" = 1 ]"

# Uninstall restores the previous state.
"$ROOT/install.sh" --uninstall --claude --codex >/dev/null
check "CLAUDE.md back to user text" "[ \"\$(cat '$CLAUDE_CONFIG_DIR/CLAUDE.md')\" = \"\$(printf '# My rules\n\nAlways answer in French.')\" ]"
check "AGENTS.md removed (router only)" "[ ! -e '$CODEX_HOME/AGENTS.md' ]"
check "user agent restored" "[ \"\$(cat '$CLAUDE_CONFIG_DIR/agents/worker.md')\" = 'my own agent' ]"
check "router agents removed" "[ ! -e '$CLAUDE_CONFIG_DIR/agents/Explore.md' ] && [ ! -e '$CODEX_HOME/agents/fast_explorer.toml' ]"
check "settings.json still untouched" "cmp -s '$T/settings.orig' '$CLAUDE_CONFIG_DIR/settings.json'"

# An earlier unmarked copy of the policy is replaced, not duplicated.
rm -rf "$CODEX_HOME/agents"
cp "$ROOT/codex/AGENTS.md" "$CODEX_HOME/AGENTS.md"
"$ROOT/install.sh" --codex >/dev/null
check "unmarked copy not duplicated" "[ \"\$(grep -c '^ROUTER_MODE:' '$CODEX_HOME/AGENTS.md')\" = 1 ]"

# Stats scripts run on empty logs.
check "claude stats runs" "HOME='$T' python3 '$ROOT/claude/router/stats.py' 1 >/dev/null"
check "codex stats runs" "HOME='$T' python3 '$ROOT/codex/router_stats.py' 1 >/dev/null"

if [ "$fails" != 0 ]; then
  echo "$fails check(s) failed"
  exit 1
fi
echo "all checks passed"
