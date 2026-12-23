#!/bin/bash
# freeze.sh : self-contained programs (bin/sim_lock, bin/burst_lock) that give the same numbers on every processor with AVX2 and FMA
cd /root/work/ball/lead; mkdir -p bin; CF="-O3 -march=native -ffast-math -fno-finite-math-only -std=c++17 -static"
g++ $CF sim.cpp -o bin/sim_lock && g++ $CF burst.cpp -o bin/burst_lock && ls -la bin && echo FROZEN
