p='save.py'
s=open(p).read().replace("    bpy.ops.file.pack_all()",'''    exec(compile(open("display.py").read(),"display.py","exec"))
    bpy.ops.file.pack_all()''').replace("if 'stress' not in args or 'merged' in args:",'''    sc.camera=None
    for obj in list(preview_collection.objects):bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.collections.remove(preview_collection)
if 'stress' not in args or 'merged' in args:''')
open(p,'w').write(s)
p='verify.py';s=open(p).read().replace("print('PASS native')",'''print('PASS native')
if sc.camera is not None:
    arm.animation_data.action=bpy.data.actions['Walk']
    arm.animation_data.action_slot=bpy.data.actions['Walk'].slots[0]
    sc.frame_set(1)
    from studio import studio
    sc.render.filepath=os.path.abspath('checks/beauty.png')
    sc.render.resolution_percentage=70
    sc.cycles.samples=6
    sc.cycles.device='CPU'
    bpy.ops.render.render(write_still=True)''')
open(p,'w').write(s)
p='batch.py';s=open(p).read().replace("if 'render' in args or 'contact' in args:",'''if 'native' in args:
    run('inspect_glb.py',[asset,'even','render','body','body:90','body:180'])
    os.makedirs('checks/even',exist_ok=True)
    for n in ('body','body_90','body_180'):os.replace('checks/'+n+'.png','checks/even/'+n+'.png')
if 'render' in args or 'contact' in args:''');open(p,'w').write(s)
p='lab.py';s=open(p).read().replace("import numpy as np","import os,numpy as np").replace("Image.open('checks/'+view+'.png')","Image.open(os.getenv('SAMPLES_DIR','checks/')+view+'.png')");open(p,'w').write(s)
p='collect';s=open(p).read().replace('python glbinfo.py','python glbinfo.py\nSAMPLES_DIR=checks/even/ python lab.py | tee checks/colour.txt');open(p,'w').write(s)
