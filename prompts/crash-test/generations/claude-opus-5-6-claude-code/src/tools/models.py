"""processor only: blender -b --factory-startup -P tools/models.py [-- folder]   writes the film's own 3D models as files that open without these scripts:
crash-test.blend   everything before the crash: the car with engine, chassis and cabin, the dummy at the wheel, the hall, the lamps and the film camera, with the film's materials
car.glb            the car with the dummy, for any 3D viewer, with plain materials
dummy.glb          the dummy alone"""
import sys, os; os.environ['CUDA_VISIBLE_DEVICES'] = ''; own = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; FOLDER = os.path.abspath(own[0] if own else 'models'); os.makedirs(FOLDER, exist_ok=True)
sys.argv = ['blender', '--', '--at', '0', '--redo', '--res', '2560x1440', '--spp', '96', '--out', 'out/models']; exec(compile(open('/work/crash/src/film.py', encoding='utf-8').read().partition('from concurrent.futures import ThreadPoolExecutor')[0], 'film.py', 'exec'), globals())          # the same scene as in the film, up to the point where it starts to draw
mats.set_time(0); hall.pose(0, 60); whole.show(True); whole.pose(0); aim(0); sc.frame_set(0)
NAME = dict(CAR='Car', HALL='Crash hall', body='Body', mech='Engine and chassis', cabin='Cabin', dummy='Dummy'); own = {}
for c in list(bpy.data.collections):
    if c.name.split('.')[0] in NAME: own[c.name.split('.')[0]] = c; c.name = NAME[c.name.split('.')[0]]
sc.name = 'Crash Test'; sc.frame_start = sc.frame_end = 0; sc.render.filepath = '//'; co.name = 'Film camera'
for i in bpy.data.images:
    if i.source == 'FILE' and i.filepath: i.pack(); i.filepath = '//' + os.path.basename(i.filepath.replace('\\', '/'))
def size(p): return f'{os.path.getsize(p) / 1e6:.1f} MB'
M = [o for o in bpy.data.objects if o.type == 'MESH']; print(len(M), 'mesh objects,', sum(len(o.data.polygons) for o in M), 'faces,', len(bpy.data.materials), 'materials,', [(k, len(c.all_objects), sum(len(o.data.polygons) for o in c.all_objects if o.type == 'MESH')) for k, c in own.items()], flush=True)
p = f'{FOLDER}/crash-test.blend'
RAW = f'{FOLDER}/raw.blend'; bpy.ops.outliner.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=RAW, compress=False, copy=True)
fins = {o: str(o['fin']).split(',') for o in whole.objs}
whole.root.location = (0, 0, 0); [setattr(e, 'rotation_euler', (0, 0, 0)) for e in whole.wheels.values()]          # the .glb files stand at the origin, front bumper at x = 0
for o, f in fins.items():
    for sl, k in zip(o.material_slots, f): sl.material = mat(k)
def glb(p, objs):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.hide_set(False); o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', use_selection=True, export_apply=True, export_animations=False, export_extras=False, export_attributes=False, export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=7, export_draco_position_quantization=15, export_draco_normal_quantization=10); print(p, size(p), flush=True)
glb(f'{FOLDER}/car.glb', whole.objs); glb(f'{FOLDER}/dummy.glb', [o for o in own['dummy'].all_objects if o.type == 'MESH'])
import re; b = open(RAW, 'rb').read(); own = '|'.join(re.escape(k) for k in {ROOT.strip('/'), os.path.realpath(ROOT).strip('/'), os.path.expanduser('~')}); b, n = re.subn(f'[ -~]*(?:{own})[ -~]*'.encode(), lambda m: bytes(len(m[0])), b); open(RAW, 'wb').write(b)          # Blender remembers from which file on which machine every part once came: those paths are blanked
bpy.ops.wm.open_mainfile(filepath=RAW); bpy.ops.wm.save_as_mainfile(filepath=p, compress=True, copy=True); os.remove(RAW); print(n, 'old paths blanked;', p, size(p), flush=True)
