#!/bin/bash
# cancel my own waiting card renders (dress only)
for p in $(pgrep -f "src/dress/card.sh"); do pkill -P $p; kill $p; done 2>/dev/null
