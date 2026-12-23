#!/bin/bash
# stops only my own make, solver runs and builds
pkill -f "^bash src/sleeves/[m]ake.sh"; pkill -f "^bash src/sleeves/[s]ims.sh"; pkill -f "^./[s]im .*_[RL].tmp.f32"; sleep 1; pgrep -af "[s]rc/sleeves|_[RL].tmp.f32" | cut -c1-100
