#!/bin/bash
# build_all.sh: skeleton.npz -> surface, spines, fibres, scene; root for the browser at the same time
cd /root/work/insideyou/neuron; rm -f build_all.done; export OMP_NUM_THREADS=2; P="nice ../.venv/bin/python"
WHO=insideyou room 3 $P surface.py skeleton.npz surface2.npz 0.34 10 > surface2.log 2>&1; $P turn_spines.py surface2.npz skeleton.npz >> surface2.log 2>&1
PYTHONPATH=../spine/pylib $P root.py surface2.npz root.npz > root.log 2>&1 &
$P fibres.py skeleton.npz surface2.npz fibres.npz > fibres.log 2>&1; wait
bash build_neuron.sh; echo "ended $(date)" > build_all.done
