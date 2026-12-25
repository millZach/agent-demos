#!/bin/bash
# setup.sh: runs ON the new machine (Linux, root, NVIDIA card). From nothing to a drawing film. Safe to call again: goes on where it stopped.
#   NODRAW=1  only work everything out, draw nothing        PLACES=n  programs on the cards at the same time (otherwise from cards and memory)
#   HOURS=n   no new picture after n hours (default 14; or UNTIL=<seconds since 1970>)     JOBS=n MEM=n  steps side by side and GB of memory for the building
# Everything lives in /root/work/insideyou, finished films go to /root/done/insideyou/final. Log: tmp/setup.log
R=/root/work/insideyou; H=$R/rebuild; cd $R || exit 1; mkdir -p tmp; exec 6> tmp/setup.lock; flock -n 6 || { echo "setup runs already"; exit 0; }
say() { echo "$(date +%H:%M:%S) $*" | tee -a tmp/setup.log; }; die() { say "STOPPED: $*"; exit 1; }
say "START on $(hostname), $(nproc) threads, $(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo) GB memory free, $(df -BG --output=avail /root | tail -1 | tr -d ' ') disk free"
[ "$(df -BG --output=avail /root | tail -1 | tr -dc 0-9)" -ge ${DISK:-45} ] || die "less than ${DISK:-45} GB of disk are free"
[ -n "$NODRAW" ] || nvidia-smi -L | tee -a tmp/setup.log | grep -q GPU || die "no NVIDIA card found"
# ---- programs ----
if command -v apt-get > /dev/null; then
  export DEBIAN_FRONTEND=noninteractive; need=""; for p in ffmpeg curl xz-utils tar python3 ca-certificates g++ libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 libsm6 libice6 libgl1 libegl1 libgomp1; do dpkg -s $p > /dev/null 2>&1 || need="$need $p"; done
  [ -z "$need" ] || { say "installing:$need"; (apt-get update -qq && apt-get install -y -qq -o DPkg::Lock::Timeout=300 --no-install-recommends $need) > tmp/apt.log 2>&1 || say "apt reported a fault (tmp/apt.log); going on, the programs are tested next"; }
