#!/bin/bash
# join3.sh <night folder> <sound> <out.mp4> [step 2 = 30 a second, 1 = 60] [first last]: day pictures film/day + night pictures, each present and full size, with sound
cd /work/atease; N=$1; S=$2; O=$3; st=${4:-2}; a=${5:-1}; b=${6:-3828}; r=$((60 / st)); mkdir -p tmp/j; L=tmp/j/$(basename $O).txt; : > $L; m=0
for ((g=a; g<=b; g+=st)); do f=$(printf %05d $g).png; p=$N/$f; [ -s $p ] || p=film/day/$f; [ -s $p ] || { echo "missing $g"; m=$((m+1)); continue; }; echo "file '$PWD/$p'" >> $L; echo "duration $(python3 -c "print(1/$r)")" >> $L; done
[ $m -gt 0 ] && [ -z "$FORCE" ] && { echo "$m missing"; exit 1; }
ffmpeg -v error -y -r $r -f concat -safe 0 -i $L -ss $(python3 -c "print(($a-1)/60)") -i $S -map 0:v -map 1:a -r $r -vf scale=out_color_matrix=bt709:out_range=tv:flags=accurate_rnd+full_chroma_int -c:v libx264 -preset ${PRESET:-medium} -crf ${CRF:-15} -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 320k -shortest -movflags +faststart $O
ffprobe -v error -show_entries stream=codec_type,nb_frames,duration,width,height -of csv=p=0 $O; ls -la $O | cut -d' ' -f5
