"""Look at the textured low mesh at rest. args: tag views(comma) [hi]"""
import sys; sys.path.insert(0, '/path/to/gecko/work')
from bl import *; import model
a = args(); wipe(); ob, D = model.gecko(); sc = studio(res=(860, 660), samples=32)
V2 = dict(VIEWS); V2.update(face=(14, 8, (0, -.36, .27), 1.35, 80), faceside=(72, 8, (0, -.33, .27), 1.5, 80), foot=(40, 45, (.25, -.17, .05), .9, 90), facetop=(20, 55, (0, -.36, .3), 1.4, 80), eyec=(30, 5, (.1, -.39, .33), .6, 80), eyei=(-12, 18, (.06, -.42, .34), .5, 90), eyeo=(75, 6, (.15, -.38, .33), .5, 90), lip=(20, 6, (.06, -.5, .26), .5, 90), nose=(0, 4, (0, -.5, .27), .7, 80), rfoot=(60, 30, (.25, .14, .05), .9, 80), heel=(170, 20, (.24, .15, .06), .9, 80), back=(180, 35, (0, .1, .2), 2.4))
for n in a[1].split(','): shoot(f'{ROOT}/renders/{a[0]}_{n}.png', *V2[n])
