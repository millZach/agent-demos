#!/bin/bash
# starts the drawer of the final film once; safe to call again. bash film/final.sh
cd /root/work/insideyou; exec 7> tmp/final.lock; flock -n 7 || { echo "runs already"; exit 0; }; rm -f film/STOP_FINAL
nohup setsid .venv/bin/python -u film/final.py "$@" >> tmp/final.log 2>&1 < /dev/null &
sleep 1; echo started
