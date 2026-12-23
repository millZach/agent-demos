#!/bin/bash
# publish.sh "<logs that must end in EXIT 0>" <checks...>: wait for drawings, rebuild books.blend, render checks
cd /root/work/alice; for l in $1; do until tail -n1 logs/$l | grep -q EXIT; do sleep 1; done; done; shift
T=6 bin/bl src/books/build.py > logs/books_build.log 2>&1; echo EXIT $? >> logs/books_build.log
exec bash src/books/check.sh "$@"
