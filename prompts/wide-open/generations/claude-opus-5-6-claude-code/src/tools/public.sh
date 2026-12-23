#!/bin/bash
# public.sh FILM.mp4       on the farm: the copies for the public page, from the finished film. out/public/final.mp4 (1024x576, 60 a second, at most 35 MB, two passes) for the site. Processor only.
# Why so small: 107 seconds this full of leaves, feathers and petals are too much for 720p at 35 MB. VMAF against the film at 1080p: 1280x720 54, 1152x648 57, 1024x576 59, 960x540 59. ipratio and keyint: with the usual values every key frame was a little softer than its neighbours, once every four seconds.
cd /root/work/wideopen || exit 2; f=$1; O=out/public; mkdir -p $O; t0=$SECONDS
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f"); V=$(python3 -c "print(int((34.6e6 * 8 / $D - 128000) * .992))"); echo "$D s, video $V bit/s"
X="-vf scale=1024:576:flags=lanczos,hqdn3d=1:1:3:3,format=yuv420p -c:v libx264 -preset veryslow -b:v $V -maxrate 9M -bufsize 14M -profile:v high -level 4.2 -bf 8 -psy-rd 0.4:0.0 -aq-mode 3 -aq-strength 0.8 -deblock 1:1 -qcomp 0.65 -x264-params ipratio=1.1:keyint=600 -threads 12 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv"
nice -n 10 ffmpeg -y -v error -i "$f" $X -pass 1 -passlogfile $O/p -an -f null /dev/null && nice -n 10 ffmpeg -y -v error -i "$f" $X -pass 2 -passlogfile $O/p -c:a aac -b:a 128k -movflags +faststart $O/final.part.mp4 && mv $O/final.part.mp4 $O/final.mp4
ls -la $O/final.mp4; ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration,bit_rate -of compact $O/final.mp4; echo "$((SECONDS - t0)) s, PUBLIC READY"
