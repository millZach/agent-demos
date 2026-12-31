"""Remove local UI state from a Blender file, or check compressed file bytes after saving."""
from pathlib import Path
import sys

def prepare(bpy):
    """Clear File Browser locations, including stale bytes after the first null."""
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type!='FILE_BROWSER' or space.params is None: continue
                params=space.params
                params.directory=b'/'*max(64,len(params.directory))
                params.directory=b'//'
    for scene in bpy.data.scenes:
        if not scene.render.filepath.startswith('//'):
            scene.render.filepath='//renders/opal_'
    if bpy.data.libraries or any(p and not p.startswith('//') for p in bpy.utils.blend_paths(absolute=False)):
        raise ValueError('There is still a nonportable resource dependency.')

def check(files):
    import re
    from compression import zstd
    for file in files:
        f=Path(file)
        if f.is_dir():
            check(sorted(f.glob('*.png')))
            continue
        payload=f.read_bytes()
        if payload[:4]==bytes.fromhex('28b52ffd'): payload=zstd.decompress(payload)
        patterns=[rb'[A-Za-z]:[\\/][A-Za-z][A-Za-z _-]{1,30}[\\/]',rb'/(?:home|Users)/[^/\0]+/',rb'file:///']
        if any(re.search(pattern,payload) for pattern in patterns):
            raise ValueError(f'Local filesystem metadata detected in {f.name}.')
        print('Portable path scan passed for',f.name)

def clean(source,destination):
    import bpy
    a,b=Path(source).resolve(),Path(destination).resolve()
    if a==b: raise ValueError('Choose a separate destination file.')
    bpy.ops.wm.open_mainfile(filepath=str(a))
    prepare(bpy)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(b),compress=True)

if __name__=='__main__':
    if '--' in sys.argv:
        clean(*sys.argv[sys.argv.index('--')+1:])
    else:
        check(sys.argv[1:])
