#!/usr/bin/env bash
# The film maker's the build host driver. Owner: film maker. Work lives in the build host ~/Projects/floating-sakura-city/film/<tag>/.
#
#   tools/film.sh sync <tag>                 copy world/, tools/film.mjs and the music to the build host
#   tools/film.sh run <tag> [film.mjs args]  render (under the shared render lock; a --frames a:b range is
#                                            split into chunks so screenshots from others can run between them)
#   tools/film.sh encode <tag> <name.mp4> <crf> [WxH]   encode out/frames with the music
#   tools/film.sh pull <tag> <remote-path-under-tag> <local-dir>
#   tools/film.sh clean <tag>                delete that tag's scratch on the build host
set -euo pipefail
HOST="${SHOT_HOST:-buildhost}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CMD="$1"; TAG="$2"; shift 2
[[ "$TAG" =~ ^[a-z0-9_-]+$ ]] || { echo "bad tag" >&2; exit 64; }
BASE='$HOME/Projects/floating-sakura-city'
DIR="$BASE/film/$TAG"
SSH=(ssh -o ConnectTimeout=15 -o ServerAliveInterval=30 "$HOST")
CHUNK="${CHUNK:-150}"
# Everything started over SSH on the build host is protected from the memory guard, so a big job would get other
# services killed first. Renders and encodes go to the front of its queue instead, inside a memory cap.
ENV='export XDG_RUNTIME_DIR=/run/user/$(id -u);'
GUARD='choom -n 1000 -- systemd-run --user --scope --quiet -p MemoryMax=7G -p MemorySwapMax=2G --'

case "$CMD" in
  sync)
    tar -C "$ROOT" -czf - world tools/film.mjs music/take-b.mp3 | "${SSH[@]}" "mkdir -p \"$DIR/out\" && cd \"$DIR\" && rm -rf world && tar -xzf -"
    ;;
  run)
    ARGS=""; FRAMES=""
    while [ $# -gt 0 ]; do
      case "$1" in
        --frames) FRAMES="$2"; shift 2 ;;
        --scoutfile) "${SSH[@]}" "mkdir -p \"$DIR\" && cat > \"$DIR/scout.json\"" < "$2"; ARGS+=" --scout scout.json"; shift 2 ;;
        --evalfile) "${SSH[@]}" "mkdir -p \"$DIR\" && cat > \"$DIR/eval.js\"" < "$2"; ARGS+=" --eval eval.js"; shift 2 ;;
        *) ARGS+=" $(printf '%q' "$1")"; shift ;;
      esac
    done
    LOCK="exec 9>\"$BASE/render.lock\"; flock -w 2400 9 || { echo 'render lock busy' >&2; exit 75; }"
    if [ -n "$FRAMES" ]; then
      IFS=: read -r A B STEP <<<"$FRAMES"; STEP="${STEP:-1}"
      s=$A
      while [ "$s" -lt "$B" ]; do
        e=$((s + CHUNK * STEP)); [ "$e" -gt "$B" ] && e=$B
        # a killed or crowded-out block is run again: finished frames are kept. 2 means page errors: stop.
        for attempt in 1 2 3 4 5 6; do
          code=0
          "${SSH[@]}" "cd \"$DIR\" && $LOCK; $ENV $GUARD timeout -k 15 1500 node tools/film.mjs --out out/frames $ARGS --frames $s:$e:$STEP 9>&-" || code=$?
          [ "$code" -eq 0 ] && break
          echo "frames $s:$e failed with $code (attempt $attempt)" >&2
          if [ "$code" -eq 2 ] || [ "$attempt" -eq 6 ]; then exit "$code"; fi
          sleep 60
        done
        s=$e
      done
    else
      "${SSH[@]}" "cd \"$DIR\" && $LOCK; $ENV $GUARD timeout -k 15 1500 node tools/film.mjs --out out $ARGS 9>&-"
    fi
    ;;
  encode)
    # encode <tag> <name.mp4> <crf | bitrate like 14500k for two passes> [WxH]
    NAME="$1"; RATE="$2"; SIZE="${3:-}"
    # the frames are JPEGs (full range, BT.601); the film is BT.709 video
    VF="scale=${SIZE:+${SIZE/x/:}:}in_range=pc:in_color_matrix=bt601:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int${SIZE:++lanczos},format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709"
    FPS="${FPS:-60}"
    # a long GOP: a fresh keyframe in the middle of a held shot shows as a small jump
    IN="$GUARD ffmpeg -hide_banner -loglevel error -y -framerate $FPS -i out/frames/f%05d.jpg"
    X264="-vf '$VF' -c:v libx264 -preset slow -g 600 -keyint_min 30 -color_primaries bt709 -color_trc bt709 -colorspace bt709 -t 20"
    OUT="-i music/take-b.mp3 -map 0:v -map 1:a -c:a aac -b:a 224k"
    TAIL="-movflags +faststart out/$NAME"
    case "$RATE" in
      *k) ENC="$IN $X264 -b:v $RATE -pass 1 -passlogfile out/pass -an -f null /dev/null && nice -n 5 $IN $OUT $X264 -b:v $RATE -pass 2 -passlogfile out/pass $TAIL" ;;
      *) ENC="$IN $OUT $X264 -crf $RATE $TAIL" ;;
    esac
    "${SSH[@]}" "cd \"$DIR\" && $ENV nice -n 5 $ENC && ls -l out/$NAME"
    ;;
  pull)
    mkdir -p "$2"
    "${SSH[@]}" "cd \"$DIR\" && tar -czf - $1" | tar --warning=no-timestamp -xzf - -C "$2"
    ;;
  clean)
    "${SSH[@]}" "rm -rf \"$DIR\""
    ;;
  *) echo "unknown command $CMD" >&2; exit 64 ;;
esac
