import numpy as np,os,sys,struct,json
from scipy.spatial import cKDTree
exec(open('inspect_glb.py').read().split("print('Joints'")[0])
assert j['asset']['version']=='2.0'
assert len(j['meshes'])==len(j['skins'])==1
assert not any('uri' in row for row in j['buffers']+j['images'])
assert len(j['images'])==2
assert all('KHR_materials_unlit' in m['extensions'] and not m['doubleSided'] for m in j['materials'])
assert {a['name'] for a in j['animations']}=={'Hands','Walk'}
nodes=j['nodes'];bones=[nodes[i]['name'] for i in j['skins'][0]['joints']]
for l in 'LR':
 for digit in ('Thumb','Index','Middle','Ring','Little'):
  assert all(digit+str(m)+'.'+l in bones for m in [1,2,3])
prims=j['meshes'][0]['primitives']
total=0
for p in prims:
 w=read(p['attributes']['WEIGHTS_0']);joints=read(p['attributes']['JOINTS_0']);v=read(p['attributes']['POSITION'])
 assert 'JOINTS_1' not in p['attributes'] and np.isfinite(v).all() and np.allclose(w.sum(1),1,atol=1.e-5)
 assert np.min(w)>=0 and np.max(joints)<len(bones)
 triangles=read(p['indices']).reshape(-1,3)
 assert np.min(triangles)>=0 and np.max(triangles)<len(v)
 areas=np.linalg.norm(np.cross(v[triangles[:,0]]-v[triangles[:,1]],v[triangles[:,2]]-v[triangles[:,1]]),axis=-1)
 print(j['materials'][p['material']]['name'],len(v),'vertices',len(triangles),'tris',sum(areas<1.e-12),'degenerate')
 total+=len(triangles)
print('Total',total,'triangles',len(bones),'bones')
for act in j['animations']:
 name=act['name'];changes=[]
 for c in act['channels']:
  samp=act['samplers'][c['sampler']];k=read(samp['input']).ravel();val=read(samp['output'])
  assert np.isfinite(val).all() and k[0]==0 and np.min(np.diff(k))>0
  if name=='Walk':
   assert np.isclose(k[-1],1.) and np.allclose(val[0],val[-1],atol=1e-6)
  else:
   assert np.isclose(k[-1],2.75)
   if np.ptp(val,axis=0).max()>1.e-5:changes.append(nodes[c['target']['node']]['name'])
   for i in [0,18,36,54]:
    ids=(k*24>=i-.01)&(k*24<=i+12.01)
    if ids.sum()>1:assert np.ptp(val[ids],axis=0).max()<1.e-5
 if name=='Hands':assert len(set(changes))==30
 print('Verified action',name,len(act['channels']),'channels',len(set(changes)) if changes else 'loop')
rest=np.load('work/rest.npz')['p'];bind=np.load('work/blend_rest.npy')
dist,ids=cKDTree(bind).query(rest,k=1)
print('rest vertices',len(rest),len(bind),'max error mm',dist.max()*2.5);assert dist.max()<.002
print('height m',np.ptp(rest[:,2])/400)
for name in ['Hands','Walk']:
 V=np.load('work/'+name+'.npy',mmap_mode='r');B=np.load('work/blend_'+name+'.npy',mmap_mode='r')
 vals=np.array([np.linalg.norm(v-b[ids],axis=1) for v,b in zip(V,B)])
 print(name,len(V),'frames vs blend, position error mm',np.percentile(vals,[50,99,99.9,100])*2.5,'more than 0.1 mm',np.count_nonzero(vals>.04))
 if name=='Hands':
  for i in [0,18,36,54]:
   print('hold',i,'max motion, mm',np.max(abs(V[i:i+13]-V[i]))*2.5)
   assert np.max(abs(V[i:i+13]-V[i]))<.002
  for side in [-1,1]:
   mask=(side*rest[:,0]>150)&(rest[:,2]>307)
   print('Hands side',side,'pose shifts mm',np.round([2.5*np.linalg.norm(V[i,mask]-V[i+18,mask],axis=1).max() for i in [0,18,36]],2))
 else:
  assert np.max(abs(V[0]-V[-1]))<1.e-4
  for side in [-1,1]:
   x=0 if side==1 else 12
   mask=(rest[:,0]*side>0)&(rest[:,2]>747)
   pv=V[x+3:x+10,mask].copy()
   pv[:,:,1]-=np.arange(len(pv))[:,None]*440/24
   print('Stance drift mm',2.5*np.linalg.norm(pv-pv[0],axis=2).max())
   assert np.linalg.norm(pv-pv[0],axis=2).max()<.025
  print('Contact height range mm',np.round((752-V[:,:,2].max(1))*2.5,2))
