# bash deliver.sh <dir>: checks the files, then swaps them into the shared folder
set -o pipefail; cd /root/work/insideyou/mito; node verify.mjs $1 | tail -24 || exit 1; D=/root/done/insideyou/mito; mkdir -p $D; for f in $1/*.bin $1/*.glb $1/*.json; do cp $f $D/.new && mv $D/.new $D/$(basename $f); done; ls -la $D | tail -25
