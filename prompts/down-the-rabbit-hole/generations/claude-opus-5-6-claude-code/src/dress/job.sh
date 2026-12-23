#!/bin/bash
# job.sh <name> <command...>   run detached, one after another (lock), log in logs/dress_job_<name>.log ending in JOB END
cd /root/work/alice; n=$1; shift; rm -f logs/dress_job_$n.log
setsid nohup bash -c 'exec 9>tmp/drs_job.lock; flock 9; "$@"; echo "JOB END $?"' _ "$@" > logs/dress_job_$n.log 2>&1 < /dev/null &
