#!/bin/sh
# Link every skill in this repo into ~/.agents/skills (read by Codex and other agents) and
# ~/.claude/skills (Claude Code), and executable tools in bin/ into ~/.local/bin.
# Re-running is safe; existing non-link entries are left alone.
set -eu
repo=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$HOME/.agents/skills" "$HOME/.claude/skills" "$HOME/.local/bin"
for dir in "$repo"/skills/*/; do
  name=$(basename "$dir")
  for target in "$HOME/.agents/skills/$name:$repo/skills/$name" "$HOME/.claude/skills/$name:../../.agents/skills/$name"; do
    link=${target%%:*} src=${target#*:}
    if [ -e "$link" ] && [ ! -L "$link" ]; then
      echo "skip $link: exists and is not a symlink" >&2
      continue
    fi
    ln -sfn "$src" "$link"
    echo "linked $link -> $src"
  done
done
if [ -d "$repo/bin" ]; then
  for tool in "$repo"/bin/*; do
    [ -f "$tool" ] && [ -x "$tool" ] || continue
    name=$(basename "$tool")
    case "$name" in test_*|*.py) continue ;; esac
    link="$HOME/.local/bin/$name"
    if [ -e "$link" ] && [ ! -L "$link" ]; then
      echo "skip $link: exists and is not a symlink" >&2
      continue
    fi
    ln -sfn "$tool" "$link"
    echo "linked $link -> $tool"
  done
fi
echo
echo "Add snippets/global-instructions.md to ~/.claude/CLAUDE.md and ~/.codex/AGENTS.md."
