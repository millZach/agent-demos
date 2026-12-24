"""hairb.py - second step alone: opens the finished face, makes hair and goggles again."""
import bpy,sys,os,time
H=os.path.dirname(os.path.abspath(__file__));sys.path[:0]=[H,os.path.join(H,'..','src')]
import numpy as np
from mathutils.bvhtree import BVHTree
OUT='/root/work/anime/tmp/head/';t0=time.time()
bpy.ops.wm.open_mainfile(filepath=OUT+'face.blend')
for n_,i_ in (('tx_skin.png',0),('tx_marks.png',0),('tx_iris.png',1)):
    im=[i for i in bpy.data.images if i.name.startswith(n_[:-4])]
    for i in im: i.unpack(method='REMOVE') if i.packed_file else None; i.filepath=os.path.join(H,n_); i.reload(); i.pack()
COL=bpy.data.collections['HEAD'];rig=bpy.data.objects['hero_rig'];face=bpy.data.objects['FACE'];z=np.load(OUT+'base.npz')
def mesh(name,V,Fs,mats,bone='head',smooth=True,uv=None):
    me=bpy.data.meshes.new(name);me.from_pydata([tuple(map(float,v)) for v in V],[],[tuple(int(i) for i in q) for q in Fs])
    if smooth: me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    for m in (mats if isinstance(mats,(list,tuple)) else [mats]): me.materials.append(m)
    ob=bpy.data.objects.new(name,me);COL.objects.link(ob)
    if uv is not None:
        l=me.uv_layers.new(name='UVMap')
        for lp in me.loops: l.data[lp.index].uv=uv[lp.vertex_index]
    if bone:
        ob.vertex_groups.new(name=bone).add(range(len(V)),1.,'REPLACE');md=ob.modifiers.new('rig','ARMATURE');md.object=rig;ob.parent=rig
    return ob
def attr(ob,n,v,vec=False):
    a=ob.data.attributes.new(n,'FLOAT_VECTOR' if vec else 'FLOAT','POINT');a.data.foreach_set('vector' if vec else 'value',np.asarray(v,dtype=np.float32).ravel())
awake=lambda:bpy.data.node_groups['HEAD_STATE']
import hair
S=z['co'];hair.make(dict(COL=COL,rig=rig,mesh=mesh,attr=attr,face=face,f=None,SUB={'':S},BV={'':BVHTree.FromPolygons(S.tolist(),z['fa'].tolist())},awake=awake,H=H))
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT+'head.blend',compress=True);print('hair saved %.0fs'%(time.time()-t0))
