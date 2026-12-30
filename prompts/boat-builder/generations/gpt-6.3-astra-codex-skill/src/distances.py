from analysis_glb import *
for i,p in enumerate(g['meshes'][0]['primitives']):
    q=getmesh(0,i)
    n=g['materials'][p['material']]['name']
    if 'Forearms' in n:a=q
    if 'Hands' in n:b=q
    if 'Sail' in n:c=q
act=next(a for a in g['animations'] if a['name']=='Walk')
for chan in act['channels']:
    if chan['target']['path']!='rotation':continue
    sm=act['samplers'][chan['sampler']];r=acc(sm['output'])
    if len(r)<5:continue
    dt=(r[1:]*r[:-1]).sum(axis=1)
    if np.min(dt)<.98: print('dot',g['nodes'][chan['target']['node']]['name'],np.min(dt),np.argmin(dt)+1)
for t in [0,2,4,5,6,13,15,16,17,18,19,20,21,22,23]:
 m=bones('Walk',t)
 arms=np.concatenate([pose(q,m) for q in (a,b)])
 X=pose(c,m);info=[]
 for tool in ['Mallet','Chisels']:
    xx=X[(c[1][:,0]==names.index(tool))]
    d,ii=cKDTree(arms).query(xx);j=d.argmin()
    info.append((tool,round(float(d[j]),2),xx[j].round(1).tolist(),arms[ii[j]].round(1).tolist()))
 print(t+1,info)
