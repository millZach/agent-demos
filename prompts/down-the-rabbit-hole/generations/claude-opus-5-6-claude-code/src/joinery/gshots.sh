#!/bin/bash
# gshots.sh <names> [res] [spp]  close-ups of the last test build on a queued card
cd /root/work/alice
B=${B:-tmp/joinery_test.blend}
timeout ${LIM:-105} bin/blg src/joinery/shots.py $B "$1" "${2:-1400x930}" "${3:-64}" 2>&1 | grep "SHOT\|Error\|wait"
