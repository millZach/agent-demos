"""Film strips of a clip. args: tag clip views(comma) frames(comma)"""
import sys; sys.path.insert(0, '/path/to/gecko/work')
from bl import *; import model, rig, anim
a = args(); wipe(); ob, D = model.gecko(); ro = rig.build(ob, D); acts = anim.make(ro); ro.animation_data.action = acts[a[1]]; sc = studio(res=(560, 420), samples=12)
print('speed m/s', round(anim.WALK_SPEED, 3)); V2 = dict(VIEWS); V2.update(side=(90, 6, (0, .06, .2), 2.6), front=(0, 8, (0, 0, .2), 2.2), game=(165, 24, (0, 0, .2), 2.9), top=(0, 88, (0, .08, .2), 3.2), face=(16, 8, (0, -.36, .27), 1.5, 80), foot=(75, 10, (.24, -.12, .06), 1.1, 80), lip=(28, 10, (.02, -.50, .235), .62, 80), lips=(80, 6, (0, -.48, .235), .7, 80), low=(28, 2, (0, -.05, .18), 2.4))
for v in a[2].split(','):
    for f in a[3].split(','): sc.frame_set(int(f)); shoot(f'{ROOT}/renders/{a[0]}_{v}_{int(f):03d}.png', *V2[v])
