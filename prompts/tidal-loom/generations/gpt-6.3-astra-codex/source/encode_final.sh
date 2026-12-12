#!/usr/bin/env bash
# Run from the project root with FFmpeg built with libx264 and libzimg.
# The Tidal Loom, scene faa052d59dde24174364, 900 native sRGB PNGs at 30 fps.
set -euo pipefail
test ! -e final.mp4 || { echo 'final.mp4 already exists' >&2; exit 1; }
# Convert the full-range sRGB transfer curve and RGB matrix to limited-range BT.709.
# Use left-sited chroma, spline36 subsampling and error diffusion at 8 bits.
nice -n 15 ffmpeg -nostdin -hide_banner -nostats -stats_period 5 -progress pipe:1 -xerror -n \
  -hwaccel none -threads 2 -framerate 30 -start_number 1 -i frames/frame_%04d.png \
  -i Undertow-excerpt.wav -map 0:v:0 -map 1:a:0 -map_metadata -1 -map_chapters -1 \
  -filter_threads 1 \
  -vf 'format=gbrp,zscale=matrixin=gbr:transferin=iec61966-2-1:primariesin=bt709:rangein=full:matrix=bt709:transfer=bt709:primaries=bt709:range=limited:chromal=left:filter=spline36:dither=error_diffusion,format=yuv420p,setsar=1' \
  -c:v libx264 -threads:v 4 -preset slow -crf 15 -profile:v high -pix_fmt yuv420p \
  -x264-params aq-mode=3:aq-strength=0.9 -color_primaries bt709 -color_trc bt709 \
  -colorspace bt709 -color_range tv -chroma_sample_location left \
  -fps_mode:v cfr -r:v 30 -video_track_timescale 30000 \
  -c:a aac -b:a 320k -ar:a 48000 -ac:a 2 -t 30.000 \
  -movflags +faststart+write_colr final.next.mp4
mv -n final.next.mp4 final.mp4
