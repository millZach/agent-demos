"""Small independent CPU viewer for this GLB. Checks the default pose, actions and colours.
This is a studio verification tool, not a general glTF loader. Its command line and optional
Python dependencies are described in the accompanying README.
"""
import os
for variable in ('OPENBLAS_NUM_THREADS','NUMBA_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[variable]='1'
import sys,struct,json,argparse
from pathlib import Path
from functools import lru_cache
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree
from PIL import Image
from numba import njit

@njit(cache=False)
def raster(zbuf,dst,vertices,colors,faces):
    # Orthographic triangle raster with barycentric colour and a depth buffer.
    height,width=zbuf.shape
    for a,b,c in faces:
        x0,y0,z0=vertices[a]
        x1,y1,z1=vertices[b]
        x2,y2,z2=vertices[c]
        xlo=max(0,int(np.floor(min(x0,x1,x2))))
        xhi=min(width-1,int(np.ceil(max(x0,x1,x2))))
        ylo=max(0,int(np.floor(min(y0,y1,y2))))
        yhi=min(height-1,int(np.ceil(max(y0,y1,y2))))
        cross=(x1-x0)*(y2-y0)-(y1-y0)*(x2-x0)
        if abs(cross)<1e-10: continue
        for y in range(ylo,yhi+1):
            for x in range(xlo,xhi+1):
                dx=x+.5-x0
                dy=y+.5-y0
                u=(dx*(y2-y0)-dy*(x2-x0))/cross
                if u<0 or u>1: continue
                v=((x1-x0)*dy-(y1-y0)*dx)/cross
                if v<0 or u+v>1: continue
                depth=z0*(1-u-v)+z1*u+z2*v
                if depth<zbuf[y,x]: continue
                zbuf[y,x]=depth
                for k in range(3):
                    dst[y,x,k]=colors[a,k]*(1-u-v)+colors[b,k]*u+colors[c,k]*v

def unit(vec): return vec/np.linalg.norm(vec)
def load(path):
    with path.open('rb') as f:
        magic,version,length,offset,desc=struct.unpack('<4s4I',f.read(20))
        assert magic==b'glTF' and version==2 and length==path.stat().st_size
        assert desc==0x4e4f534a
        g=json.loads(f.read(offset))
        count,k=struct.unpack('<2I',f.read(8))
        assert k==0x004e4942
        buf=f.read()
        assert len(buf)==count and len(g['buffers'])==1 and not g.get('images')
    def chunk(ac,n,components,dtype):
        b=g['bufferViews'][ac['bufferView']]
        dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[dtype])
        stride=b.get('byteStride',components*dt.itemsize)
        return np.ndarray((n,components),dt,buf,b.get('byteOffset',0)+ac.get('byteOffset',0),(stride,dt.itemsize))
    @lru_cache(None)
    def data(i):
        a=g['accessors'][i]
        count=a['count'];k={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
        values=chunk(a,count,k,a['componentType']) if 'bufferView' in a else np.zeros((count,k),np.float32)
        if 'sparse' in a:
            s=a['sparse'];values=values.copy()
            indices=chunk(s['indices'],s['count'],1,s['indices']['componentType']).ravel()
            values[indices]=chunk(s['values'],s['count'],k,a['componentType'])
        if a.get('normalized'): values=values.astype('f')/np.iinfo(values.dtype).max
        return values
    return g,data

def evaluate(g,data,label):
    repeat=label=='default'
    frame=0
    nodes=[n.copy() for n in g['nodes']]
    if not repeat:
        prefix,frame=label.split('-')
        frame=int(frame)-1
        clip=next(c for c in g['animations'] if c['name'].startswith(prefix))
        for channel in clip['channels']:
            s=clip['samplers'][channel['sampler']]
            n=s['input'];t=data(n).ravel()
            target=channel['target']
            k=int(np.argmin(abs(t-t[0]-frame/24)))
            assert abs(t[k]-t[0]-frame/24)<.00001
            nodes[target['node']][target['path']]=data(s['output'])[k]
    world={}
    def traverse(i,parent):
        n=nodes[i]
        r=Rotation.from_quat(n.get('rotation',(0,0,0,1))).as_matrix()
        m=np.eye(4)
        m[:3,:3]=r*np.array(n.get('scale',(1.,1.,1.)))
        m[:3,3]=n.get('translation',(0,0,0))
        world[i]=parent@m
        for child in n.get('children',[]): traverse(child,world[i])
    for i in g['scenes'][g['scene']]['nodes']: traverse(i,np.eye(4))
    skin=g['skins'][0]
    inv=data(skin['inverseBindMatrices']).reshape((-1,4,4)).transpose((0,2,1))
    bind=(np.stack([world[i] for i in skin['joints']])@inv).astype('f')
    for i,n in enumerate(nodes):
        if 'mesh' not in n: continue
        assert n['skin']==0
        mesh=g['meshes'][n['mesh']]
        for p in mesh['primitives']:
            a=p['attributes']
            xyz=data(a['POSITION']).copy()
            for target,amount in zip(p.get('targets',()),n.get('weights',mesh.get('weights',()))):
                xyz+=data(target['POSITION'])*amount
            v4=np.column_stack([xyz,np.ones(len(xyz),dtype='f')])
            w=data(a['WEIGHTS_0']);j=data(a['JOINTS_0'])
            assert np.max(np.abs(w.sum(axis=1)-1))<1.e-4
            joint=np.zeros((len(xyz),3,4),'f')
            for k in range(4):
                joint+=bind[j[:,k],:3,:]*w[:,k,None,None]
            positions=np.einsum('nij,nj->ni',joint,v4)
            norms=np.einsum('nij,nj->ni',joint[:,:,:3],data(a['NORMAL']))
            norms/=np.linalg.norm(norms,axis=1,keepdims=True).clip(1.e-7)
            paint=data(a['COLOR_0'])[:,:3]
            tris=data(p['indices']).reshape((-1,3))
            assert np.isfinite(positions).all()
            yield mesh['name'],positions,norms,paint,tris,g['materials'][p['material']]

def view(g,data,label,out,landmarks):
    reverse=label.startswith('03')
    sign=-1. if reverse else 1.
    scale=2
    w,h=450*scale,800*scale
    z=np.full((h,w),-10.,'f')
    frame=np.empty((h,w,3),'f');frame[:]=(.031,.014,.071)
    groups={}
    warnings=[]
    for name,xyz,norm,paint,tri,mat in evaluate(g,data,label):
        # GLB world is Y-up. Convert to Blender coordinates for numerical comparison.
        groups.setdefault(name,[]).append(xyz[:,[0,2,1]]*np.array([1,-1,1],'f'))
        v=xyz.copy()
        v[:,0]=w/2+sign*(v[:,0]-(.017 if not reverse else -.008))*h/1.44
        v[:,1]=h/2-(v[:,1]-1.2)*h/1.44
        v[:,2]*=sign
        normals=norm.copy();normals[:,2]*=sign;normals[:,0]*=sign
        if mat.get('doubleSided'): normals[normals[:,2]<0]*=-1.
        daylight=normals@unit(np.array((.44,.69,.74),'f'))
        edge=(1.-np.abs(normals[:,2]).clip(0,1))**3
        colour=paint*(.54+.53*daylight.clip(0,1))[:,None]
        m=mat['pbrMetallicRoughness']
        half=normals@unit(np.array((.44,.69,1.74),'f'))
        colour+=((.06+.17*m.get('metallicFactor',1.))*half.clip(0,1)**26)[:,None]
        colour+=edge[:,None]*np.array([.053,.021,.059],'f')
        colour+=np.asarray(mat.get('emissiveFactor',[0,0,0]),'f')*.61
        if np.all(paint[tri.ravel()]>.99999):
            warnings.append((name,mat['name']))
        raster(z,frame,v,colour,tri)
    avg=frame.reshape((h//scale,scale,w//scale,scale,3)).mean((1,3))
    srgb=np.where(avg<=.0031308,12.92*avg,1.055*np.maximum(0,avg)**(1/2.4)-.055)
    Image.fromarray(np.round(srgb.clip(0,1)*255).astype('u1')).save(out/('software-'+label+'.png'))
    deltas={}
    if landmarks:
        refs=landmarks['02-1' if label=='default' else label]
        for name,p in groups.items():
            tree=cKDTree(np.concatenate(p))
            deltas[name]=float(np.max(tree.query(np.asarray(refs[name]))[0])*1000.)
    return {'label':label,'paint_warnings':warnings,'mesh_count':len(groups),
            'max_vertex_delta_mm':round(max(deltas.values(),default=0.),6),'compared_native':bool(landmarks)}
def main():
    p=argparse.ArgumentParser()
    p.add_argument('asset',type=Path)
    p.add_argument('--out',type=Path,default=Path('checks'))
    p.add_argument('--landmarks',type=Path)
    p.add_argument('--frames',default='default,01-23,01-49,03-1')
    args=p.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    g,data=load(args.asset)
    refs=json.loads(args.landmarks.read_text(encoding='utf8')) if args.landmarks else None
    result=[]
    for label in args.frames.split(','):
        item=view(g,data,label,args.out,refs)
        result.append(item)
        print('CPU',label,'max mm',item['max_vertex_delta_mm'],'blank colours',len(item['paint_warnings']),flush=True)
    (args.out/'software.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    assert not any(r['max_vertex_delta_mm']>.015 or r['paint_warnings'] for r in result)
if __name__=='__main__': main()
