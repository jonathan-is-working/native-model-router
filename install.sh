#!/usr/bin/env bash
# Install, update or remove the native model router for Claude Code and Codex.
#
#   ./install.sh                 install for every tool found (~/.claude, ~/.codex)
#   ./install.sh --claude        Claude Code only (--codex: Codex only)
#   ./install.sh --dry-run       print what would change, change nothing
#   ./install.sh --uninstall     remove the router and restore the files it replaced
#
# Honours CLAUDE_CONFIG_DIR and CODEX_HOME. Never touches settings.json, config.toml,
# permissions, sandbox, approval policy or the main model.
set -euo pipefail

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
CODEX_DIR="${CODEX_HOME:-$HOME/.codex}"
BEGIN="<!-- native-model-router:begin -->"
END="<!-- native-model-router:end -->"
MANIFEST_NAME=".native-model-router.manifest"
STAMP="$(date +%Y%m%d-%H%M%S)"

want_claude="" want_codex="" dry="" uninstall=""
for arg in "$@"; do
  case "$arg" in
    --claude) want_claude=1 ;;
    --codex) want_codex=1 ;;
    --dry-run) dry=1 ;;
    --uninstall) uninstall=1 ;;
    -h|--help) sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option: $arg (see --help)" >&2; exit 2 ;;
  esac
done
if [ -z "$want_claude$want_codex" ]; then
  { [ -d "$CLAUDE_DIR" ] || command -v claude >/dev/null 2>&1; } && want_claude=1
  { [ -d "$CODEX_DIR" ] || command -v codex >/dev/null 2>&1; } && want_codex=1
  if [ -z "$want_claude$want_codex" ]; then
    echo "Neither Claude Code nor Codex found. Use --claude or --codex to install anyway." >&2
    exit 1
  fi
fi

say() { printf '%s\n' "$*"; }
run() { if [ -n "$dry" ]; then say "  would: $*"; else "$@"; fi; }

# Copy one file, backing up a different file already at the destination.
put() { # src dest config_dir
  local src="$1" dest="$2" dir="$3" backup="-"
  if [ -f "$dest" ] && cmp -s "$src" "$dest"; then
    say "  unchanged ${dest#"$dir"/}"
  else
    if [ -f "$dest" ] && ! in_manifest "$dir" "$dest"; then
      backup="$dir/.native-model-router-backup/$STAMP/${dest#"$dir"/}"
      run mkdir -p "$(dirname "$backup")"
      run cp -p "$dest" "$backup"
      say "  backup  ${dest#"$dir"/} -> ${backup#"$dir"/}"
    fi
    run mkdir -p "$(dirname "$dest")"
    run cp "$src" "$dest"
    say "  install ${dest#"$dir"/}"
  fi
  record "$dir" "$dest" "$backup"
}

# Manifest: one "path<TAB>backup" line per installed file; the first backup recorded wins.
in_manifest() { # dir path
  [ -f "$1/$MANIFEST_NAME" ] && awk -F'\t' -v p="$2" '$1==p{found=1} END{exit !found}' "$1/$MANIFEST_NAME"
}
record() { # dir path backup
  [ -n "$dry" ] && return 0
  in_manifest "$1" "$2" && return 0
  printf '%s\t%s\n' "$2" "$3" >>"$1/$MANIFEST_NAME"
}

# Print a file without the managed block.
strip_block() { # file
  awk -v b="$BEGIN" -v e="$END" '$0==b{skip=1;next} $0==e{skip=0;next} !skip' "$1"
}

