import bpy,os,sys,traceback
base=os.path.dirname(os.path.abspath(__file__))
os.chdir(base)
args=sys.argv[sys.argv.index('--')+1:]
folder=args[0] if args else 'final'
def inspect():
 try:
  screen=bpy.context.window.screen
  area=next(a for a in screen.areas if a.type=='VIEW_3D')
  region=next(r for r in area.regions if r.type=='WINDOW')
  sc=bpy.context.scene
  with bpy.context.temp_override(window=bpy.context.window,area=area,region=region):
   bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP',iterations=3)
   print('OPEN',sc.name,sc.frame_current,area.spaces.active.shading.color_type)
   sc.render.filepath=os.path.join(base,'checks/solid_'+folder+'.png')
   sc.render.resolution_x=region.width
   sc.render.resolution_y=region.height
   bpy.ops.render.opengl(write_still=True,view_context=True)
   from PIL import ImageGrab
   ImageGrab.grab(xdisplay=os.environ['DISPLAY']).save(os.path.join(base,'checks/window_'+folder+'.png'))
 except:traceback.print_exc()
 bpy.ops.wm.quit_blender()
 return None
bpy.ops.wm.open_mainfile(filepath=os.path.join(base,folder,'gecko.blend'))
bpy.context.preferences.filepaths.temporary_directory=base+'/work/tmp/'
bpy.context.preferences.edit.use_global_undo=False
bpy.app.timers.register(inspect,first_interval=3.)
