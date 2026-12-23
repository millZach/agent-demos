#!/bin/bash
# people/all.sh [seats whose late clothes have to be danced again]    after new heads: skins, hair on clothes and assets of everybody in both scenes, then the pose check (about 5 minutes, no card)
cd /root/work/wideopen; for i in $(seq 100); do grep -q "HEADS DONE" logs/people_heads.log && break; sleep 3; done; r=""; for k in 4 3 8 6 7 2 5 9; do case " $* " in *" $k "*) ;; *) r="$r $k";; esac; done
{ [ -n "$1" ] && SKIP="head hair" bash people/make.sh late "$@"; [ -n "$r" ] && SKIP="head hair cloth" bash people/make.sh late $r; } > logs/people_makelate.log 2>&1; SKIP="head hair cloth" bash people/make.sh sit 5 4 6 3 7 9 8 2 > logs/people_make.log 2>&1; bash people/posecheck.sh > logs/people_pose.log 2>&1; echo "ALL DONE $(date +%T)" >> logs/people_pose.log
