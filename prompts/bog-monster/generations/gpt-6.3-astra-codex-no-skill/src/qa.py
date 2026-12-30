exec(open('contacts.py').read().split("if 'rig' not in args:")[0])
def check():
 import json
 results={}
 for act in (attack,walk):
  arm.animation_data.action=act
  metrics=[]; prev={}; positions=[]
  name=act.name
  with open('work/eval_'+name+'.json','w') as dump:
   for f in range(1,int(act.frame_end)+1):
    sc.frame_set(f)
    deps=bpy.context.evaluated_depsgraph_get()
    ev=mob.evaluated_get(deps)
    v=np.zeros(len(mesh.vertices)*3,dtype=np.float32)
    ev.data.vertices.foreach_get('co',v);v=v.reshape(-1,3)
    parts={}
    a=0
    ground=v[:,2].min()
    tailog=None
    for i,g in enumerate(shapes):
     m,n=g['p'].shape[:2]
     chunk=v[a:a+m*n]
     if chunk[:,2].min()<=ground+1.e-6:lowest=g['name']
     if g['name'].startswith('Sweep'):tailog=float(chunk[:,2].min())
     parts.setdefault(g['name'],[]).append(chunk)
     a+=m*n
    speed={}
    for p in arm.pose.bones:
     if p.name in prev:
      speed[p.name]=round(math.degrees(prev[p.name].rotation_difference(p.rotation_quaternion).angle),2)
     prev[p.name]=p.rotation_quaternion.copy()
    speeds=sorted(speed.items(),key=lambda v:-v[1])[:5]
    metrics.append(dict(frame=f,low=round(float(ground),5),lowest=lowest,tail=tailog,
        right=[round(float(p),4) for p in arm.pose.bones['Palm.R'].tail],
        left=[round(float(p),4) for p in arm.pose.bones['Palm.L'].tail],
        worst=speeds,feet=[round(float(parts['Pad'+S][0][:,2].min()),5) for S in ['.L','.R']]))
    if f in (1,act.frame_end):positions.append(v)
    if 'all' in args:
     con=contacts(name+str(f))
     touches=[]
     for i,g in enumerate(shapes):
      if g['mat'] not in ('finger','palm','claw','arm'):continue
      for j in con[i]:
       g2=shapes[j]
       if g2['mat'] in ('body','leg','tail') or any(g2['name'].startswith(n) for n in ['Greave','Cuissard','Hip guard','Knee']):
        if g['name'].startswith(('Brachium','Trapezius')) and g2['mat']=='body':continue
        touches.append((g['name'],g2['name']))
     if touches:print('INTERSECT',name,f,touches,flush=True)
   json.dump(metrics,dump)
  print(name,'cycle error',np.abs(positions[0]-positions[-1]).max(),flush=True)
check()
