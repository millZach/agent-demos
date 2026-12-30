import numpy as np
from mathutils.bvhtree import BVHTree
from collections import defaultdict,Counter
groups=pickle.load(open('work/groups','rb'));V,F,_,w,B=pickle.load(open('work/model.dat','rb'))
digits=defaultdict(list)
for f,g in zip(F,groups):
 if g!='Arms and hands' or V[f[0]][0]<0:continue
 names=Counter()
 for i in f:
  for key,val in w[i]:names[key.split('.')[0]]+=val
 finger=names.most_common(1)[0][0]
 digits[finger].append(tuple(f))
def check_fingers():
 for a,frames in [('Hands',[1,*range(13,22),*range(34,42),*range(54,62)]),('Walk',[1,7,14,21])]:
  for k in frames:
   action(a,k)
   mesh=model.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
   G=np.zeros(len(V)*3,np.float32);mesh.vertices.foreach_get('co',G);G=G.reshape(-1,3)/S;G[:,2]=784-G[:,2]
   data=G.tolist()
   names=['Thumb','Index','Middle','Ring','Little','Hand']
   BVS={name:BVHTree.FromPolygons(data,digits[name]) for name in names}
   result={}
   for i,n1 in enumerate(names):
    for n2 in names[i+1:]:
     pairs=BVS[n1].overlap(BVS[n2]);pairs=[(u,v) for u,v in pairs if not set(digits[n1][u]).intersection(digits[n2][v])]
     if pairs:result[n1+' '+n2]=len(pairs)
     if pairs and a=="Hands" and k in [19,21,35,41]:
      T=rig.pose.bones["Hand.L"].matrix@arm.bones["Hand.L"].matrix_local.inverted()
      points=[]
      for u,v in pairs:
       for idx in digits[n1][u]:
        P=T.inverted()@mesh.vertices[idx].co
        x,y,d=P.x/.00225-161,P.y/.00225+17,784-P.z/.00225-350
        points.append([x*math.cos(.238)-d*math.sin(.238),y,x*math.sin(.238)+d*math.cos(.238)])
      print(n1,n2,np.round(np.min(points,0),1),np.round(np.max(points,0),1))
   print('HAND',a,k,result)
check_fingers()
