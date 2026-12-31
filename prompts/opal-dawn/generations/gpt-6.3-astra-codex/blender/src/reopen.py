"""Reopen the saved deliverables in factory Blender and make nondestructive audits."""
import argparse,json,sys
from pathlib import Path
import bpy
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
import audit
from atelier import *
from look import render,settings
from actions import activate
import night

p=argparse.ArgumentParser()
p.add_argument('asset',type=Path)
p.add_argument('--out',type=Path,default=here.parent/'checks')
p.add_argument('--views',default='')
p.add_argument('--samples',type=int,default=4)
p.add_argument('--scale',type=float,default=1.)
p.add_argument('--audit',action='store_true')
args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
file=args.asset.resolve()
out=args.out.resolve();out.mkdir(parents=True,exist_ok=True)
native=file.suffix=='.blend'
if native:
    bpy.ops.wm.open_mainfile(filepath=str(file))
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(file))
scene=bpy.context.scene
arm=audit.active_arm()
actor=audit.meshes()
skin=next(o for o in actor if 'seamless' in o.name)
def pose(prefix,frame=1):
    act=next(a for a in bpy.data.actions if a.name.startswith(prefix))
    activate(arm,act,int(round(act.frame_range[0]))+frame-1)

def healthcheck():
    path=out/('native.json' if native else 'gltf.json')
    info=audit.summary(path)
    assert info['skin_boundary_edges']==0 and info['continuous_skin_components']==1
    assert info['all_have_color'] and min(int(k) for k in info['weight_counts'])>=1
    assert max(int(k) for k in info['weight_counts'])<=4
    assert all(any(a.startswith(prefix) for a in info['actions']) for prefix in ('01','02','03'))
    assert not bpy.data.libraries
    assert all(im.source not in ('FILE','MOVIE','SEQUENCE') for im in bpy.data.images)
    info['active_action']=arm.animation_data.action.name if arm.animation_data and arm.animation_data.action else None
    info['external_files']=[p for p in bpy.utils.blend_paths(absolute=False) if p and not p.startswith('//')]
    if native:
        assert scene.render.filepath.startswith('//') and not info['external_files'],info['external_files']
        assert (scene.render.resolution_x,scene.render.resolution_y)==(1080,1920)
        assert scene.render.engine=='CYCLES' and scene.cycles.device=='CPU'
        assert scene.render.threads==2
        assert scene.camera and scene.camera.name.startswith('Opal Dawn')
        assert info['active_action'].startswith('02')
        assert all(bpy.data.worlds.get(name) for name in ('Dusk','Aurora • the Mirrormere'))
        info.update(camera=scene.camera.name,resolution=[1080,1920],output=scene.render.filepath)
    checks={}
    landmarks={}
    for prefix,f in [('02',1),('01',1),('01',23),('01',49),('01',97),('03',1)]:
        pose(prefix,f)
        label=prefix+'-'+str(f)
        collect={}
        for ob in actor:
            active=native or ob.name.startswith(('Opal ','Iridescent','Violet ','Petal ','Draped wrap','Remiges'))
            if not active: continue
            xyz=audit.coords(ob)
            assert np.isfinite(xyz).all()
            collect[ob.name]=[np.min(xyz,axis=0).round(6).tolist(),np.max(xyz,axis=0).round(6).tolist()]
        checks[label]=collect
        if native and label in ('02-1','01-23','01-49','03-1'):
            landmarks[label]={k:xyz.round(7).tolist() for k,xyz in [(o.name,audit.coords(o)[::181]) for o in actor]}
        if f in (23,49):
            blink=next(o for o in actor if o.name.startswith('Violet') and ' L ' in o.name)
            value=blink.data.shape_keys.key_blocks['Blink.L'].value
            assert (value>.99 if f==23 else value<.01)
    error=max(np.max(np.abs(np.array(v)-checks['01-97'][k])) for k,v in checks['01-1'].items())
    info['loop_bounds_max_delta_mm']=round(float(error)*1000,6)
    info['skin_bounds_m']={k:v[skin.name] for k,v in checks.items()}
    if native:
        assert error<.00002,error
        (out/'landmarks.json').write_text(json.dumps(landmarks,ensure_ascii=False),encoding='utf8')
    info['tested_actions']=list(checks)
    path.write_text(json.dumps(info,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('REOPENED',file.name,'LOOP',error,'DYNAMIC',info['skin_bounds_m'],flush=True)
if args.audit: healthcheck()
if not native and args.views:
    settings(scene,args.samples);scene.cycles.max_bounces=2
    scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.65,.57,.69,1.)
    lamp=bpy.data.lights.new('PBR studio key','SUN')
    lamp.energy=2.05;lamp.angle=.5
    ob=bpy.data.objects.new('PBR studio key',lamp)
    scene.collection.objects.link(ob)
    ob.rotation_euler=V((.53,-.70,.64)).to_track_quat('Z','Y').to_euler()
scene.cycles.samples=args.samples
scene.cycles.device='CPU'
stage=native and bpy.data.collections.get(night.NIGHT)
def backdrop(enable=False,reverse=False):
    if stage: night.show(scene,enable,reverse)
def shot(name,at,h,yaw=0,pitch=0,w=640,pix=760):
    render(scene,out,name,at,h,yaw,pitch,round(args.scale*w),round(args.scale*pix))
for group in filter(None,args.views.split(',')):
    backdrop()
    pose('02')
    if group=='portrait':
        backdrop(True)
        shot('Opal-Dawn',(17,0,1200),1440,0,0,810,1440)
        pose('03')
        backdrop(True,True)
        shot('Nightfall',(-8,0,1200),1460,179,0,810,1440)
    if group=='character':
        shot('Front',(17,0,1200),1440,0,0,594,1056)
        shot('Three-quarter',(0,0,1280),1310,32,0,770,900)
        shot('Back',(0,0,1183),1510,180,0,762,1160)
        shot('Wingspan',(0,0,1050),2200,0,0,1120,1012)
    if group=='sides':
        for name,yaw in [('Right',-90),('Left',90),('Back-quarter',146)]:
            shot(name,(0,70,1035),2200,yaw,0,790,1190)
        shot('Feet',(40,-72,87),420,22,19,700,475)
    if group=='face':
        head=arm.pose.bones['Head'].head*1000
        shot('Portrait-detail',head+V((-22,-60,67)),310,0,0,772,772)
        shot('Profile',head+V((-31,-30,74)),322,86,1,700,700)
        pose('03')
        shot('Nightfall-detail',(20,0,1641),409,178,0,748,748)
    if group=='dress':
        shot('Hem',(10,0,932),348,5,1,790,554)
        shot('Cowl',(83,0,1320),430,3,0,850,720)
        shot('Shoulder',(151,0,1388),292,41,12,670,599)
        shot('Wing',(530,280,1600),1080,0,0,864,864)
        shot('Crown',(0,0,1710),333,-27,26,674,542)
    if group in ('hands','reverse-hands','hands-clean'):
        if group=='reverse-hands': pose('03')
        reverse=group=='reverse-hands'
        hidden=[o for o in actor if o!=skin and 'Iridescent' not in o.name]
        if group=='hands-clean':
            for o in hidden: o.hide_render=True
        for s in ('L','R'):
            at=arm.pose.bones['Middle1.'+s].head*1000
            title=('Nightfall-' if reverse else ('Study-' if group=='hands-clean' else ''))+'Hand-'+s
            shot(title,at,258,180 if reverse else 0,0,678,678)
            if group=='hands-clean':
                shot('Palm-'+s,at,274,180 if s=='R' else 145,0,640,640)
        for o in hidden: o.hide_render=False
    if group=='expressions':
        for frame in [1,21,23,28,49,76]:
            pose('01',frame)
            at=arm.pose.bones['Head'].head*1000+V((-16,-46,57))
            shot('Expression-'+str(frame),at,260,0,0,460,460)
    if group=='loop':
        for f in (1,9,17,25,33,41,49,57,65,73,81,89,97):
            pose('01',f)
            shot('Loop-'+str(f),(17,0,1200),1440,0,0,360,640)
    if group=='pbr':
        shot('GLB-preview',(17,0,1200),1440,0,0,324,576)
print('CHECKED',file.name,flush=True)
