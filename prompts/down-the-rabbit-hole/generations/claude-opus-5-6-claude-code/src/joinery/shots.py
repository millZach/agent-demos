"""shots.py blend name[,name..] [WxH] [spp]   close looks, several in one run. lamp near the viewer like the film"""
import bpy,sys,os,time
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; bl=a[0]; names=a[1].split(','); W,H=map(int,(a[2] if len(a)>2 else '1200x800').split('x')); spp=int(a[3]) if len(a)>3 else 40
S={ # pieces with x offsets, camera, target, lens, [day]
'cupb':([('pan_cupboard_b',0)],(.05,-1.5,.75),(.05,-.1,.52),30),
'cupa':([('pan_cupboard_a',0)],(-.35,-1.0,.85),(.02,-.25,.62),32),
'cupa2':([('pan_cupboard_a',0)],(-.12,-.72,.55),(.02,-.3,.5),50),
'shelfab':([('pan_shelf_a',-.62),('pan_shelf_b',.60)],(0,-1.7,.75),(0,0,.5),24),
'shelfa':([('pan_shelf_a',0)],(-.1,-.85,1.12),(.15,-.1,.75),30),
'dres':([('pan_dresser',0)],(-.3,-1.1,.85),(-.1,-.1,.7),28),
'drw':([('pan_drawers',0)],(.12,-.75,.42),(.08,-.22,.32),35),
'safe':([('pan_safe',-.45),('pan_shelf_c',.45)],(-.5,-1.4,.7),(0,-.1,.5),30),
'peg':([('pan_pegrail',0)],(-.25,-.6,.16),(-.1,-.03,.05),35),
'baya':([('lib_bay_a',0)],(-.15,-1.2,1.75),(.05,-.1,1.6),26),
'bayb':([('lib_bay_b',0)],(.1,-1.25,.9),(.05,-.2,.75),24),
'bayc':([('lib_bay_c',0)],(.2,-1.0,2.0),(-.1,-.2,2.0),28),
'glz':([('lib_glazed',0)],(-.3,-1.2,1.5),(0,-.2,1.35),26),
'arch':([('lib_arch',0)],(.1,-1.3,1.75),(0,-.1,1.65),24),
'map':([('lib_drawers',0)],(-.3,-1.0,.95),(-.05,-.3,.55),28),
'ladr':([('lib_ladder',0),('lib_rail',.9)],(.35,-1.1,.9),(.35,0,.5),26),
'pana':([('oak_panel_a',0)],(-.1,-.95,.75),(0,0,.70),28),
'panb':([('oak_panel_b',0)],(.15,-.95,.75),(0,0,.65),28),
'nich':([('oak_niche',0)],(.15,-1.35,1.6),(0,-.1,1.6),22),
'aum':([('oak_aumbry',0)],(-.25,-1.05,.7),(0,-.25,.52),28),
'ladt':([('lib_ladder',0)],(.45,-1.0,2.45),(0,0,2.3),26),
'plin':([('lib_bay_a',-.56),('lib_arch',.50)],(-.05,-1.3,.75),(0,-.2,.30),26),
'under':([('lib_bay_a',-.6),('oak_shelf',.6)],(0,-1.2,.05),(0,-.1,.6),20),
'top':([('pan_cupboard_a',-.95),('lib_drawers',.1),('oak_aumbry',1.2)],(0,-1.5,1.75),(.1,-.1,.85),24),
'ring':([('lib_ringedge',-.30),('lib_ringedge',0),('lib_ringedge',.30)],(-.25,-.75,-.28),(0,-.12,.02),35),
'far1':([('lib_glazed',-1.13),('lib_bay_b',.04),('lib_bay_a',1.24)],(.1,-2.5,2.9),(.0,-.2,1.0),28),
'far2':([('oak_panel_a',-.51),('oak_panel_b',.51),('oak_niche',1.4)],(.1,-1.9,1.7),(.25,0,.75),26),
'low':([('lib_bay_b',-.62),('lib_glazed',.56)],(.0,-1.35,.95),(.0,-.3,.45),24),
'corb':([('oak_shelf',-.35),('oak_bracket',.42)],(.12,-.95,.14),(.12,-.1,.2),30),
}
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
sc=bpy.context.scene; need={'JNR_'+p for n in names for p,_ in S[n][0]}
with bpy.data.libraries.load(os.path.abspath(bl)) as (s,d): d.collections=[x for x in s.collections if x in need]
C={c.name:c for c in d.collections}
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.02,.02,.022,1)
sc.render.engine='CYCLES'; cy=sc.cycles; g=bool(os.environ.get('CUDA_VISIBLE_DEVICES'))
if g:
    p=bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type='OPTIX'; p.get_devices()
    for v in p.devices: v.use=v.type=='OPTIX'
    cy.device='GPU'
cy.samples=spp; cy.adaptive_threshold=.03; cy.use_denoising=True; cy.denoiser='OPENIMAGEDENOISE'; cy.denoising_use_gpu=g; cy.max_bounces=6; cy.diffuse_bounces=3; cy.sample_clamp_indirect=4; cy.transparent_max_bounces=12
sc.view_settings.view_transform='AgX'; sc.render.resolution_x=W; sc.render.resolution_y=H
wm=bpy.data.materials.new('wall'); wm.use_nodes=True; wm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.03,.022,.016,1); wm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.95
bpy.ops.mesh.primitive_plane_add(size=9,location=(0,.03,1),rotation=(1.5707963,0,0)); bpy.context.object.data.materials.append(wm)
for n in names:
    t0=time.time(); ps,c,t,lens=S[n][:4]; c=Vector(c); t=Vector(t); tmp=[]
    def add(name,data): o=bpy.data.objects.new(name,data); sc.collection.objects.link(o); tmp.append(o); return o
    for q,x in ps: e=add('i',None); e.instance_type='COLLECTION'; e.instance_collection=C['JNR_'+q]; e.location=(x,0,0)
    cam=bpy.data.cameras.new('c'); co=add('c',cam); sc.camera=co; cam.lens=lens; co.location=c; co.rotation_euler=(t-c).to_track_quat('-Z','Y').to_euler(); cam.clip_start=.01; L=(c-t).length; cam.dof.use_dof=True; cam.dof.focus_distance=L; cam.dof.aperture_fstop=11
    def li(p,s,e,cl):
        l=bpy.data.lights.new('l','AREA'); l.size=s; l.energy=e; l.color=cl; o=add('l',l); o.location=p; o.rotation_euler=(t-o.location).to_track_quat('-Z','Y').to_euler()
    k=L*L; li(t+Vector((-.75,-.75,.45))*L,.10*L,20*k,(1,.62,.30)); li(t+Vector((.9,-.7,.5))*L,.2*L,9*k,(1,.66,.36)); li(t+Vector((.1,-1.3,.9))*L,.9*L,5*k,(.8,.88,1))
    sc.render.filepath='/root/work/alice/out/joinery/s_%s.png'%n; bpy.ops.render.render(write_still=True); print('SHOT',n,round(time.time()-t0,1),flush=True)
    for o in tmp: bpy.data.objects.remove(o)
