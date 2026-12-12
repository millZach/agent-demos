"""Studio render driver, from the final blend. See NOTES for batch settings.
blender -b bike.blend --python render.py -- benchmark 64
blender -b bike.blend --python render.py -- stills 144
blender -b bike.blend --python render.py -- spin 64 1 360
"""
import bpy, math, sys, os, time, json
import numpy as np
from mathutils import Vector as V
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parent
os.chdir(root)
sys.path.insert(0,str(root))
import studio
S=bpy.context.scene
studio.device(S)
S.render.resolution_x=1080
S.render.resolution_y=1350
cam=S.camera
args=sys.argv[sys.argv.index('--')+1:]
mode=args[0]
spp=int(args[1]) if len(args)>1 else 64
# The bike is fixed in world space. Walk the camera in a level, closed circular orbit.
# Fit the complete evaluated silhouette before smoothing the focal length and shift.
def orbit():
    import math
    dg=bpy.context.evaluated_depsgraph_get()
    arrays=[]
    for col in S.collection.children:
        if col.name.startswith('VEYRN'):
            for o in col.all_objects:
                me=o.evaluated_get(dg).data
                pos=np.empty(3*len(me.vertices),np.float32)
                me.vertices.foreach_get('co',pos)
                arrays.append(pos.reshape((-1,3)))
    vs=np.vstack(arrays)
    # Keep the full exterior envelope. The central box sits inside this support hull.
    vs=vs[(abs(vs[:,0])>.60)|(abs(vs[:,1])>.204)|(vs[:,2]>.97)|(vs[:,2]<.104)]
    X,Y,Z=np.ascontiguousarray(vs.T)
    focus=V((0,0,.542))
    samples=[]
    for i in range(360):
        a=math.radians(30+i)
        loc=V((3.86*math.cos(a),-3.86*math.sin(a),.739))
        rot=(focus-loc).to_track_quat('-Z','Y')
        inv=rot.inverted().to_matrix()
        def space(i):
            return inv[i][0]*X+inv[i][1]*Y+inv[i][2]*Z-inv[i].dot(loc)
        d=-space(2)
        x=space(0)/d
        y=space(1)/d
        x0,x1,y0,y1=map(float,(x.min(),x.max(),y.min(),y.max()))
        wfit=(x1-x0)/.904
        hfit=(y1-y0)/(1.25*.884)
        fit=(wfit**12+hfit**12)**(1/12)
        samples.append((loc,rot,(x0+x1)*.5,(y0+y1)*.5,fit,x0,x1,y0,y1))
    # Circular Gaussian smoothing across the edit for C-infinity reframing.
    data=[]
    for i in range(360):
        def filt(k,sigma):
            v=w=0
            for j in range(-24,25):
                g=math.exp(-.5*(j/sigma)**2)
                w+=g;v+=g*samples[(i+j)%360][k]
            return v/w
        loc,rot,_,_,_,x0,x1,y0,y1=samples[i]
        dx,dy,fit=filt(2,5.25),filt(3,5.25),filt(4,7.5)
        margins=[.5+(x0-dx)/fit,.5-(x1-dx)/fit,.5+(y0-dy)/(fit*1.25),.5-(y1-dy)/(fit*1.25)]
        data.append(dict(loc=list(loc),quat=list(rot),lens=36/fit,sx=dx/fit,sy=dy/fit,margins=margins))
    margin=min(min(v['margins']) for v in data)
    print('Minimum fractional margin across 360 frames',round(margin,5),flush=True)
    assert margin>.025
    (root/'orbit.json').write_text(json.dumps(data,indent=1),'utf8')
    return data
def pose(i):
    data=track[i-1]
    cam.location=data['loc']
    cam.rotation_mode='QUATERNION'
    cam.rotation_quaternion=data['quat']
    cam.data.dof.use_dof=False
    cam.data.lens=data['lens']
    cam.data.shift_x=data['sx']
    cam.data.shift_y=data['sy']
    bpy.context.view_layer.update()
def do_spin(i,name,spp,width=1080):
    pose(i)
    return studio.render(S,name,width,int(width*1.25),spp)
if mode=='stills':
    for v in ['hero','closeup-1','closeup-2','closeup-3']:
        if args[2:] and v not in args[2:]:continue
        studio.setup(S,v)
        studio.render(S,v,2160,2700,spp)
elif mode=='benchmark':
    track=orbit()
    dt=do_spin(1,'previews/benchmark',spp)
    print('Cold frame',dt,'seconds',flush=True)
    for j in [64,154,334]:
        do_spin(j,'previews/r5-angle-%d'%j,spp)
    cam.rotation_mode='XYZ'
    cam.data.shift_x=cam.data.shift_y=0
    studio.preview(S,'r5',['hero','closeup-3'],800,24)
elif mode=='spin':
    track=orbit()
    start=int(args[2]) if len(args)>2 else 1
    end=int(args[3]) if len(args)>3 else 360
    t0=time.perf_counter()
    for i in range(start,end+1):
        dt=do_spin(i,'frames/turn-%04d'%i,spp)
        elapsed=time.perf_counter()-t0
        print('FRAME',i,'took',round(dt,3),'cumulative',round(elapsed,3),'average',round(elapsed/(i-start+1),3),flush=True)
elif mode=='proof':
    track=orbit()
    for j in range(1,361,12):do_spin(j,'previews/proof-%03d'%j,6,384)

