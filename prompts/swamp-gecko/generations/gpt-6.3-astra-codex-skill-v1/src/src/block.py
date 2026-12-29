import os,sys
sys.path.insert(0,os.path.dirname(__file__))
from studio import *
from forms import *
clean();trunk();head();eyes()
if 'lily' in globals():lily()
clay=mat('Biscuit',(.556,.467,.381));ink=mat('Ink',(.043,.03,.028),.27);ebony=mat('Glass',(.076,.060,.046),.15)
for c in parts.values():
 o=c.ob;o.data.materials.append(ebony if c.kind=='eye' else ink if c.kind=='mouth' else clay)
 if c.kind=='nose':
  o.data.materials.append(ink)
  for p in o.data.polygons:
   if min(c.tags[v][0] for v in p.vertices)>=3:p.material_index=1
 mod=o.modifiers.new('Round','SUBSURF');mod.render_levels=2
print('Triangles',sum(len(p.vertices)-2 for c in parts.values() for p in c.ob.data.polygons))
setup();views(sys.argv[-1])
