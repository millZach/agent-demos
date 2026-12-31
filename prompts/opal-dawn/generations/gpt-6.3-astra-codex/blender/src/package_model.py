"""Native scene and portable glTF character output."""
import json,struct
from pathlib import Path
from atelier import *

def verify_paint(doc,binary):
    """Map every material primitive to its own point colours in bind space.

    Blender 5.2 can fill later material slots with neutral white. Repair only
    those colour accessors, so the secondary face and lash paint is portable.
    """
    from mathutils.kdtree import KDTree
    def floats(index):
        a=doc['accessors'][index]
        view=doc['bufferViews'][a['bufferView']]
        assert a['type'] in ('VEC3','VEC4') and a['componentType']==5126
        dim=int(a['type'][-1])
        return np.ndarray((a['count'],dim),'<f4',binary,
            offset=8+view.get('byteOffset',0)+a.get('byteOffset',0),
            strides=(view.get('byteStride',dim*4),4))
    count=0
    for mesh in doc['meshes']:
        me=bpy.data.meshes[mesh['name']]
        for p in mesh['primitives']:
            a=p['attributes']
            c=floats(a['COLOR_0'])
            if not np.all(c>.99999): continue
            material=doc['materials'][p['material']]['name']
            m=me.materials.find(material)
            assert m>=0
            ids=set(i for face in me.polygons if face.material_index==m for i in face.vertices)
            tree=KDTree(len(ids))
            for i in ids:
                x,y,z=me.vertices[i].co
                tree.insert((x,z,-y),i)
            tree.balance()
            layer=me.color_attributes['Opal']
            max_dist=0.
            for i,point in enumerate(floats(a['POSITION'])):
                _,idx,d=tree.find(point)
                max_dist=max(d,max_dist)
                c[i]=layer.data[idx].color[:c.shape[1]]
            assert max_dist<.000005,(me.name,material,max_dist)
            count+=len(c)
            ac=doc['accessors'][a['COLOR_0']]
            for k,fn in [('min',np.min),('max',np.max)]:
                if k in ac: ac[k]=fn(c,axis=0).tolist()
    print('Verified material slots. Restored paint on',count,'vertices.',flush=True)

def initial_pose(filepath,action_prefix='02'):
    """Store an articulated ready pose in glTF nodes, leaving bind matrices intact."""
    with Path(filepath).open('rb') as stream:
        magic,version,total,length,kind=struct.unpack('<4s4I',stream.read(20))
        assert magic==b'glTF' and version==2 and kind==0x4E4F534A
        doc=json.loads(stream.read(length))
        binary=bytearray(stream.read())
    assert struct.unpack_from('<I',binary,4)[0]==0x004E4942
    verify_paint(doc,binary)
    clip=next((a for a in doc.get('animations',[]) if a['name'].startswith(action_prefix)),{'channels':[]})
    for track in clip['channels']:
        goal=track['target']
        if goal['path']=='weights': continue
        sampler=clip['samplers'][track['sampler']]
        ac=doc['accessors'][sampler['output']]
        view=doc['bufferViews'][ac['bufferView']]
        assert ac['componentType']==5126 and ac['type'] in ('VEC3','VEC4')
        size=int(ac['type'][-1])
        offset=8+ac.get('byteOffset',0)+view.get('byteOffset',0)
        if sampler.get('interpolation')=='CUBICSPLINE':
            offset+=view.get('byteStride',size*4)
        node=doc['nodes'][goal['node']]
        assert 'matrix' not in node
        node[goal['path']]=list(struct.unpack_from('<'+'f'*size,binary,offset))
    doc['asset']['copyright']='Opal Dawn. Hand and forearm adapted from Mesh Wizard, MIT. See accompanying notices.'
    doc['scenes'][doc.get('scene',0)]['name']='Opal Dawn'
    assert len(doc['buffers'])==1 and 'uri' not in doc['buffers'][0] and not doc.get('images')
    payload=json.dumps(doc,ensure_ascii=False,separators=(',',':')).encode('utf8')
    payload+=b' '*((-len(payload))%4)
    with Path(filepath).open('wb') as stream:
        stream.write(struct.pack('<4s4I',magic,version,len(payload)+len(binary)+20,len(payload),kind))
        stream.write(payload)
        stream.write(binary)