fi
for p in ffmpeg ffprobe curl xz python3; do command -v $p > /dev/null || die "$p is missing"; done
ffmpeg -v error -f lavfi -i color=s=64x64:d=0.1 -c:v libx264 -f null - 2> tmp/ffmpeg.log || die "ffmpeg cannot make a film: $(tail -1 tmp/ffmpeg.log)"
B=/root/blender-5.2.1-linux-x64
if ! blender --version 2> /dev/null | grep -q "Blender 5.2.1"; then
  [ -x $B/blender ] || { say "fetching Blender 5.2.1"; curl -fsSL --retry 5 -C - -o /root/blender.tar.xz https://download.blender.org/release/Blender5.2/blender-5.2.1-linux-x64.tar.xz && tar xJf /root/blender.tar.xz -C /root && rm /root/blender.tar.xz || die "Blender could not be fetched"; }
  mkdir -p /usr/local/bin; ln -sf $B/blender /usr/local/bin/blender; blender --version | grep -q "Blender 5.2.1" || die "Blender does not start: $(blender --version 2>&1 | tail -2)"
fi
if ! .venv/bin/python -c "import numpy, scipy, skimage, PIL, trimesh, numba, gemmi, meshoptimizer, mapbox_earcut, shapely, manifold3d, fast_simplification" 2> /dev/null; then
  say "Python packages"; command -v uv > /dev/null || { curl -LsSf https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin sh > tmp/uv.log 2>&1 || die "uv failed"; }
  rm -rf .venv; uv venv -q --managed-python --python 3.12 .venv > tmp/pip.log 2>&1 && uv pip install -q --python .venv/bin/python -r $H/packages.txt >> tmp/pip.log 2>&1 || die "Python packages failed: $(tail -2 tmp/pip.log)"
fi
for t in gpu room; do command -v $t > /dev/null || { cp $H/tools/$t /usr/local/bin/$t && chmod +x /usr/local/bin/$t; }; done; chmod +x $H/tools/*
# ---- scripts to their places ----
mkdir -p lead neuron spine/pylib spine/pdb/opm membrane mito/pylib mito/pdb film web tmp/done tmp/log /root/done/insideyou/final
for d in neuron spine membrane mito film; do cp -a src/blender/$d/. $d/; done; cp src/blender/*.py src/blender/*.sh lead/; cp src/palette.json lead/; find $R -name __pycache__ -not -path "*/.venv/*" -prune -exec rm -rf {} +
cp $H/data/skeleton.npz neuron/; cp $H/data/ref.json film/; cp src/sound/mix_B3.wav film/
# ---- molecules ----
fetch() { [ -s "$2" ] || { curl -fsSL --retry 5 --max-time 180 -o "$2.part" "$1" && mv "$2.part" "$2" || echo "$1" >> tmp/missing.txt; }; }; rm -f tmp/missing.txt
for i in 1U4Q 1XFB 2G9B 4UG0 5KC5 5U6Y 6BNO 6LU9 8X90; do echo "https://files.rcsb.org/download/$i.cif.gz spine/pdb/$i.cif.gz"; done > tmp/fetch.txt
for i in 8H9S 5XTH 8GS8 2JK4 7CK6 3J9M 4PJ1 6CT0 1L1F 5UPP 5UZR 1B0J 2DFD 1HRC; do echo "https://files.rcsb.org/download/$i.cif.gz mito/pdb/$i.cif.gz"; done >> tmp/fetch.txt
for i in 5weo 5wek 8ctc 7vfs 6a69 8gz1 6v38 6v3g 7e1z 7e20 6huo 7dge; do echo "https://opm-assets.storage.googleapis.com/pdb/$i.pdb spine/pdb/opm/$i.pdb"; done >> tmp/fetch.txt
n=0; while read -r u f; do fetch $u $f & n=$((n+1)); [ $((n%6)) = 0 ] && wait; done < tmp/fetch.txt; wait
[ ! -s tmp/missing.txt ] || die "could not be fetched: $(tr '\n' ' ' < tmp/missing.txt)"; say "molecules are here: $(wc -l < tmp/fetch.txt) files"
# ---- build ----
A="-j ${JOBS:-8} ${MEM:+-m $MEM}"; .venv/bin/python $H/build.py $A ready 2>&1 | tee -a tmp/setup.log; [ "${PIPESTATUS[0]}" = 0 ] || die "building failed, see above and tmp/log"
[ -z "$NODRAW" ] || { .venv/bin/python $H/build.py $A 2>&1 | tee -a tmp/setup.log; say "BUILT, nothing drawn (NODRAW)"; exit 0; }
# ---- draw ----
if [ ! -s film/PLACES ]; then c=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | awk '{n+=int($1/7500)>3?3:int($1/7500)}END{print n}'); m=$(($(awk '/MemTotal/{print int($2/1048576)}' /proc/meminfo) / 13)); p=$(( c < m ? c : m )); q=$(( $(nproc) / 6 )); [ $q -lt $p ] && p=$q; [ $p -lt 1 ] && p=1; [ $p -gt 12 ] && p=12; echo ${PLACES:-$p} > film/PLACES; fi
[ -n "$UNTIL" ] && echo $UNTIL > film/END || date -u -d "+${HOURS:-14} hours" +%s > film/END; say "drawing starts, $(cat film/PLACES) at the same time, no picture after $(date -u -d @$(cat film/END) +'%d %b %H:%M') UTC"
bash film/final.sh 6>&-; (setsid nohup bash $H/pack.sh > tmp/pack.log 2>&1 < /dev/null 6>&- &); .venv/bin/python $H/build.py $A 2>&1 | tee -a tmp/setup.log; say "all cuts for 60 a second are there; the drawer goes on by itself: tail -f $R/tmp/final.log"
