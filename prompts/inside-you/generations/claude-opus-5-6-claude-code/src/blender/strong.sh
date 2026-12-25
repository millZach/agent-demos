#!/bin/bash
# strong.sh: every Blender picture of the first look in strong colours and the detail light, to /root/done/insideyou/<part>/pictures/strong
cd /root/work/insideyou; D=/root/done/insideyou; W=2560 H=1600 S=110; mkdir -p tmp/strong $D/{neuron,spine,membrane,mito}/pictures/strong
( SHOT="D whole tmp/strong/n_whole.png 2560 1440 128 D body tmp/strong/n_body.png 2560 1440 128 D twigs tmp/strong/n_twigs.png 2560 1440 128" lead/card.sh blender -b neuron/neuron.blend -t 8 -P neuron/shot.py 2>&1 | grep -E "rror|Saved" | grep -v HIP
  cp tmp/strong/n_whole.png $D/neuron/pictures/strong/1_whole.png; cp tmp/strong/n_body.png $D/neuron/pictures/strong/2_cell_body.png; cp tmp/strong/n_twigs.png $D/neuron/pictures/strong/3_branch_tips.png ) &
( cd spine; L=mix ./pictures.sh $W $H $S cut cutclose whole synapse end; for v in cut cutclose whole synapse end; do cp tmp/$v.png $D/spine/pictures/strong/; done ) &
( cd membrane; ./pictures.sh $W $H $S cut cutclose close whole; for v in cut cutclose close whole; do cp tmp/$v.png $D/membrane/pictures/strong/; done ) &
( cd mito; for v in whole long across cristae; do [ $v = whole ] && export G=1.15 || unset G; ./shot.sh $v $S $W $H >/dev/null 2>&1; tail -3 tmp/shot_$v.log | head -1; cp tmp/$v.png $D/mito/pictures/strong/; done ) &
wait; date; ls -la $D/*/pictures/strong; echo READY
