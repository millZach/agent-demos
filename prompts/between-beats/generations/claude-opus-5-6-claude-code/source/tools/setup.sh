#!/bin/bash
# "Between Beats" back on an empty machine, in one go. What is already there is skipped: after a stop, simply give the same line again.
#   bash tools/setup.sh          programs, downloads and bakes
#   bash tools/setup.sh look     changes nothing, only says what is there and what is missing
# Needs: Linux with apt, root, 60 GB of disk for the whole film (5 GB for the setup itself), 16 GB of memory. The pictures need a graphics card with OptiX. The project always lies in /root/work/beats.
# Logs: logs/setup.log, and logs/bake_<name>.log for every bake. JOBS=n sets how many bakes run at once.
B=/root/work/beats; V=5.2.1; BL=/root/blender-$V-linux-x64
SUM=a31f524fa99a527d3d52b7f5aaa68c34e1a19d5a1c9473f79c5cc610fd5b10e9                  # of blender-5.2.1-linux-x64.tar.xz, from download.blender.org
KIT=da5f95a607f5e6b37755b38d3385d7f2853732e5                                          # the version of ICT-FaceKit (MIT) she was made from
PDB="1BNA 1AOI 2HHB 1TUB 1ATN 3KIN"                                                   # structures for dna/make.py; cell/mol.py fetches its own
say() { echo "$(date +%T) $*"; }

cd $B || exit 2; mkdir -p logs out look/person assets ref/pdb tmp; export PATH=$B/tools:$PATH PYTHONUNBUFFERED=1
card() { nvidia-smi -L > /dev/null 2>&1; }
gb() { awk '/MemAvailable/ {printf "%d", $2 / 1048576}' /proc/meminfo; }

programs() {
    local miss=; for x in ffmpeg rsync git curl xz make gcc setsid flock /usr/bin/time; do command -v $x > /dev/null || miss="$miss $x"; done
    [ -x $BL/blender ] && ldd $BL/blender 2> /dev/null | grep -q "not found" && miss="$miss libraries"
    [ -z "$miss" ] && ldconfig -p | grep -q libEGL.so.1 && return 0
    say "programs from apt (missing:$miss)"; export DEBIAN_FRONTEND=noninteractive; local w="-o DPkg::Lock::Timeout=600"
    apt-get $w update -qq && apt-get $w install -y -qq --no-install-recommends -o Dpkg::Options::=--force-unsafe-io ca-certificates curl git rsync xz-utils make gcc g++ libc6-dev time util-linux procps ffmpeg \
        libx11-6 libxxf86vm1 libxfixes3 libxi6 libxrender1 libxkbcommon0 libsm6 libice6 libgl1 libegl1 libgomp1 > logs/setup_apt.log 2>&1 || { tail -5 logs/setup_apt.log; return 1; }
}

blender_() {
    if [ ! -x $BL/blender ]; then
        say "Blender $V (384 MB)"; curl -fsSL --retry 5 -C - -o tmp/blender.tar.xz https://download.blender.org/release/Blender${V%.*}/blender-$V-linux-x64.tar.xz
        echo "$SUM  tmp/blender.tar.xz" | sha256sum -c --quiet || { rm -f tmp/blender.tar.xz; echo "the Blender download is damaged, start again"; return 1; }
        rm -rf tmp/bl; mkdir tmp/bl && tar xJf tmp/blender.tar.xz -C tmp/bl && mv tmp/bl/blender-$V-linux-x64 $BL && rm -rf tmp/bl tmp/blender.tar.xz || return 1
    fi
    command -v blender > /dev/null || ln -sfn $BL/blender /usr/local/bin/blender          # never over one that is there: on a shared machine it may be the queue's own door
    command -v gpu > /dev/null || { say "no shared queue here, putting in our own small one"; ln -sfn $B/tools/gpu_alone /usr/local/bin/gpu; }
}

modules() { py/bin/python -c "import numpy, scipy, numba, skimage, cv2, gemmi, OpenEXR, PyOpenColorIO, PIL, matplotlib, soundfile" 2>&1; }

