import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from studio import *
from forms import *
import numpy as np
def apply(o,m):
 only(o);bpy.ops.object.modifier_apply(modifier=m.name)
def sub(o,l):
 md=o.modifiers.new('Sculpt','SUBSURF');md.levels=l;apply(o,md)
def multi(o,l):
 only(o)
 md=o.modifiers.new('Detail levels','MULTIRES')
 for i in range(l):bpy.ops.object.multires_subdivide(modifier=md.name,mode='CATMULL_CLARK')
 md.levels=l;apply(o,md)
def remesh(o,vox,tgt):
 only(o);o.data.remesh_voxel_size=vox;o.data.use_remesh_preserve_volume=True
 bpy.ops.object.voxel_remesh()
 print(o.name,'voxels',len(o.data.polygons),flush=True)
 md=o.modifiers.new('Polish','SMOOTH');md.factor=.56;md.iterations=3;apply(o,md)
 status=bpy.ops.object.quadriflow_remesh(target_faces=tgt,use_mesh_symmetry=False,smooth_normals=True,seed=6)
 print('QUAD',status,len(o.data.polygons),flush=True)
 assert len(o.data.polygons)<2*tgt
def exportm(o,fn):
 v=np.empty(len(o.data.vertices)*3,dtype=np.float32);o.data.vertices.foreach_get('co',v)
 faces=[list(p.vertices) for p in o.data.polygons]
 np.savez(base+'build/'+fn,vertices=v.reshape(-1,3),faces=np.array(faces,dtype=np.int32))
def run():
 clean()
 o=trunk();sub(o,1);remesh(o,.014,12400)
 exportm(o,'body_quad')
 multi(o,2);exportm(o,'body_base')
 o=head();sub(o,1);remesh(o,.015,5600)
 exportm(o,'head_quad')
 multi(o,2);exportm(o,'head_base')
if __name__=='__main__':run()
