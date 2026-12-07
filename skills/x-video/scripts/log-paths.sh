#!/usr/bin/env bash
# Print every log file that belongs to the builder of <project_dir>. Runs on the build host.
# Usage: log-paths.sh <claude|codex|cursor> <project_dir>
# Output: one path per line - the project's own builder logs, then the agent's session
# logs outside the project (Claude .jsonl and its sub agents, Codex rollout, Cursor chat).
# Feed them to tally.py and audit_paths.py, and lock them away with the project in Step 8.
set -uo pipefail
[ $# -eq 2 ] || { sed -n '2,6p' "$0"; exit 2; }
family=$1 dir=$(realpath "$2")
session=$(cat "$dir/logs/session" 2>/dev/null) || { echo "FAILED: no session recorded in $dir/logs/session" >&2; exit 1; }
ls "$dir"/logs/builder-*.log 2>/dev/null
case $family in
  claude)
    find "$HOME/.claude/projects" -name "$session.jsonl" 2>/dev/null
    find "$HOME/.claude/projects" -path "*/$session/*" -name '*.jsonl' 2>/dev/null ;;
  codex)
    find "$HOME/.codex/sessions" -name "*$session*.jsonl" 2>/dev/null ;;
  cursor)
    find "$HOME/.cursor/chats" -maxdepth 2 -type d -name "$session" 2>/dev/null ;;
esac
