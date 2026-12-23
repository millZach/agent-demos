# farm: keep the old window, bake the new one, then the same film frames as the lead's with the new window
set -e
[ -f look/eye/win/old.exr ] || cp assets/eye_window.exr look/eye/win/old.exr
mkdir -p look/eye/win/a; for f in 4976 5010 5030 5044 5046; do cp out/rough2/eye/$f.jpg look/eye/win/a/ || true; done
tools/b eye/bake_window.py
cp assets/eye_window.exr look/eye/win/new.exr; md5sum look/eye/win/*.exr
tools/b src/render.py -- eye 4976,5010,5030,5044,5046,5048,5092,5094,5095,5096 --film --force --out look/eye/win/b --res 1280x720 --spp 32
