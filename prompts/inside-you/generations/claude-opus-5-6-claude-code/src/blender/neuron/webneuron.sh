#!/bin/bash
# browser version of the neuron, then pictures of the parts named (views only)
cd /root/work/insideyou/neuron; export OMP_NUM_THREADS=2; O=../web/dist/parts/neuron
nice ../.venv/bin/python export.py skeleton.npz surface2.npz fibres.npz $O && cd ../web && node pack.mjs dist/parts/neuron/raw.glb dist/parts/neuron/neuron.glb | grep -v prune; mv dist/parts/neuron/raw.glb ../tmp/ && bash build.sh > /dev/null && ls -la dist/parts/neuron | tail -5; node closed.mjs dist/parts/neuron/neuron.glb
for p in ${@:-neuron}; do flock ../tmp/card.lock env WHO=insideyou timeout 60 gpu-browser node look.mjs dist ../tmp/shots $p webgl 1600 1000 views; done; echo ended