# Insert or replace the managed block in CLAUDE.md / AGENTS.md, keeping the user's own text.
put_block() { # src dest dir
  local src="$1" dest="$2" dir="$3" tmp
  tmp="$(mktemp)"
  if [ -f "$dest" ]; then
    if cmp -s "$src" "$dest"; then
      : # an earlier unmarked copy of the same policy: replace it with the marked block
    else
      strip_block "$dest" | awk 'NF{last=NR} {line[NR]=$0} END{for(i=1;i<=last;i++) print line[i]}' >"$tmp"
      [ -s "$tmp" ] && printf '\n' >>"$tmp"
    fi
  fi
  { printf '%s\n' "$BEGIN"; cat "$src"; printf '%s\n' "$END"; } >>"$tmp"
  if [ -f "$dest" ] && cmp -s "$tmp" "$dest"; then
    say "  unchanged ${dest#"$dir"/} (router block)"
  else
    if [ -f "$dest" ] && [ ! -f "$dir/.native-model-router-backup/original-$(basename "$dest")" ]; then
      run mkdir -p "$dir/.native-model-router-backup"
      run cp -p "$dest" "$dir/.native-model-router-backup/original-$(basename "$dest")"
      say "  backup  $(basename "$dest") -> .native-model-router-backup/original-$(basename "$dest")"
    fi
    run mkdir -p "$(dirname "$dest")"
    run cp "$tmp" "$dest"
    say "  install $(basename "$dest") (router block)"
  fi
  rm -f "$tmp"
}

remove_block() { # dest
  local dest="$1" tmp
  [ -f "$dest" ] && grep -qxF "$BEGIN" "$dest" || return 0
  tmp="$(mktemp)"
  strip_block "$dest" | awk 'NF{last=NR} {line[NR]=$0} END{for(i=1;i<=last;i++) print line[i]}' >"$tmp"
  if [ -s "$tmp" ]; then run cp "$tmp" "$dest"; say "  removed router block from $(basename "$dest")"
  else run rm -f "$dest"; say "  removed $(basename "$dest") (it held only the router)"; fi
  rm -f "$tmp"
}

uninstall_dir() { # dir instructions_file
  local dir="$1" m="$1/$MANIFEST_NAME" path backup
  say "$dir"
  remove_block "$dir/$2"
  if [ -f "$m" ]; then
    while IFS="	" read -r path backup; do
      if [ "$backup" != "-" ] && [ -f "$backup" ]; then
        run cp -p "$backup" "$path"; say "  restore ${path#"$dir"/}"
      elif [ -f "$path" ]; then
        run rm -f "$path"; say "  remove  ${path#"$dir"/}"
      fi
    done <"$m"
    run rm -f "$m"
  fi
  [ -d "$dir/.native-model-router-backup" ] && say "  backups kept in $dir/.native-model-router-backup"
  return 0
}

install_claude() {
  local d="$CLAUDE_DIR" f
  say "Claude Code -> $d"
  put_block "$SRC/claude/CLAUDE.md" "$d/CLAUDE.md" "$d"
  for f in "$SRC"/claude/agents/*.md; do put "$f" "$d/agents/$(basename "$f")" "$d"; done
  for f in stats.py prices.json BENCHMARK.md bench/ab.py bench/tasks.example.json; do
    put "$SRC/claude/router/$f" "$d/router/$f" "$d"
  done
  [ -n "$dry" ] || chmod +x "$d/router/stats.py" "$d/router/bench/ab.py"
}

install_codex() {
  local d="$CODEX_DIR" f
  say "Codex -> $d"
  put_block "$SRC/codex/AGENTS.md" "$d/AGENTS.md" "$d"
  for f in "$SRC"/codex/agents/*.toml; do put "$f" "$d/agents/$(basename "$f")" "$d"; done
  put "$SRC/codex/router_stats.py" "$d/router_stats.py" "$d"
  [ -n "$dry" ] || chmod +x "$d/router_stats.py"
}

if [ -n "$uninstall" ]; then
  [ -n "$want_claude" ] && uninstall_dir "$CLAUDE_DIR" CLAUDE.md
  [ -n "$want_codex" ] && uninstall_dir "$CODEX_DIR" AGENTS.md
  say "Done. Open a new session for it to take effect."
  exit 0
fi

[ -n "$want_claude" ] && install_claude
[ -n "$want_codex" ] && install_codex
say "Done. Open a new session: running sessions do not reload these files."
[ -n "$want_claude" ] && say "Measure Claude Code: python3 $CLAUDE_DIR/router/stats.py 7"
[ -n "$want_codex" ] && say "Measure Codex:       python3 $CODEX_DIR/router_stats.py 7"
exit 0
