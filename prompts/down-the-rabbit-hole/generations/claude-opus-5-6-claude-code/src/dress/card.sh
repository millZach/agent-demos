#!/bin/bash
# card.sh <shot.py args...>   wait for a card, and only then pause my simulation and render
cd /root/work/alice; WHO=alice-dress gpu bash src/dress/solo.sh bin/bl src/dress/shot.py "$@" 2>&1 | grep -E "SHOT|Error"
