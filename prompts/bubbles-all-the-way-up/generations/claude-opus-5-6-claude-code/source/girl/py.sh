#!/bin/bash
# bash girl/py.sh script.py ...      the machine's shared Python together with numba from the project's lib/ (same versions as the own Python I had before). If one of them is missing, env.sh makes an own one in out/girl/py
R=.
if [ -x py/bin/python ] && [ -d $R/lib/numba ]; then PYTHONPATH=$R/lib${PYTHONPATH:+:$PYTHONPATH} exec py/bin/python "$@"; fi
[ -x $R/out/girl/py/bin/python ] || PLANCK=$R bash "$(dirname "$0")/env.sh" >&2; exec $R/out/girl/py/bin/python "$@"
