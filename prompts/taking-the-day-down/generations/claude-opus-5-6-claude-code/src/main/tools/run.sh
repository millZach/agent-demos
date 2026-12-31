#!/usr/bin/env bash
# Every step goes through this. While the film was made the card was shared with other films and this script waited for its turn; here it just runs the command.
# LIMIT: seconds after which it gives up
cd "$(dirname "$0")/.." || exit 1
start=$SECONDS; nice -n 5 timeout "${LIMIT:-86400}" "$@"; code=$?; echo "[run.sh] exit $code after $((SECONDS - start)) s"; exit $code
