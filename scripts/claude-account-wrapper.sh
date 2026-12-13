#!/bin/sh
# Picks the Claude account by the folder the VS Code extension starts Claude in
#
# VS Code itself doesn't get CLAUDE_CONFIG_DIR, so the extension lists past
# sessions from ~/.claude/projects. Both accounts keep their sessions there,
# each .claude-session/projects is a link to it:
#   ln -s ~/.claude/projects ~/grimoire/desires/.claude-session/projects
#   ln -s ~/.claude/projects ~/grimoire/pacts/.claude-session/projects
case "$PWD/" in
  "$HOME/grimoire/desires/"*) export CLAUDE_CONFIG_DIR="$HOME/grimoire/desires/.claude-session" ;;
  *) export CLAUDE_CONFIG_DIR="$HOME/grimoire/pacts/.claude-session" ;;
esac
echo "$(date '+%F %T') $PWD -> $CLAUDE_CONFIG_DIR" >> "${XDG_RUNTIME_DIR:-/tmp}/claude-wrapper.log"
exec "$@"