python_() {
    [ -x py/bin/python ] && modules > /dev/null && return 0
    say "Python and its packages"; command -v uv > /dev/null || curl -fsSL --retry 5 https://astral.sh/uv/0.14.0/install.sh | env UV_INSTALL_DIR=/usr/local/bin UV_NO_MODIFY_PATH=1 sh > logs/setup_uv.log 2>&1
    export UV_LINK_MODE=copy; [ -x py/bin/python ] || uv venv -q --python 3.12 py || return 1
    uv pip install -q --python py/bin/python -r tools/needs.txt && modules
}

data_() {
    if [ "$(ls ref/ICT-FaceKit/FaceXModel/identity*.obj 2> /dev/null | wc -l)" -lt 100 ]; then
        say "the head model"; rm -rf tmp/kit; git clone -q --filter=blob:none --no-checkout https://github.com/ICT-VGL/ICT-FaceKit.git tmp/kit && git -C tmp/kit sparse-checkout set FaceXModel &&
            git -C tmp/kit checkout -q $KIT && rm -rf ref/ICT-FaceKit && mv tmp/kit ref/ICT-FaceKit || return 1
    fi
    local x; for x in $PDB; do [ -s ref/pdb/$x.cif.gz ] || { curl -fsSL --retry 5 -o ref/pdb/$x.t https://files.rcsb.org/download/$x.cif.gz && mv ref/pdb/$x.t ref/pdb/$x.cif.gz; } || return 1; done
}

look() {
    local n; for x in ffmpeg rsync git make gcc blender gpu; do command -v $x > /dev/null && echo "  yes  $x" || echo "  NO   $x"; done
    [ -x $BL/blender ] && { n=$(ldd $BL/blender | grep -c "not found"); [ $n = 0 ] && echo "  yes  Blender's libraries" || echo "  NO   $n of Blender's libraries"; }
    [ -x py/bin/python ] && [ -z "$(modules)" ] && echo "  yes  Python packages" || echo "  NO   Python packages"
    echo "  $(ls ref/ICT-FaceKit/FaceXModel/identity*.obj 2> /dev/null | wc -l) of 100 head shapes, $(ls ref/pdb/*.cif.gz 2> /dev/null | wc -l) molecules"
    n=?; command -v make > /dev/null && n=$(make -n -k -f tools/bake.mk 2> /dev/null | grep -c "touch logs/.bake_"); [ "$n" = 0 ] && [ -s person/out/shirt.npz ] && echo "  yes  all bakes" || echo "  NO   $n bakes missing or older than their script"
    if card; then
        nvidia-smi --query-gpu=index,name,memory.total,driver_version --format=csv,noheader | sed 's/^/  card /'
        n=$(blender -b --factory-startup --python-expr "import bpy; p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices(); print('OPTIXCARDS', sum(d.type == 'OPTIX' for d in p.devices))" 2> /dev/null | awk '/^OPTIXCARDS/ {print $2}')
        [ "${n:-0}" -gt 0 ] && echo "  yes  Blender sees $n of them" || echo "  NO   Blender sees none of them (OptiX files of the driver missing here): it would draw on the processor, 50 times slower"
    else echo "  no graphics card"; fi
    echo "  $(df -h --output=avail . | tail -1 | tr -d ' ') of disk free, $(gb) GB of memory free, $(nproc) processors"
}

[ "$1" = look ] && { look; exit; }
exec 8> /tmp/beats-setup.lock; flock -n 8 || { echo "setup is already running here"; exit 1; }
say "start"; programs || exit 1
blender_ & a=$!; python_ & b=$!; data_ & c=$!; bad=; wait $a || bad="$bad Blender"; wait $b || bad="$bad Python"; wait $c || bad="$bad data"
[ -n "$bad" ] && { say "FAILED:$bad"; exit 1; }
j=$(( $(nproc) / 3 )); m=$(( $(gb) / 5 )); j=$(( j < m ? j : m )); j=${JOBS:-$(( j < 1 ? 1 : j > 12 ? 12 : j ))}
say "bakes, $j at once"; make -s -f tools/bake.mk -k -j$j 8>&- || { say "FAILED: a bake"; look; exit 1; }
look          # the very first picture on a new card takes about 6 minutes longer: Cycles compiles its program once
say "READY"
