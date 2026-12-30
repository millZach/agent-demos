import bpy
s=bpy.context.scene
print(s.render.engine,dir(s.eevee))
s.render.engine="CYCLES"
s.cycles.samples=1;s.cycles.use_denoising=False
s.render.resolution_x,s.render.resolution_y=768,768
s.render.filepath='views/test.png'
bpy.ops.render.render(write_still=True)
