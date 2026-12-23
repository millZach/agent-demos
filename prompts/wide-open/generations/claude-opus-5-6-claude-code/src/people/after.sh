#!/bin/bash
# waits for the late clothes of 3 9 6 7 5 2, then bare skin and assets again for everybody else (no heads, hair, clothes)
cd /root/work/wideopen; for i in $(seq 400); do [ $(grep -c SAVED logs/people_makelate2.log) -ge 6 ] && break; sleep 2; done
SKIP="head hair cloth" bash people/make.sh late 4 8 > logs/people_makelate.log 2>&1; SKIP="head hair cloth" bash people/make.sh sit 5 4 6 3 9 8 7 2 > logs/people_make.log 2>&1
