#!/bin/bash
# everything of the moth from nothing. Run in /root/worlds
set -e
cd /root/worlds
./W -p -m 3 -t 3 src/moth/wingtex.py
./W -p -m 3 -t 8 src/moth/dry/check.py
./W -m 7 -t 4 src/common/shot.py moth 14.2 2560x1440 512 q=still exr name=still_wings2
./W -m 7 -t 4 src/common/shot.py moth 12.3 2560x1440 512 q=still exr name=still_desk2
