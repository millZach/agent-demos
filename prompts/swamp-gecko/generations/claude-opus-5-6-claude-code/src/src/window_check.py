"""opens final/gecko.blend in a real window, plays to a frame, saves a screenshot, quits"""
import bpy
bpy.ops.wm.open_mainfile(filepath='/path/to/gecko/final/gecko.blend', load_ui=True)
def go():
    try:
        s = bpy.context.scene; s.frame_set(9); print('BLEND action', bpy.data.objects['GeckoRig'].animation_data.action.name, 'range', s.frame_start, s.frame_end, 'packed', [bool(i.packed_file) for i in bpy.data.images if i.source == 'FILE'], 'modifiers', [m.type for m in bpy.data.objects['Gecko'].modifiers], 'tris', sum(len(p.vertices) - 2 for p in bpy.data.objects['Gecko'].data.polygons), 'collections', [c.name for c in bpy.data.collections])
        w = bpy.context.window_manager.windows[0]
        def snap():
            import subprocess; subprocess.run(['import', '-window', 'root', '/path/to/gecko/work/window.png'])
            bpy.ops.wm.quit_blender()
        bpy.app.timers.register(snap, first_interval=6)
    except Exception as e: print('ERR', e); bpy.ops.wm.quit_blender()
bpy.app.timers.register(go, first_interval=2, persistent=True)
