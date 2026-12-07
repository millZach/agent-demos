#!/usr/bin/env bash
# Start, or resume, the builder for one X video entry. Runs on the build host, detached,
# so it survives the ssh session that started it.
#
# Usage: start-builder.sh <claude|codex|cursor> <model> <effort> <project_dir> <message_file>
#   claude: model is a Claude ID (claude-opus-5-5), effort low|medium|high|xhigh|max
#   codex:  model is an OpenAI ID (gpt-6-astra),   effort low|medium|high|xhigh|max|ultra
#   cursor: model is a Cursor ID without its effort suffix (gemini-4-hydrogen),
#           effort is that suffix (low|medium|high|xhigh); the script joins them.
#
# The first call starts a new session and records its ID in <project_dir>/logs/session.
# Every later call resumes that session with the new message (notes, "go", a fix).
# Writes: logs/builder-<n>.log (the agent's output), logs/timeline.txt (start and exit
# times), logs/builder.running (pid while it runs), logs/builder.exit (exit code when done).
set -euo pipefail
export PATH="$HOME/.local/share/mise/shims:$HOME/.local/bin:$PATH"

[ $# -eq 5 ] || { sed -n '2,16p' "$0"; exit 2; }
family=$1 model=$2 effort=$3
dir=$(realpath "$4") msg=$(realpath "$5")
logs="$dir/logs"
mkdir -p "$logs"
[ -s "$msg" ] || { echo "FAILED: message file is empty or missing: $msg"; exit 1; }
if [ -f "$logs/builder.running" ] && kill -0 "$(cat "$logs/builder.running")" 2>/dev/null; then
  echo "FAILED: a builder is already running here (pid $(cat "$logs/builder.running"))"; exit 1
fi

session=""
[ -f "$logs/session" ] && session=$(cat "$logs/session")
n=$(( $(ls "$logs" | grep -c '^builder-[0-9]*\.log$' || true) + 1 ))
log="$logs/builder-$n.log"
prompt=$(cat "$msg")

case $family in
  claude)
    if [ -z "$session" ]; then
      session=$(cat /proc/sys/kernel/random/uuid)
      echo "$session" > "$logs/session"
      resume=(--session-id "$session")
    else
      resume=(--resume "$session")
    fi
    # Any sub agent the builder starts (a team) runs on the same model.
    export CLAUDE_CODE_SUBAGENT_MODEL="$model"
    cmd=(claude -p --model "$model" --effort "$effort" --permission-mode bypassPermissions
         --output-format stream-json --verbose "${resume[@]}" "$prompt") ;;
  codex)
    common=(--json -m "$model" -c "model_reasoning_effort=$effort"
            --dangerously-bypass-approvals-and-sandbox --skip-git-repo-check)
    if [ -z "$session" ]; then
      cmd=(codex exec "${common[@]}" -C "$dir" "$prompt")
    else
      cmd=(codex exec resume "${common[@]}" "$session" "$prompt")
    fi ;;
  cursor)
    resume=()
    [ -n "$session" ] && resume=(--resume "$session")
    cmd=(cursor-agent -p --trust --force --model "$model-$effort" --output-format stream-json
         --workspace "$dir" "${resume[@]}" "$prompt") ;;
  *) echo "FAILED: family must be claude, codex or cursor"; exit 2 ;;
esac

rm -f "$logs/builder.exit"
touch "$logs/turn-started"
echo "$(date -Is) start $n $family $model $effort" >> "$logs/timeline.txt"
cd "$dir"
export XV_LOG="$log" XV_LOGS="$logs" XV_N="$n"
setsid bash -c '
  nice -n 10 "$@" > "$XV_LOG" 2>&1 < /dev/null
  code=$?
  echo "$(date -Is) exit $XV_N $code" >> "$XV_LOGS/timeline.txt"
  echo "$code" > "$XV_LOGS/builder.exit"
  rm -f "$XV_LOGS/builder.running"
' _ "${cmd[@]}" > /dev/null 2>&1 < /dev/null &   # no inherited output, or `ssh <build-host> ...` never returns
echo $! > "$logs/builder.running"

# codex and cursor name their session in the first lines of output.
if [ -z "$session" ]; then
  for _ in $(seq 1 90); do
    session=$(grep -m1 -oE '"(thread_id|session_id)":"[^"]+"' "$log" 2>/dev/null | head -1 | cut -d'"' -f4 || true)
    [ -n "$session" ] && { echo "$session" > "$logs/session"; break; }
    [ -f "$logs/builder.exit" ] && break
    sleep 1
  done
fi

echo "STARTED builder $n ($family $model $effort) pid $(cat "$logs/builder.running" 2>/dev/null || echo ended)"
echo "session: $(cat "$logs/session" 2>/dev/null || echo 'not recorded yet')"
echo "log: $log"
