# go.sh : full build, then test shots of what is named; everything in one background chain
cd /root/work/alice
bin/bl src/props/build.py > logs/props_build.log 2>&1 && bin/bl src/props/shots.py assets/props.blend "$@" > logs/props_shots.log 2>&1
