"""close look: shot.py blend out.png collection cx cy cz tx ty tz lens WxH spp [day]   camera at c looking at t, lamp near the viewer"""
import bpy,sys,os,math
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]
bl,out,col=a[:3]; c=Vector(map(float,a[3:6])); t=Vector(map(float,a[6:9])); lens=float(a[9]); W,H=map(int,a[10].split('x')); spp=int(a[11]); day='day' in a
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc=bpy.context.scene
with bpy.data.libraries.load(os.path.abspath(bl)) as (s,d): d.collections=[x for x in s.collections if x in col.split(',')]
x=0
for q in d.collections:
    e=bpy.data.objects.new('i',None); e.instance_type='COLLECTION'; e.instance_collection=q; e.location=(x,0,0); sc.collection.objects.link(e); x+=1.15
cam=bpy.data.cameras.new('c'); co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co; cam.lens=lens; co.location=c; co.rotation_euler=(t-c).to_track_quat('-Z','Y').to_euler(); cam.clip_start=.01
L=(c-t).length; cam.dof.use_dof=True; cam.dof.focus_distance=L; cam.dof.aperture_fstop=8
def li(p,s,e,cl):
    l=bpy.data.lights.new('l','AREA'); l.size=s; l.energy=e; l.color=cl; o=bpy.data.objects.new('l',l); o.location=p; o.rotation_euler=(t-o.location).to_track_quat('-Z','Y').to_euler(); sc.collection.objects.link(o)
k=L*L
if day: li(t+Vector((-.8,-1,.9))*L,.9*L,60*k,(1,.97,.93)); li(t+Vector((1,-.7,.1))*L,.9*L,14*k,(.85,.92,1))
else: li(t+Vector((-.7,-.7,.55))*L,.12*L,34*k,(1,.62,.30)); li(t+Vector((.9,-.5,.7))*L,.3*L,9*k,(1,.66,.36)); li(t+Vector((0,-1.2,-.5))*L,.9*L,4*k,(.75,.85,1))
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.02,.02,.022,1)
sc.render.engine='CYCLES'; cy=sc.cycles; g=bool(os.environ.get('CUDA_VISIBLE_DEVICES'))
if g:
    p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='OPTIX'; p.get_devices()
    for v in p.devices: v.use=v.type=='OPTIX'
    cy.device='GPU'
cy.samples=spp; cy.adaptive_threshold=.03; cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.denoising_use_gpu=g; cy.max_bounces=6; cy.diffuse_bounces=3; cy.sample_clamp_indirect=4
sc.view_settings.view_transform='AgX'; sc.render.resolution_x=W; sc.render.resolution_y=H; sc.render.filepath=os.path.abspath(out); bpy.ops.render.render(write_still=True)
