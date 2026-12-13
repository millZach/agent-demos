"""Attach the soundtrack and self-contained Python sources to a built .blend.
Use blender -b path/to/final.blend -P pack.py -- path/to/score.wav path/to/packed.blend
"""
from pathlib import Path
import bpy, sys
here=Path(__file__).resolve().parent
audio,target=[Path(x).resolve() for x in sys.argv[sys.argv.index('--')+1:]]
sc=bpy.context.scene
editor=sc.sequence_editor_create()
if not len(editor.strips):
    strip=editor.strips.new_sound('Prism • master  |  48 kHz',str(audio),channel=1,frame_start=0)
else:
    strip=editor.strips[0]
assert strip.frame_start==0 and strip.frame_final_duration==2400,(strip.frame_start,strip.frame_final_duration)
sc.render.use_sequencer=False
sc.use_audio=True
sc.render.filepath='//frames/'
for filename in ('render_final.py','performance.py','score.py','finish.py','pack.py'):
    text=bpy.data.texts.get(filename) or bpy.data.texts.new(filename)
    text.clear()
    text.write((here/filename).read_text(encoding='utf-8-sig'))
bpy.ops.file.pack_all()
assert strip.sound.packed_file and strip.sound.packed_file.size==audio.stat().st_size
bpy.ops.file.make_paths_relative()
sc.frame_set(0)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            view=area.spaces.active
            view.region_3d.view_perspective='CAMERA'
            view.region_3d.view_camera_zoom=1.
            view.overlay.show_overlays=False
            view.shading.color_type='MATERIAL'
            view.shading.show_cavity=True
            view.shading.cavity_type='BOTH'
            view.clip_end=250.
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True,relative_remap=True)
print('PACKED:',strip.sound.packed_file.size,'bytes. Active camera:',sc.camera.name)
