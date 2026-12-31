"""Rebuild Opal Dawn with Blender in background mode. See README for usage."""
import argparse,sys,os
from pathlib import Path
import bpy
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
p=argparse.ArgumentParser()
p.add_argument('--hands',type=Path,default=here/'hands')
p.add_argument('--out',type=Path,default=here.parent/'output')
p.add_argument('--samples',type=int,default=3)
p.add_argument('--step',choices=('skin','dress','hair','all'),default='all')
p.add_argument('--proof',default='')
p.add_argument('--save',action='store_true')
p.add_argument('--glb',action='store_true')
p.add_argument('--rest',action='store_true')
p.add_argument('--gallery',action='store_true')
p.add_argument('--motions',action='store_true')
ops=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
out=ops.out.resolve();out.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(ops.hands.resolve()))
import hands
from atelier import *
from anatomy import anatomy
from portrait import face_model
from look import *
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
settings(scene,ops.samples)
skin,hand_data=anatomy(hands,face_model)
if ops.step!='skin':
    from couture import couture
    couture()
if ops.step in ('hair','all'):
    from tresses import tresses
    tresses()
if ops.step=='all':
    from plumage import wings
    wings()
rig=build_rig(hands)
if not ops.rest:
    from performance import dance
    dance(rig,hands)
if ops.motions:
    from actions import make_actions,activate
    sway,portrait,reverse=make_actions(rig)
scene.frame_set(1)
bpy.context.view_layer.update()
print('Geometry',len(objects),'meshes',sum(len(ob.data.vertices) for ob in objects),'vertices',sum(len(f.vertices)-2 for ob in objects for f in ob.data.polygons),'triangles',flush=True)
if ops.gallery:
    import night
    night.prepare(scene)
for study in ops.proof.split(','):
    if study=='shapes':
        if ops.motions:
            from actions import reset
            reset(rig)
        for i,v in enumerate((0.,.5,1.)):
            for ob in objects:
                if not ob.data.shape_keys: continue
                for key in ob.data.shape_keys.key_blocks[1:]:
                    if ops.motions: rig[key.name]=v
                    else: key.value=v
            rig.update_tag()
            bpy.context.view_layer.update()
            render(scene,out,'expression'+str(i),(0,0,1620),203,0,0,500,500)
        if ops.motions: activate(rig,sway,1)
    if study=='loop':
        for f in (1,17,33,49,65,81,97):
            activate(rig,sway,f)
            render(scene,out,'sway'+str(f),(17,0,1200),1440,0,0,360,640)
        activate(rig,sway,1)
    if study=='still':
        activate(rig,portrait)
    if study=='probe':
        import audit
        audit.probe()
        audit.summary(out/'topology.json')
    if study=='face': render(scene,out,'face',(0,-20,1648),254,0,0,620,620)
    if study=='quarter': render(scene,out,'quarter',(0,-20,1648),254,38,0,620,620)
    if study=='profile': render(scene,out,'profile',(0,-20,1648),254,86,0,620,620)
    if study=='bust': render(scene,out,'bust',(0,0,1470),707,0,0,650,720)
    if study=='mid': render(scene,out,'mid',(0,0,1293),1170,0,0,720,780)
    if study=='rear': render(scene,out,'rear',(0,0,1293),1170,180,0,720,780)
    if study=='side': render(scene,out,'side',(0,0,1293),1170,90,0,720,780)
    if study=='body': render(scene,out,'body',(0,0,923),1910,0,0,550,900)
    if study=='gesture':
        for suffix in ('R','L'):
            p=rig.pose.bones['Middle1.'+suffix].head*1000
            render(scene,out,'gesture'+suffix,p,260,0,0,600,600)
            render(scene,out,'underside'+suffix,p,280,180,0,600,600)
    if study=='celestial':
        night.show(scene,True)
        render(scene,out,'celestial',(17,0,1200),1440,0,0,720,1280)
        night.show(scene,False)
    if study=='over':
        from performance import Pose,reverse_pose,arabesque
        if ops.motions: activate(rig,reverse)
        else: reverse_pose(Pose(rig))
        render(scene,out,'over',(-8,0,1200),1448,181,0,675,1200)
        if ops.gallery: night.show(scene,True,True)
        render(scene,out,'over2',(-8,0,1200),1460,179,0,675,1200)
        if ops.gallery: night.show(scene,False)
        render(scene,out,'overFace',(21,0,1640),390,178,0,650,650)
        if ops.motions: activate(rig,sway)
        else: arabesque(Pose(rig),0)
        bpy.context.view_layer.update()
    if study=='span': render(scene,out,'span',(0,0,1050),2240,0,0,1130,1010)
    if study=='arc': render(scene,out,'arc',(515,285,1570),1160,0,0,940,940)
    if study=='backspin': render(scene,out,'backspin',(0,80,1212),1380,199,0,640,1010)
    if study=='portrait': render(scene,out,'portrait',(17,0,1200),1418,0,0,675,1200)
    if study=='beauty': render(scene,out,'beauty',(15,23,1645),358,0,0,720,720)
    if study=='lame': render(scene,out,'lame',(43,0,1340),398,0,0,740,610)
    if study=='classic': render(scene,out,'classic',(0,0,1218),1360,0,0,630,1020)
    if study=='turn': render(scene,out,'turn',(0,0,1280),1190,32,0,720,809)
    if study=='testhand':
        for h,side in enumerate(['R','L']):
            p=hand_data[side]['bones']['Middle1']
            d=V(p[0])*1000
            render(scene,out,'hand'+side,d,262,0,0,650,650)
            render(scene,out,'palm'+side,d,262,180,0,650,650)
    if study=='elbows':
        for suffix in ('R','L'):
            p=rig.pose.bones['Forearm.'+suffix].head*1000
            render(scene,out,'elbow'+suffix,p,300,0 if suffix=='R' else 128,0,540,540)
    if study=='strap': render(scene,out,'strap',(130,0,1415),260,21,30,620,620)
    if study=='hem': render(scene,out,'hem',(0,0,935),358,4,2,740,530)
    if study=='feet': render(scene,out,'feet',(0,-68,87),300,26,16,640,480)
if ops.gallery: night.show(scene,True)
camera(scene,'Opal Dawn   /   9×16',(17,0,1200),1440,0,0,1080,1920)
if ops.save:
    from package_model import setup
    setup(scene,rig,ops.motions,ops.gallery)
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'Opal-Dawn.blend'),compress=True)
if ops.glb:
    from package_model import glb
    glb(out/'Opal-Dawn.glb',rig,ops.motions)
