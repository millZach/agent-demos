import os,sys
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,root+'/src')
from show import *
arg=sys.argv[sys.argv.index('--')+1:]
import numpy as np
def setup_scene():
    import show
    global scene
    show.scene=scene=bpy.context.scene
    scene.render.engine='CYCLES'
    scene.cycles.samples=5;scene.cycles.use_denoising=False
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='None'
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.render.resolution_percentage=100
    scene.world=bpy.data.worlds.new('Studio')
    scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.72,.706,.70,1)
def evaluate(label):
    arm=next(ob for ob in scene.objects if ob.type=='ARMATURE')
    print(label,arm.name,'bones',len(arm.data.bones))
    action=arm.animation_data.action
    print('clip',action.name,action.frame_range)
    a,b=map(round,action.frame_range)
    def cloud(frame):
        scene.frame_set(frame)
        deps=bpy.context.evaluated_depsgraph_get()
        vs=[]
        for ob in scene.objects:
            if ob.type=='MESH' and ob.modifiers.get('Armature',None) is not None or ob.type=='MESH' and any(m.type=='ARMATURE' for m in ob.modifiers):
                oo=ob.evaluated_get(deps)
                vs.extend([oo.matrix_world@v.co for v in oo.data.vertices])
        return np.array(vs)
    q=cloud(a);end=cloud(b);passing=cloud(round(a+(b-a)*.25))
    print('loop pose delta',np.max(np.abs(q-end)),'passing delta',np.max(np.abs(q-passing)),'ground',q[:,2].min())
    print('triangles',sum(len(ob.data.loop_triangles) for ob in scene.objects if ob.type=='MESH' and ob.modifiers.get('Armature',None) is not None or ob.type=='MESH' and any(m.type=='ARMATURE' for m in ob.modifiers)))
    return arm,a,b
if 'blend' in arg:
    bpy.ops.wm.open_mainfile(filepath=root+'/final/heroine.blend')
    scene=bpy.context.scene
    print('loaded frame',scene.frame_current,'fps',scene.render.fps,'packed',[(im.name,len(im.packed_files)) for im in bpy.data.images])
    print('node types',[(m.name,[n.type for n in m.node_tree.nodes]) for m in bpy.data.materials if m.use_nodes])
    arm,a,b=evaluate('Working')
    scene.frame_set(1)
    scene.render.filepath=root+'/work/saved.png';bpy.ops.render.render(write_still=True)
    setup_scene()
    render('source0',0,0,446,900,668,1350)
    render('source-30',-30,4,159,245,820,900)
    scene.frame_set(9);render('source9',180,8,442,908,640,1200)
if "glb" in arg:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    setup_scene()
    scene.render.fps=30
    bpy.ops.import_scene.gltf(filepath=root+'/final/heroine.glb',merge_vertices=False)
    arm,a,b=evaluate('Game')
    for m in bpy.data.materials:
        print('Material',m.name,m.use_backface_culling,[(n.type,n.name) for n in m.node_tree.nodes])
    cycles_cull()
    scene.frame_set(a)
    render('game0',0,0,446,900,668,1350)
    render('game-30',-30,4,159,245,820,900)
    scene.frame_set(a+8);render('game9',180,8,442,908,640,1200)
    for angle,i in [(90,2),(-90,18),(-145,13),(146,28),(-24,22)]:
        scene.frame_set(a+i)
        render('game'+str(angle),angle,6,450,910,630,1160)
    arm.data.pose_position='REST'
    for a in [0,90,180,-90,-32]:
        render('rest'+str(a),a,0,446,892,454,892)
    for a in [0,90,180,-90,-32,45]:
        render('focus'+str(a),a,0,95,169,840,720,y=7)
