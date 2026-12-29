import os,sys
sys.path.insert(0,os.path.dirname(__file__))
from surface import *
from action import *
from mathutils.bvhtree import BVHTree
def examine(o,info=False):
 ob=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
 v=[x.co.copy() for x in ob.data.vertices]
 f=[list(p.vertices) for p in ob.data.polygons]
 tree=BVHTree.FromPolygons(v,f)
 bad=[(i,j) for i,j in tree.overlap(tree) if i<j and not set(f[i]).intersection(f[j])]
 if info and bad:
  print('INTERSECT',ob.name,len(bad),[(str(v[f[i][0]]),str(v[f[j][0]])) for i,j in bad[:3]])
 return len(bad),min(pt.z for pt in v)
def stress():
 clean();low()
 for c in parts.values():examine(c.ob,True)
 rig=attach(True);o=next(iter(parts.values())).ob
 clay=mat('Clay',(.385,.342,.275));eye=mat('Glass',(.11,.072,.038),.121);line=mat('Crease',(.013,.01,.01))
 for c in parts.values():c.ob.data.materials.append(line if c.kind=='mouth' else eye if c.kind=='eye' else clay)
 for test in [False,True]:
  for i in range(32):
   setpose(rig,dance(i/32,test))
   n,z=examine(o,True)
   print('Pose',test,i,n,'intersections, ground',round(z,5))
 if "fast" in sys.argv: return
 bpy.ops.wm.save_as_mainfile(filepath=base+'build/fit.blend',compress=True)
 setup()
 setpose(rig,dance(.8125,True));render('flexA',(3.6,-5,2.7),(0,.11,.89),5.32,(850,590))
 render('flexS',(5,1,1.6),(.95,.07,.40),3.60,(820,499))
 setpose(rig,dance(.375,True));render('flexB',(2.05,6,3),(.17,.3,1.02),5.12,(702,640))
 setpose(rig,{p.name:I for p in rig.pose.bones})
 for c in parts.values():
  c.ob.data.materials.append(line)
  m=c.ob.modifiers.new('Retopology','WIREFRAME');m.thickness=.0033;m.use_replace=False;m.material_offset=1
 render('wireA',(3.5,-7,2.89),(0,-1.17,1.18),3.56,(988,685))
 render('wireL',(4,1,3.3),(.95,.07,.40),3.65,(960,580))
if __name__=='__main__': stress()
