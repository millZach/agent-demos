cd /root/work/alice; P=/root/tools/py/bin/python
for t in rough_linen green_metal_rust ash_veneer cherry_veneer coated_pine hessian_380 olive_veneer; do $P src/tools/ph.py $t 2k & done
for t in Paper006 Metal035 Scratches004 Rust004 SurfaceImperfections003 Fabric030 Rust003; do $P src/tools/ph.py --acg $t 2K & done
mkdir -p tex/PRP_fonts; cd tex/PRP_fonts
G=https://raw.githubusercontent.com/google/fonts/main/ofl
f(){ curl -sfL -m 30 -o "$2" "$G/$1" || echo "FAIL $1"; }
f abrilfatface/AbrilFatface-Regular.ttf abril.ttf &
f oldstandardtt/OldStandard-Regular.ttf oldstd.ttf &
f oldstandardtt/OldStandard-Bold.ttf oldstdb.ttf &
f oldstandardtt/OldStandard-Italic.ttf oldstdi.ttf &
f imfellenglish/IMFeENrm28P.ttf fell.ttf &
f imfellenglish/IMFeENit28P.ttf felli.ttf &
f imfelldoublepicasc/IMFeDPsc28P.ttf fellsc.ttf &
f pinyonscript/PinyonScript-Regular.ttf pinyon.ttf &
f holtwoodonesc/HoltwoodOneSC.ttf holtwood.ttf &
f homemadeapple/HomemadeApple-Regular.ttf hand.ttf &
curl -sfL -m 30 -o hand.ttf https://raw.githubusercontent.com/google/fonts/main/apache/homemadeapple/HomemadeApple-Regular.ttf || echo noapple &
wait; ls -la
