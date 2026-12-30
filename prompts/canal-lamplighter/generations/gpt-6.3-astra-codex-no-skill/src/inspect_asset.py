import json,struct,sys,os
import numpy as np
path=(sys.argv[1] if len(sys.argv)>1 else 'checks')+'/lamp.glb'
data=open(path,'rb').read()
a=struct.unpack('<I',data[12:16])[0]
D=json.loads(data[20:20+a])
buf=data[28+a:]
def get(i):
    acc=D['accessors'][i];b=D['bufferViews'][acc['bufferView']];size={'VEC3':3,'VEC4':4,'SCALAR':1,'VEC2':2,'MAT4':16}[acc['type']]
    return np.frombuffer(buf,dtype={5126:'f',5123:'H',5121:'B',5125:'I'}[acc['componentType']],count=acc['count']*size,offset=b.get('byteOffset',0)+acc.get('byteOffset',0)).reshape((-1,size))
if __name__=='__main__':
    print(len(data),'bytes',len(D['skins']),'skins',len(D['skins'][0]['joints']),'joints')
    print('materials',D['materials'])
    print('images',D.get('images'))
    count=0
    for m in D['meshes']:
        for p in m['primitives']:
            t=get(p['indices']).size//3;count+=t
            print(m['name'],t,p['attributes'])
            color=get(p['attributes']['COLOR_0']);print('color range',color.min(0),color.max(0))
            w=get(p['attributes']['WEIGHTS_0']);print('weights',w.sum(1).min(),w.sum(1).max(),w.shape)
    print('Triangles',count)
    nodes=D['nodes']
    for ani in D['animations']:
        targets=set();worst=0.;dur=0.;clist=[]
        for c in ani['channels']:
            name=nodes[c['target']['node']]['name']
            key=c['target']['path'];sp=ani['samplers'][c['sampler']];x=get(sp['input']);y=get(sp['output'])
            dur=max(dur,float(x.max()));assert np.isfinite(y).all()
            if abs(y-y[0]).max()>.0001:
                targets.add(name)
                if ani['name']=='Walk':worst=max(worst,abs(y[-1]-y[0]).max())
                if ani['name']=='Hands':
                    for i,j in [(0,12),(20,32),(40,52),(60,72)]:
                        sub=y[(x[:,0]*24>=i-.0001)&(x[:,0]*24<=j+.0001)]
                        if len(sub)>1:worst=max(worst,np.max(abs(sub-sub[0])))
        print(ani['name'],dur,len(targets),'moving bones',len(ani['channels']),'channels','hold/loop error',worst,sorted(targets))
