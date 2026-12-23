#!/bin/bash
# pack.sh <tag> <film blend name> [tex] : puts a complete copy of the project into /root/done/alice as tar files (written elsewhere first, then moved in)
# HOLD=1 leaves the tar files in pack/<tag>; pack.sh <tag> move   puts them in place later
# which moving cloth the film uses comes from cache/uses_<film>.txt (made by src/film/uses.py)
cd /root/work/alice; tag=$1; film=$2; mkdir -p pack /root/done/alice; P=pack/$tag
place() { for f in $P/*.tar; do tar tf $f > /dev/null && mv -f $f /root/done/alice/ && echo "in place $(basename $f)"; done; rmdir $P; }
[ "$film" = move ] && { place; exit; }
rm -rf $P; mkdir -p $P
nice -n 10 tar cf $P/alice_${tag}_scripts.tar --exclude='*.pyc' --exclude=__pycache__ README.md src bin
used=$(grep '[.]abc$' cache/uses_$film.txt); [ -n "$used" ] || { echo "NO LIST cache/uses_$film.txt"; exit 1; }
more=''; [ -e build/${film}_even.npz ] && more=build/${film}_even.npz      # small steps of light that the grade evens out
nice -n 10 tar cf $P/alice_${tag}_scene.tar assets build/$film.blend build/${film}_glow.npz $more cache/uses_$film.txt cache/heap.npy $used
[ "$3" = tex ] && nice -n 10 tar cf $P/alice_textures.tar tex
ls -la --block-size=M $P; [ -n "$HOLD" ] && { echo HELD; exit; }; place
