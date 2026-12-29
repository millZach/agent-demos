from play import *
from scipy.spatial import cKDTree
def stats(d):
 def geo(s):return next(v['verts']for n,v in d[1].items()if n[:2]==s)
 bag=geo('16');hands=geo('10');ch=geo('07');braid=geo('05');boot=geo('13');F=boot[boot[:,0]>0];r=hands[hands[:,0]<0]
 def dist(a,b):return cKDTree(a).query(b)[0].min()
 return [np.max(F[:,2])-866,np.min(F[:,0]),dist(bag,hands),dist(bag,geo('09')),dist(braid,ch),r[:,0].min(),r[:,1].mean(),F[:,1].min()]
if __name__=='__main__':
 print('Frame Ground xMin ClearanceHand Sleeve Braid outerHand averageY toeY')
 for j in range(32):
  print(j,*['%6.2f'%f for f in stats(deform(walk(j/32)))])
