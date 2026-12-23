#!/bin/bash
# puts the looked-at blends in place, whichever were rebuilt, and writes dress.json
cd /root/work/alice; put(){ [ -f tmp/drs_$1.blend ] && mv tmp/drs_$1.blend assets/$2.blend; }
put billow dress; put float dress_float; put drop dress_drop
/root/tools/py/bin/python src/dress/times.py tmp/drs_billow.parts.json; ls -la assets/dress*
