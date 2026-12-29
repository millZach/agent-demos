import bpy,sys,os,pickle,math
from mathutils import Vector,Quaternion,Matrix
from math import radians,sin,cos,pi
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(root)
sys.path.insert(0,root+'/src')
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=3
scene.cycles.use_denoising=False
scene.view_settings.view_transform='Standard'
scene.display_settings.display_device='sRGB'
scene.view_settings.look='None'
scene.world=bpy.data.worlds.new('Paper')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.72,.706,.70,1)
scene.render.image_settings.file_format='PNG'
scene.render.image_settings.color_mode='RGB'
scene.render.resolution_percentage=100
scale=.002
def coord(p):
    x,y,t=p
    return (x*scale,y*scale,(866-t)*scale)
def load():
    im=bpy.data.images.load(root+'/work/Almanac.png')
    im.name="Almanac • painted color";im.pack()
    mat=bpy.data.materials.new('Gouache • color atlas');mat.use_nodes=True;mat.use_backface_culling=True
    t=mat.node_tree;t.nodes.clear()
    o=t.nodes.new('ShaderNodeOutputMaterial')
    e=t.nodes.new('ShaderNodeEmission')
    i=t.nodes.new('ShaderNodeTexImage');i.image=im
    i.location=(-560,0);e.location=(-190,0);o.location=(40,0)
    t.links.new(i.outputs[0],e.inputs[0]);t.links.new(e.outputs[0],o.inputs[0])
    # Transparent reverse faces for Cycles. Exporter sees a single-sided unlit image.
    with open('work/mesh.dat','rb') as fil:source=pickle.load(fil)
    obs=[]
    for name,(v,b,f,uv) in source.items():
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata([coord(p) for p in v],[],f)
        mesh.update()
        mesh.uv_layers.new(name="Atlas")
        mesh.uv_layers.active.data.foreach_set('uv',[k for p in uv for k in p])
        for poly in mesh.polygons:poly.use_smooth=True
        mesh.materials.append(mat)
        obj=bpy.data.objects.new(name,mesh);scene.collection.objects.link(obj)
        groups={}
        for j,weights in enumerate(b):
            for bone,value in weights.items():
                if bone not in groups:groups[bone]=obj.vertex_groups.new(name=bone)
                groups[bone].add([j],float(value),'REPLACE')
        obs.append(obj)
    return obs
def cycles_cull():
    scene.cycles.transparent_max_bounces=18
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.use_backface_culling:continue
        t=mat.node_tree
        o=next(n for n in t.nodes if n.type=='OUTPUT_MATERIAL')
        s=o.inputs[0].links[0].from_socket
        g=t.nodes.new("ShaderNodeNewGeometry");m=t.nodes.new("ShaderNodeMixShader");a=t.nodes.new("ShaderNodeBsdfTransparent")
        t.links.new(g.outputs["Backfacing"],m.inputs[0]);t.links.new(s,m.inputs[1]);t.links.new(a.outputs[0],m.inputs[2]);t.links.new(m.outputs[0],o.inputs[0])
def render(name,yaw,el,t,size,width,height,x=0,y=0,persp=0):
    if not scene.camera:
        data=bpy.data.cameras.new('Review')
        scene.camera=bpy.data.objects.new('Review',data)
        scene.collection.objects.link(scene.camera)
    cam=scene.camera
    a=radians(yaw);b=radians(el)
    v=Vector((sin(a)*cos(b),-cos(a)*cos(b),sin(b)))
    cam.location=Vector(coord((x,y,t)))+v*(3 if not persp else persp)
    cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler()
    cam.data.type='ORTHO' if not persp else 'PERSP'
    cam.data.ortho_scale=size*scale
    if persp:cam.data.lens=36*persp/(size*scale)
    scene.render.resolution_x=width;scene.render.resolution_y=height
    scene.render.filepath=root+'/work/'+name+'.png'
    bpy.ops.render.render(write_still=True)
if __name__=='__main__':
    obs=load()
    arg=sys.argv[sys.argv.index('--')+1:]
    if 'final' in arg:
        exec(open('src/final.py').read())
    cycles_cull()
    if 'head' in arg:
        for a,b in [(0,0),(90,0),(-44,6),(180,0),(0,86)]:
            render('head'+str(a)+'_'+str(b),a,b,95,169,840,720,y=7)
        render('bust',10,0,164,299,850,930)
    if 'body' in arg:
        for a in [0,90,180,-37]:render('body'+str(a),a,0,446,892,732,1520)
    if 'parts' in arg:
        for a in [0,90,180,-46]:render('upper'+str(a),a,0,287,445,1090,924)
        for a in [0,90,180,-34]:render('lower'+str(a),a,2,610,542,732,1260)
