#!/bin/sh
# Picks the Claude account by the folder the VS Code extension starts Claude in
case "$PWD/" in
  "$HOME/grimoire/desires/"*) export CLAUDE_CONFIG_DIR="$HOME/grimoire/desires/.claude-session" ;;
  *) export CLAUDE_CONFIG_DIR="$HOME/grimoire/pacts/.claude-session" ;;
esac
echo "$(date '+%F %T') $PWD -> $CLAUDE_CONFIG_DIR" >> "${XDG_RUNTIME_DIR:-/tmp}/claude-wrapper.log"
exec "$@"
