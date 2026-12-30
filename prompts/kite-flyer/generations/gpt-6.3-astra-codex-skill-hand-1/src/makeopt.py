s=open('fitting.py').read().split('for frame in')[0].replace("Quaternion().slerp(v,changes.get(k,1.0))","v@Quaternion((1.,*changes[k])).normalized()").replace("V=[v.co.copy() for v in mesh.vertices]","V=np.empty((len(mesh.vertices),3),'f');mesh.vertices.foreach_get('co',V.ravel());V=V[:max(max(f)for f in faces)+1].tolist()")
open('opt.py','w').write(s)
