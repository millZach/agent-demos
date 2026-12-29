exec(open('work/armcheck.py').read().split('print("arm motion')[0])
arm.animation_data.action=None
for f in range(28):
 pose(walk(f/28.,.2))
 C.view_layer.update()
 objects=[bh(*coords(ids[k],dg)) for k in (14,19,22,23)]
 def can(close,side):
  pose(walk(f/28.,close))
  C.view_layer.update()
  for k in (15,18):
   loc,t=coords(ids[k],dg)
   src=np.array([v.co for v in ids[k].data.vertices])
   z=822-src[:,2]/unit
   m=(src[:,0]*side>0)&(z>299)
   sub=t[m[t[:,0]]]
   tree=bh(loc,sub)
   for j,o in enumerate(objects):
    if o.overlap(tree):return False
   for p in loc[m]:
    if objects[0].find_nearest(p,1.45*unit)[0]!=None:return False
  return True
 a=[]
 for side in [1,-1]:
  lo=0;hi=1.13
  for j in range(6):
   trial=.5*(lo+hi)
   if can(trial,side):lo=trial
   else:hi=trial
  a.append(round(lo,3))
 print("CLOSE",f,*a,flush=True)

