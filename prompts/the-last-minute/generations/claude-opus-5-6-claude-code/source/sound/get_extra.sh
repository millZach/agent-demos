#!/bin/bash
# real recordings the orchestra library does not have. Mixkit, free licence (free for films, no credit needed)
cd /root/work/lastminute/sound; mkdir -p extra; cd extra
while read n id; do [ -s $n.wav ] || { curl -s -m 60 -A "Mozilla/5.0" -o $n.raw https://assets.mixkit.co/active_storage/sfx/$id/$id.wav; head -c 4 $n.raw | grep -q RIFF || curl -s -m 60 -A "Mozilla/5.0" -o $n.raw https://assets.mixkit.co/active_storage/sfx/$id/$id-preview.mp3; ffmpeg -v error -y -i $n.raw -ar 48000 -ac 2 $n.wav; rm -f $n.raw; } & done <<L
firework 2994
firework1 1689
firework2 2989
firework3 3104
firework4 2993
crowd 368
crowdtalk 364
cheer 462
cheer1 531
cheer2 975
wind 2658
windhigh 1267
blizzard 1153
fire 1330
match 2590
belltower 587
belllow 623
bellcall 603
bellhit 619
clockbig 1070
clockpend 1072
clockone 1061
stonewrite 3195
fizz 3181
clink 2936
bottles 525
pop 2364
poplong 2358
rocks 400
L
wait; for f in *.wav; do printf "%s %.1fs  " $f $(ffprobe -v error -show_entries format=duration -of csv=p=0 $f); done; echo