def setup(scene,arm,motions,gallery):
    from look import camera
    from portable import prepare
    prepare(bpy)
    if motions:
        from actions import isolate
        isolate(arm,'02',1)
    scene.name='Opal Dawn'
    scene.render.filepath='//renders/opal_'
    scene.cycles.samples=12
    scene.cycles.device='CPU'
    scene.unit_settings.system='METRIC'
    scene.unit_settings.scale_length=1.
    scene.unit_settings.length_unit='CENTIMETERS'
    if gallery:
        import night
        night.show(scene,True)
    if motions:
        camera(scene,'03   /   Nightfall',(-8,0,1200),1460,179,0,1080,1920)
        camera(scene,'04   /   Wingspan',(0,0,1050),4080,0,0,1080,1920)
        camera(scene,'05   /   Three-quarter',(0,0,1260),1570,32,0,1080,1920)
    cam=camera(scene,'Opal Dawn   /   9×16',(17,0,1200),1440,0,0,1080,1920)
    cam.data.passepartout_alpha=1.
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=arm
    arm.select_set(True)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                view=area.spaces.active
                view.shading.type='SOLID'
                view.shading.light='FLAT'
                view.shading.color_type='VERTEX'
                view.shading.background_type='VIEWPORT'
                view.shading.background_color=rgb('20152e')
                view.overlay.show_overlays=False
                view.show_gizmo=False
                region=view.region_3d
                region.view_location=(0.,0.,1.17)
                region.view_distance=2.32
                region.view_rotation=Quaternion(X,pi/2)
                region.view_perspective='CAMERA'
                region.view_camera_zoom=-2.
    if motions:
        note=bpy.data.texts.new('START HERE  ·  Opal Dawn')
        note.write("""OPAL DAWN
Moon Pearl   /   portrait sculpture

F12 renders the front portrait at 1080 × 1920 with the ink and silk shaders.
The initial solid view uses painted vertex colours for fast posing.
Toggle Overlays to see the selected armature and enter Pose Mode.
Use the named bone collections to isolate controls.

The Dope Sheet > Action Editor holds three takes.
01 Aurora is a four-second loop at 24 fps. Play 1–96. Key 97 closes the loop.
02 Moon Pearl is the opening portrait.
03 Nightfall is the over-shoulder pose. Select camera 03. In collection 91,
make Sidereal garden selectable and set its Z rotation to 180°.
Return Z to 0° for the front portrait.
The selected rig has Blink.L, Blink.R and Part lips as custom properties.
Key or edit them in your own action. Values run from zero to one.

For a clean turntable, hide collection 91 and set the world to Dusk.
The GLB carries the character, clips, morphs and PBR vertex colours.
It omits the Blender gallery, cameras and custom Blender shading nodes.

The original adult character is Opal Dawn, age 29.
Hand and forearm adapted from Mesh Wizard by millZach, MIT.
See accompanying licence texts for asset and source notices.
""")
        for filename in ('LICENSE.Mesh-Wizard','LICENSE.handy'):
            source=Path(__file__).parent/filename
            bpy.data.texts.new(filename).write(source.read_text(encoding='utf8'))
    assert not bpy.data.libraries
    assert all(image.source not in ('FILE','SEQUENCE','MOVIE') for image in bpy.data.images)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.view_layer.update()

def glb(filepath,rig,motions):
    originals={name:key for key,(name,*_) in PALETTE.items()}
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objects:
        ob.select_set(True)
        for slot in ob.material_slots:
            slot.material=make_material(originals[slot.material.name],True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active=rig
    bpy.context.view_layer.update()
    opts=dict(filepath=str(filepath),export_format='GLB',use_selection=True,
              export_materials='EXPORT',export_vertex_color='MATERIAL',export_shared_accessors=False,export_texcoords=False,
              export_normals=True,export_skins=True,export_all_influences=False,export_influence_nb=4,
              export_morph=True,export_morph_normal=False,export_animations=motions,
              export_animation_mode='ACTIONS',export_force_sampling=True,export_anim_slide_to_zero=True,export_frame_range=False,
              export_optimize_animation_size=False,export_current_frame=True,export_rest_position_armature=True,
              export_lights=False,export_cameras=False,export_yup=True,export_apply=False)
    valid=bpy.ops.export_scene.gltf.get_rna_type().properties
    unsupported=[k for k in opts if k not in valid]
    if unsupported: print('Not available in this version:',unsupported,flush=True)
    result=bpy.ops.export_scene.gltf(**{k:v for k,v in opts.items() if k in valid})
    if 'FINISHED' not in result: raise RuntimeError('glTF export failed')
    initial_pose(filepath)
