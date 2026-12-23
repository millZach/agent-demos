# bash sound/build_A.sh [music|effects|both]    the sound of the film with music A -> sound/out/mix_A.wav/.m4a, log sound/out/build_A.log
cd /root/work/lastminute; w=${1:-both}
{ date +"start %H:%M:%S"; [ -s sound/index.json ] || py/bin/python sound/orch.py > sound/out/index.log 2>&1      # once: measures the pitch and the attack of every recorded note
[ $w = effects ] || { nice -n 10 py/bin/python sound/play.py A > sound/out/play_A.log 2>&1 && echo "music ok"; } &
[ $w = music ] || { nice -n 10 py/bin/python sound/effects.py > sound/out/effects.log 2>&1 && echo "effects ok"; } &
wait; nice -n 10 py/bin/python sound/mix.py A; date +"END %H:%M:%S"; } > sound/out/build_A.log 2>&1
