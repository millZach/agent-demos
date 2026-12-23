#!/bin/bash
# people/both.sh    bare skin and assets of everybody, both scenes (no heads, hair, clothes)
cd /root/work/wideopen; export SKIP="head hair cloth"; bash people/make.sh late 4 3 8 6 7 2 5 9 > logs/people_makelate.log 2>&1; bash people/make.sh sit 5 4 6 3 7 9 8 2 > logs/people_make.log 2>&1
