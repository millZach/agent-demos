# The game's songs from the takes: silence off both ends, all equally loud (-14 LUFS, peaks under -1.5 dB), small enough to stream. Writes assets/music/ with songs.json.
# usage: bash audio/build_music.sh <game-folder> [<song>=<take> ...]   A song is take 1 unless given. Leave songs out with SKIP="name name". Needs ffmpeg and python.
cd "$(dirname "$0")/.."; out="$1/assets/music"; shift; mkdir -p "$out"; rm -f "$out"/*.mp3
for s in $(python -c "import json;print(*[s['name'] for s in json.load(open('audio/music_list.json',encoding='utf-8'))['songs']])" | tr -d '\r'); do
  case " $SKIP " in *" $s "*) continue;; esac
  take=1; for a in "$@"; do [ "${a%%=*}" = "$s" ] && take="${a##*=}"; done
  ffmpeg -nostdin -v error -y -i "audio/music_raw/${s}_$take.mp3" -af "silenceremove=start_periods=1:start_threshold=-46dB:start_silence=0.03,areverse,silenceremove=start_periods=1:start_threshold=-52dB:start_silence=0.35,areverse,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=44100" -c:a libmp3lame -b:a 160k -map_metadata -1 "$out/$s.mp3"
done
python - "$out" <<'PY'
import json, os, sys
d = json.load(open('audio/music_list.json', encoding='utf-8')); out = sys.argv[1]
json.dump([dict(title=s['title'], file=s['name'] + '.mp3') for s in d['songs'] if os.path.exists(f"{out}/{s['name']}.mp3")], open(f'{out}/songs.json', 'w'), indent=1)
PY
