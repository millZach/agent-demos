import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy; from lib_bl import *
W = '/path/to/gecko/work/'; reset(); ob, d = mesh_from_npz(W + 'mesh.npz'); set_uv(ob, W + 'uv.npz')
ob.data.materials.append(gecko_material(W + 'gecko_basecolor.png', W + 'gecko_normal.png', W + 'gecko_orm.png')); g = studio(); cam = new_cam(); a = sys.argv[sys.argv.index('--') + 1:]
cycles(int(a[1]) if len(a) > 1 else 24, (800, 640) if len(a) > 2 else (640, 520)); ps = []
for v in a[0].split(','):
    g.hide_render = v == 'belly'; cam_look(cam, *VIEWS[v]); f = f'{W}t_{v}.png'; shot(f); ps.append(f)
montage(ps, W + 'tex_look.png', 3 if len(ps) > 4 else 2)
