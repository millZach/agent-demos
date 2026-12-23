#!/bin/bash
# make.sh ["rest take_jar"]   the whole thing again after the arm motion changed: read the motion, simulate, write caches, write sleeves.blend
export T=${T:-6}; cd /root/work/alice || exit 1; H=src/sleeves; L=logs/sleeves_make.log; acts="${1:-reach_up rest take_jar drift brace}"; ok=""
for a in $acts; do [ cache/sleeves/m_$a.npz -nt assets/hands.blend ] && [ cache/sleeves/m_$a.npz -nt $H/extract.py ] || nice -n 10 bin/bl $H/extract.py $a > logs/sleeves_x_$a.log 2>&1; grep -q "^EXTRACT $a" logs/sleeves_x_$a.log && ok="$ok $a" || echo "no action HND_$a yet"; done
echo "actions:$ok"; set -- $ok
[ -n "$NOSIM" ] || bash $H/sims.sh "$ok"          # NOSIM=1 keeps the simulations there are
for a in $ok; do grep -q DONE logs/sleeves_${a}_R.log && grep -q DONE logs/sleeves_${a}_L.log || { echo "SIM FAILED $a, look in logs/sleeves_${a}_*.log"; exit 1; }; done
nice -n 10 bin/bl $H/check.py $ok --step 12 2>&1 | grep -E "^CHECK|Error|line " | sed -E "s/bare skin above the wrist: (.{160}).*[|] band/bare skin above the wrist: \1 ... | band/"
nice -n 10 bin/bl $H/build.py cache $ok 2>&1 | grep -E "^CACHE|Error|line "; nice -n 10 bin/bl $H/build.py blend 2>&1 | grep -E "^SLV|^SAVED|Error|line "
