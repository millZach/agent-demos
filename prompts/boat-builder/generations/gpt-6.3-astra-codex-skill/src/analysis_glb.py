from glbinfo import *
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree
def local(n):
    m=np.eye(4);m[:3,3]=n.get('translation',[0,0,0]);m[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()*n.get('scale',[1,1,1])
    return m
joints=g['skins'][0]['joints'];B=acc(g['skins'][0]['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
names=[g['nodes'][i]['name'] for i in joints]
def bones(clip,f):
    nodes=[n.copy() for n in g['nodes']]
    act=next(a for a in g['animations'] if a['name']==clip)
    for chan in act['channels']:
        sm=act['samplers'][chan['sampler']];t=acc(sm['input'])[:,0];c=acc(sm['output'])
        nodes[chan['target']['node']][chan['target']['path']]=c[np.argmin(abs(t-f/24))]
    mats=np.zeros((len(nodes),4,4))
    def traverse(ix,x):
        mat=x @ local(nodes[ix]);mats[ix]=mat
        for q in nodes[ix].get('children',[]):traverse(q,mat)
    for ix in g['scenes'][0]['nodes']:traverse(ix,np.eye(4))
    return mats[joints] @ B
def getmesh(ix,ip=0):
    p=g['meshes'][ix]['primitives'][ip]
    d={k:acc(v) for k,v in p['attributes'].items()}
    return d['POSITION'],d['JOINTS_0'],d['WEIGHTS_0'],acc(p['indices']).reshape(-1,3)
def pose(q,m):
    v,j,w,tri=q;sk=np.einsum('ni,nijk->njk',w,m[j])
    return np.einsum('ijk,ik->ij',sk[:,:3,:],np.c_[v,np.ones(len(v))])[:,[0,2,1]]/[.00224,-.00224,-.00224]+[0,604,784]
if __name__=='__main__':
    a=getmesh(16);b=getmesh(23);c=getmesh(15);d=getmesh(7);boot=getmesh(11)
    for f in range(24):
        m=bones('Walk',f)
        A=pose(a,m);B0=pose(b,m);C=pose(c,m);D=pose(d,m);foot=pose(boot,m)
        leg=foot[foot[:,0]>0];wr=leg[leg[:,2].argmax()]
        aa=[A[abs(A[:,2]-h)<4] for h in [314,325,335]];bb=[B0[abs(B0[:,2]-h)<4] for h in [314,325,335]]
        diff=cKDTree(A).query(B0)[0];q=diff.argmin()
        aa=A[(abs(A[:,2]-B0[q,2])<7)&(abs(A[:,1]-B0[q,1])<7)]
        print(f+1,'leg',round(wr[2]-784,2),'mallet',round(diff.min(),1),np.round(B0[q],1),'arm x',round(aa[:,0].max(),1) if len(aa) else '-', 'case',round(cKDTree(C).query(D)[0].min(),1))
