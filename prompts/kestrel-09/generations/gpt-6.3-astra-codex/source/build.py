from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import kit
kit.clean()
from kit import *
from hull import *
from render_final import *
palette()
mat('patina','89847C',.25,.438)
mat('run','78BAFF',.1,.22,24)
gpu(scene)
from shading import *
surf(list(materials)[:10]+["white","bone","patina"],.09)
globe_setup()
from interior import *
from hangar import *
cabin_mats()
from refine import window_glass
window_glass()
from motion import *
args=sys.argv[sys.argv.index('--')+1:]
r=args[0];mode=args[1]
sets=list(map(int,args[2])) if len(args)>2 else [1,3,4,5,6]
tst=root/'tests'/r;tst.mkdir(exist_ok=True)
refs=build(sets)
print('BUILT',len(bpy.data.objects),sum(len(o.polygons) for o in bpy.data.meshes),'free',checkmem(),flush=True)
if 'save' in mode:
    quality(scene)
    prepare(scene,1)
    bpy.ops.file.pack_all()
    unbound=[im.name for im in bpy.data.images if im.source=='FILE' and im.filepath and not im.packed_file]
    print("PACKED / external references",unbound, "linked libraries",list(bpy.data.libraries),flush=True)
    assert not unbound and not bpy.data.libraries
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'final.blend'),compress=True)
if 'pair' in mode:
    bound=[(m,m.camera) for m in scene.timeline_markers]
    for k,f in [(1,1),(3,360),(4,411),(5,487),(6,632)]:
        if k not in sets:continue
        prepare(scene,f)
        for m,ob in bound:m.camera=None
        scene.camera=refs[k]
        quality(scene,*( (1672,941) if k==1 else (1122,1402) if r in ('r3','r4') else (544,680)),64 if r in ('r3','r4') else 18)
        scene.render.use_motion_blur=False
        render(scene,tst/f'match-{k}.png')
        for m,ob in bound:m.camera=ob
if 'test' in mode or 'hero' in mode:
    for f in map(int,args[3:]):
        prepare(scene,f)
        quality(scene,*((1080,1350,56) if 'hero' in mode else (544,680,19)))
        if 'hero' in mode:scene.cycles.adaptive_threshold=.026
        render(scene,tst/f'f{f:03}.png')
if 'poses' in mode:
    for f in [1,69,120,121,149,181,211,240,241,270,298,326,340,360,361,391,419,445,480,481,514,549,577,600,601,636,687,719,750,751,810,858,900]:
        if shot(f) not in sets:continue
        prepare(scene,f)
        quality(scene,*( (448,560,14) if r in ('r3','r4') else (304,380,8)))
        render(scene,tst/f'f{f:03}.png')
