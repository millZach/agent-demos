#!/bin/bash
# assemble.sh <graded dir> <ext> <sound.wav> <out.mp4> [fps in 60] [step 1] [crf 15] [height 1440] [preset slow] : frames + sound -> one MP4 (H.264, bt709, fast start)
cd /root/work/alice; d=$1; ext=$2; wav=$3; out=$4; fps=${5:-60}; step=${6:-1}; crf=${7:-15}; h=${8:-1440}; pre=${9:-slow}; t=$(mktemp -d tmp/asm.XXXX)
i=0; for f in $(seq 0 $step 2399); do ln -s "$(realpath $d)/$(printf %05d $f).$ext" $t/$(printf %05d $i).$ext; i=$((i+1)); done
nice -n 10 ffmpeg -hide_banner -loglevel warning -y -framerate $((fps/step)) -i $t/%05d.$ext -i "$wav" -map 0:v -map 1:a \
  -vf "scale=-2:$h:flags=lanczos:in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p" -c:v libx264 -preset $pre -crf $crf -threads ${AT:-6} -profile:v high -x264-params "colorprim=bt709:transfer=bt709:colormatrix=bt709:keyint=$((fps/step*2))" \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 -c:a aac -b:a 384k -ar 48000 -movflags +faststart -t 40 "$out.part.mp4" && mv "$out.part.mp4" "$out"; rm -rf $t
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration,sample_rate,channels -show_entries format=duration,size,bit_rate -of compact "$out"
