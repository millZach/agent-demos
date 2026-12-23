# setsid nohup bash lead/after_last.sh > out/after_last.txt 2>&1 < /dev/null &     goes on by itself when the last picture is drawn: is everything whole? draw again what is not; then the video with sound (lead/final_end.sh), and beside it the 87 year pictures
cd /root/work/lastminute; say() { echo "AFTER $(date -u +%H:%M:%S) $*"; }; say "waiting for the last picture"
for r in 1 2 3; do
  while pgrep -f "^python3 lead/final.py final " > /dev/null; do sleep 4; done
  nice -n 5 py/bin/python lead/whole.py final --move > out/lead/whole_$r.txt 2>&1; w=$?; say "$(tail -n 1 out/lead/whole_$r.txt | cut -c1-600)"
  [ $w = 0 ] && break
  say "drawing again what is missing"; python3 lead/final.py final 2560x1440 64 .02 12 both >> out/final_3.log 2>&1
done
[ $w = 0 ] || { say "STOPPED: pictures are still missing"; exit 1; }
( bash drum/all_stills.sh 4 > out/stills.log 2>&1; say "year pictures: $(tail -n 1 out/stills.log)" ) &
free -g | sed -n 2p; JOBS=${JOBS:-30} bash lead/final_end.sh final the_last_minute; say "film part over, exit $?"; wait; say ALL DONE
