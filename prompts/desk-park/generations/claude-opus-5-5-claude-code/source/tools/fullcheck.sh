# Every fixed-step check of the riding in one go: random play, scripted lines, corner sweep, on the park the game loads and on the plain 4x one. FIRST=1 for a build that still has the first small park.
# usage: PW_DIR=... bash tools/fullcheck.sh [base-url=http://localhost:8074/]   about 2 minutes, one browser at a time
cd "$(dirname "$0")/.."; B="${1:-http://localhost:8074/}"; G="$B?park=grey&variant=A"; F="$B?variant=A"
L=./lines.grey.json; [ -n "$FIRST" ] && L=./lines.json
echo "== random, big"; node tools/soak.mjs "$G" 280 1,2,3,4,5,6,7,8,9,10,11,12 | grep -v HIGH | cut -c1-300
echo "== random, the game"; node tools/soak.mjs "$F" 280 1,2,3,4,5,6,7,8,9 | grep -v HIGH | cut -c1-300
echo "== lines, big"; LINES=./lines.grey.json node tools/lines.mjs "$G" | grep -v '^PASS' | cut -c1-400
echo "== lines, the game"; LINES=$L node tools/lines.mjs "$F" | grep -v '^PASS' | cut -c1-400
echo "== DONE"
