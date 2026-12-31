#!/bin/bash
# makes all computed data of the kitchen again (cache/kitchen)
cd /root/worlds
./W -p -m 3 -t 3 src/kitchen/tex.py
./W -m 3 -t 4 src/kitchen/laundry_sim.py
