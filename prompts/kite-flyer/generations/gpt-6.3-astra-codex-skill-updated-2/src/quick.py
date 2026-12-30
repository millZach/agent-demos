import glcheck as g
import sys
g.extract()
for a in [0,90,180]:
 ims=[]
 for f in [1,4,7,10,13,16,19,22]:
  tri,co=g.pose('Walk',f)
  if a==0:print(f,co['Foot.L'],co['Hand.R'])
  ims.append(g.render(tri,g.TX,None,a,c=(0,0,380),sz=(356,790),zoom=.82,ss=1))
 g.sheet('quick'+str(a),ims,4)
