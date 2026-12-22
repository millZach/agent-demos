#!/usr/bin/env bash
# Film maker: stills along every shot and one contact sheet per shot, into shots/film/<tag>/.
#   tools/film_review.sh <tag> [frames-per-shot]
set -euo pipefail
cd "$(dirname "$0")/.."
TAG="$1"; N="${2:-5}"
TIMES=$(node -e "import('./world/src/film/path.js').then(({SHOTS})=>{const n=$N;console.log(SHOTS.flatMap(s=>Array.from({length:n},(_,i)=>(s.from+0.02+(s.to-s.from-0.04)*i/(n-1)).toFixed(3))).join(','))})")
bash tools/film.sh sync "$TAG"
bash tools/film.sh run "$TAG" --times "$TIMES" --size 960x540 --samples 6
rm -rf "shots/film/$TAG"; bash tools/film.sh pull "$TAG" "-C out ." "shots/film/$TAG"
node -e "import('./world/src/film/path.js').then(({SHOTS})=>{const n=$N;for(const s of SHOTS)console.log(s.name,Array.from({length:n},(_,i)=>'shots/film/$TAG/t_'+String(Math.round((s.from+0.02+(s.to-s.from-0.04)*i/(n-1)).toFixed(3)*1000)).padStart(5,'0')+'.jpg').join(' '))})" | while read -r name files; do
  python tools/film_sheet.py "shots/film/$TAG/sheet_$name.jpg" 2 800 $files
done
python tools/film_sheet.py "shots/film/$TAG/sheet_all.jpg" $N 384 shots/film/$TAG/t_*.jpg
