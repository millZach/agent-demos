import bpy
s=bpy.context.scene
c=s.cycles
for p in c.bl_rna.properties:
    try: v=getattr(c,p.identifier)
    except Exception as e: v='?'
    extra=''
    if p.type=='ENUM': 
        try: extra=str([i.identifier for i in p.enum_items])
        except: pass
    print('CY',p.identifier,v,extra)
r=s.render
for p in r.bl_rna.properties:
    try: v=getattr(r,p.identifier)
    except Exception as e: v='?'
    print('RD',p.identifier,str(v)[:80])
vl=bpy.context.view_layer
for p in vl.bl_rna.properties:
    if 'pass' in p.identifier: print('VL',p.identifier)
for p in vl.cycles.bl_rna.properties: print('VLC',p.identifier)
print('scene comp', [p.identifier for p in s.bl_rna.properties if 'node' in p.identifier or 'comp' in p.identifier])
print('view', [i.identifier for i in s.view_settings.bl_rna.properties['view_transform'].enum_items], s.view_settings.view_transform)
bpy.ops.mesh.primitive_cube_add()
bpy.ops.object.light_add(type='POINT')
L=bpy.context.object.data
print('LIGHT',[p.identifier for p in L.bl_rna.properties])
print('LIGHTCY',[p.identifier for p in L.cycles.bl_rna.properties])
m=bpy.data.materials.new('x'); m.use_nodes=True
n=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]
print('PRINC',[(i.name,i.type) for i in n.inputs])
