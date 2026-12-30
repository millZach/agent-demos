import glcheck as gl
import numpy as np
from collections import defaultdict
gl.extract()
g=gl.g
nearest=np.argmax(gl.wts,axis=1)
boneid=np.array(g['skins'][0]['joints'])[np.take_along_axis(gl.joi,nearest[:,None],axis=1)[:,0]]
base=gl.pos[gl.inds,:3]
area=np.linalg.norm(np.cross(base[:,1]-base[:,0],base[:,2]-base[:,0]),axis=1)*.5
print('degenerate',sum(area<1e-12), 'min',area.min())
for clip,frames in [('Hands',[1,13,19,31,37,49,55,67]),('Walk',[1,25])]:
 ps=[]
 for f in frames:
  points,co=gl.evaluate(clip,f)
  ps.append(points);assert np.isfinite(points).all()
 for l in range(0,len(ps),2):print('hold/loop',clip,frames[l:l+2],abs(ps[l]-ps[l+1]).max())
foot=np.isin(boneid,[gl.names['Foot.L'],gl.names['Toe.L']])
vertices=gl.evaluate()[0]
print('Rest min max',vertices.min(0),vertices.max(0))
for i in range(25):
 P,n=gl.evaluate('Walk',i+1)
 feet=P[foot]
 t=feet[:,2].argmax();ank=n['Foot.L'];knee=n['Shin.L']
 print('f%02d'% (i+1), 'ankle',ank.round(1),'support',np.round(feet[t],2),'ground gap %.2fmm'%((750.4-feet[t,2])*2.46),'knee',knee.round(1))
