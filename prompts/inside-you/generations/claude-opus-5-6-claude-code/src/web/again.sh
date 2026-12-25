#!/bin/bash
# again.sh "<stills list>": rebuild the neuron and the page, then draw the stills named
cd /root/work/insideyou/web; for p in mito spine membrane; do ../.venv/bin/python take.py $p; done
[ -z "$SKIP" ] && (cd ../neuron; O=../web/dist/parts/neuron; nice ../.venv/bin/python export.py skeleton.npz surface2.npz fibres.npz $O | tail -1 && cd ../web && node pack.mjs dist/parts/neuron/raw.glb dist/parts/neuron/neuron.glb | grep -v prune; mv dist/parts/neuron/raw.glb ../tmp/)
bash build.sh | grep -i error; TOOL="timeout 120 gpu-browser" ../lead/card.sh node stills.mjs dist ../tmp/stills "$1" 2>&1 | grep -v "^[a-z]*:" | head -12; date
