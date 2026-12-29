#!/usr/bin/env bash
# Every Blender run for this job goes through here. Blender jobs from all projects on the build host take turns through one shared lock.
#   ./blender.sh background script.py [args]   Blender with no window. The script ending ends Blender.
#   ./blender.sh window script.py [args]       Blender with a real window on a virtual screen. Your script must quit Blender.
# Limits per run: 5 minutes, 4 GB of memory, one graphics card (RTX 4060, 8 GB). Args reach the script after "--".
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
mode=${1:?background or window}; script=$(readlink -f "${2:?a script}"); shift 2
[ -f "$script" ] || { echo "no such script: $script" >&2; exit 2; }
used=$(du -sm "$here" | cut -f1); [ "$used" -le 2048 ] || { echo "this folder holds ${used} MB, the limit is 2048 MB: delete old saves first" >&2; exit 75; }
asked=$(date +%s)
exec 8>>"$HOME/.render.lock"
flock -w 1800 8 || { echo "another project held the lock for 30 minutes, nothing was started: try again" >&2; exit 75; }
for _ in $(seq 1 30); do free=$(awk '/MemAvailable/ {print int($2/1048576)}' /proc/meminfo); [ "$free" -ge 6 ] && break; sleep 10; done
[ "$free" -ge 6 ] || { echo "only $free GB of memory available, 6 needed: try again later" >&2; exit 75; }
disk=$(df --output=avail -BG /home | tail -1 | tr -dc 0-9); [ "$disk" -ge 40 ] || { echo "only $disk GB of disk free, 40 needed" >&2; exit 75; }
began=$(date +%s)
case "$mode" in
  background) run=(blender -b --factory-startup) ;;
  window) run=(xvfb-run -a -s "-screen 0 1600x1000x24" blender --factory-startup) ;;
  *) echo "mode must be background or window" >&2; exit 2 ;;
esac
timeout -k 5 300 systemd-run --user --scope --quiet --collect -p MemoryMax=4G -p MemorySwapMax=0 -p CPUWeight=40 \
  nice -n 10 ionice -c 3 "${run[@]}" -t 8 --python-exit-code 3 -P "$script" -- "$@" 8>&-
code=$?
[ $code -eq 124 ] && echo "stopped at the 5 minute limit" >&2
[ $code -eq 137 ] && echo "stopped: over 4 GB of memory, or killed at the limit" >&2
printf '%s\t%s\t%s\twait=%ss\trun=%ss\texit=%s\n' "$(date -d @$began +%H:%M:%S)" "$mode" "$(basename "$script")" $((began-asked)) $(( $(date +%s)-began )) $code >> "$here/blender-jobs.log"
exit $code
