"""Read-only topology, skinning, and glTF round-trip checks in Blender."""
from pathlib import Path
from collections import Counter
import json,sys
import bpy,bmesh,numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree

def active_arm():
    return next(ob for ob in bpy.context.scene.objects if ob.type=='ARMATURE')
def meshes():
    return [ob for ob in bpy.context.scene.objects if ob.type=='MESH' and ob.vertex_groups]
def evaluated(ob):
    deps=bpy.context.evaluated_depsgraph_get()
    obj=ob.evaluated_get(deps)
    return obj,obj.to_mesh()
def coords(ob):
    obj,me=evaluated(ob)
    xyz=np.empty(3*len(me.vertices),dtype='f')
    me.vertices.foreach_get('co',xyz)
    mat=np.array(obj.matrix_world)
    result=xyz.reshape((-1,3)) @ mat[:3,:3].T+mat[:3,3]
    obj.to_mesh_clear()
    return result
def probe():
    arm=active_arm()
    for side in ('L','R'):
        print('Finger data',side,'dorsal and angle')
        for name in ('Thumb','Index','Middle','Ring','Little'):
            n=f'{name}3.{side}'
            b=arm.pose.bones[n]
            mat=b.matrix.to_3x3().normalized()
            d=mat@V((0,1,0));normal=mat@V((0,0,-1))
            p1=b.head*1000;p2=b.tail*1000
            values=[tuple(round(k,3) for k in v) for v in (p1,p2,d,normal)]
            print(n,*values)
    for ob in meshes():
        if 'seamless' not in ob.name: continue
        bm=bmesh.new();bm.from_mesh(ob.data)
        bm.edges.ensure_lookup_table()
        border=[ed for ed in bm.edges if not ed.is_manifold]
        print(ob.name, 'open edges',len(border),'noncontiguous normals',len([ed for ed in bm.edges if not ed.is_contiguous]))
        for e in border[:6]:
            print('border at', e.verts[0].co)
        bm.free()
    print('gltf flags',list(bpy.ops.export_scene.gltf.get_rna_type().properties.keys()))
    for prop in bpy.ops.export_scene.gltf.get_rna_type().properties:
        if prop.identifier in ['export_animation_mode','export_materials','export_vertex_color','export_format']:
            print(prop.identifier,[(item.identifier,item.name) for item in prop.enum_items])
def summary(path,arm=None):
    arm=arm or active_arm()
    objs=meshes()
    weights=[len(v.groups) for o in objs for v in o.data.vertices]
    skin=next(o for o in objs if 'seamless' in o.name)
    names=[b.name for b in arm.data.bones]
    keys={o.name:[k.name for k in o.data.shape_keys.key_blocks[1:]] for o in objs if o.data.shape_keys}
    assert all(f'{digit}{n}.{side}' in names for side in ('L','R') for digit in ('Index','Middle','Little','Ring','Thumb') for n in (1,2,3))
    assert all(f'Toe{n}.{side}' in names for side in ('L','R') for n in range(1,6))
    # glTF splits normals, UVs and material seams. Weld exact clones for this report.
    bm=bmesh.new();bm.from_mesh(skin.data)
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1.e-7)
    border=sum(not e.is_manifold for e in bm.edges)
    remaining=set(bm.verts)
    components=0
    while remaining:
        todo=[remaining.pop()];components+=1
        while todo:
            v=todo.pop()
            for e in v.link_edges:
                other=e.other_vert(v)
                if other in remaining: remaining.remove(other);todo.append(other)
    bm.free()
    result=dict(meshes=len(objs),total_vertices=sum(len(o.data.vertices) for o in objs),
        triangles=sum(len(f.vertices)-2 for o in objs for f in o.data.polygons),weight_counts=dict(Counter(weights)),
        continuous_skin_components=components,skin_boundary_edges=border,
        bones=len(names),actions={a.name:[round(v,2) for v in a.frame_range] for a in bpy.data.actions},
        shapes=keys,materials=len(set(m.name for o in objs for m in o.data.materials if m)),
        all_have_color=all(len(o.data.color_attributes)>0 for o in objs))
    path=Path(path)
    path.write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print(json.dumps(result,indent=1,ensure_ascii=False))
    return result
