"""All ground and rock of the island. The work is in terrain_rock (living rock), terrain_stone (built stone) and terrain_ground (turf and paddies); terrain_map says where everything lies."""
import time, bpy
import terrain_rock, terrain_stone, terrain_ground
def free(W):
    """Give back the working arrays: the render only needs the meshes. Blender's allocator (TBB) keeps freed memory until it is told to hand it back."""
    import gc, ctypes, terrain_map
    W._rim = W._islets = None; terrain_map._M = None; gc.collect()
    try: ctypes.CDLL('libtbbmalloc.so.2').scalable_allocation_command(0, None)
    except (OSError, AttributeError): pass
def build(W):
    for m in (terrain_ground, terrain_rock, terrain_stone): t = time.time(); m.build(W); print(f'  {m.__name__} {time.time() - t:.1f}s', flush=True)
    terrain_ground.fringe(W); free(W)
    big = sorted(((len(m.polygons), m.name) for m in bpy.data.meshes if m.name.startswith('terrain')), reverse=True)[:14]; print('  faces, thousands:', ', '.join(f'{n[8:]} {c // 1000}' for c, n in big), '| all', sum(c for c, _ in big) // 1000, flush=True)
