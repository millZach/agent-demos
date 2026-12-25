"""still 2: the top of the tree at a given age -> green_tip.blend, and a look at it.  -- age=350 view=tip|top save=1"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from green_bpy import *
import film
from green_hero import Hero


def parts(detail_spray=2, n=8, leaf='sequoia', full=84, cords=None):
    """the reusable foliage pieces as hidden collections. leaf seqold with full=0: boughs of hanging cords (green_mesh.cord_bough)"""
    M = leaf_mat(leaf); s, b, k = coll('green_u_spray', hide=True), coll('green_u_bough', hide=True), coll('green_u_cone', hide=True)
    if not s.objects:
        for j in range(n): obj(f'green_spray_{j}', mesh(f'green_spray_{j}', G.sequoia_spray(j + 1, detail=detail_spray), M), s)
        l = [G.sequoia_spray(j + 21, detail=1 if detail_spray == 2 else .5) for j in range(5)]
        for j in range(n): obj(f'green_bough_{j}', mesh(f'green_bough_{j}', G.cord_bough(j + 1, **(cords or G.CORDS)) if leaf == 'seqold' and full == 0 else G.sequoia_bough(j + 1, l, n=full), M), b)
        for j in range(3): obj(f'green_cone_{j}', mesh(f'green_cone_{j}', G.sequoia_cone(j), M), k)
    return s, b, k


def build(hero, age, C, near=9., z0=0., tag='', **k):
    U = parts(); st = hero.state(age, near=near, **k); obj('green_wood' + tag, mesh('green_wood' + tag, G.join(st['wood']), wood_mat(), True), C); s, uv = hero.stem(age, z0)
    try: bm = bark_mat('young', 'japanese_cedar_bark', (.95, .72, .60), 1.05, .95)
    except Exception as e: print('no bark', e); bm = wood_mat()
    obj('green_stem' + tag, mesh('green_stem' + tag, s, bm, True, uv), C); obj('green_leader' + tag, mesh('green_leader' + tag, hero.leader(age), leaf_mat('sequoia')), C)
    if 'spray' in st: q = st['spray']; instancer('green_sprays' + tag, C, U[0], q['pos'], quat(rot_to(q['dir'], q['spin'])), q['scl'], q['idx'], q['tint'], q['brown'])
    if 'bough' in st: q = st['bough']; instancer('green_boughs' + tag, C, U[1], q['pos'], quat(q['R']), q['scl'], q['idx'], q['tint'])
    if 'cone' in st: q = st['cone']; instancer('green_cones' + tag, C, U[2], q['pos'], quat(q['R']), q['scl'], q['idx'], brown=q['brown'])
    print({k: len(v['pos']) for k, v in st.items() if isinstance(v, dict)}, 'H', st['H'], flush=True); return st


from green_mesh import quat, rot_to
if __name__ == '__main__':
    A = argv(); age = film.age(film.year(10.)) if A.get('age') == 'still' else float(A.get('age', 350)); clean(); C = coll('green_tip'); h = Hero(); st = build(h, age, C, near=float(A.get('near', 9)), z0=0.); H = st['H']
    if A.get('save'): bpy.context.preferences.filepaths.save_version = 0; bpy.ops.wm.save_as_mainfile(filepath='/root/work/holdstill/share/green_tip.blend', compress=True)
    if A.get('view') == 'none': raise SystemExit
    test_light(el=float(A.get('el', 35)), az=float(A.get('az', 60)), sun=.6, strength=.14); v = A.get('view', 'tip')
    if v == 'tip': cam((0, -7.5, H + .1), (0, 0, H - 1.1), 50)
    elif v == 'top': cam((0, -26, H - 2), (0, 0, H - 9), 50)
    elif v == 'all': cam((0, -1.25 * H, H * .5), (0, 0, H * .5), 50)
    draw(f"out/{v}_{int(age)}.jpg", int(A.get('w', 1920)), int(A.get('h', 1080)), int(A.get('spp', 128)))
