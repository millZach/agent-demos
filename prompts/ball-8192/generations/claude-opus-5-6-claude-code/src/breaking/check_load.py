"""loads the broken pieces the way the film does: with the built machine; checks names, origins, attributes, closed meshes, arm key"""
import bpy, sys, os, json, time, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE, os.path.join(os.path.dirname(HERE), 'machine')]
import machine, broken, geo
t = time.time(); O = machine.build(); a = time.time() - t; t = time.time(); B = broken.build_broken(machine_objs=O, wheels=(.4, 0, .9, .6)); print('machine %.1f s, broken %.1f s' % (a, time.time() - t), 'points', sum(len(o.data.vertices) for o in B.values()))
S = {p['name']: p for p in json.load(open(os.path.join(HERE, 'shapes.json')))['pieces']}; print('missing', set(S) - set(B), 'extra', sorted(set(B) - set(S))); print('machine still whole', len(O), 'all hidden', all(o.hide_render for o in B.values()))
worst = {}; holes = {}
for n, o in B.items():
    me = o.data; v = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
    if not np.isfinite(v).all(): print('BAD numbers in', n)
    if 'rest' not in me.attributes and n[:2] != 'GC': print('no rest', n)
    e = np.empty(len(me.loops), np.int32); me.loops.foreach_get('edge_index', e); c = np.bincount(e, minlength=len(me.edges)); k = int((c != 2).sum()); holes[n[:1]] = holes.get(n[:1], 0) + k
    if n in S:
        r = np.empty(len(v) * 3, np.float32); me.attributes['rest'].data.foreach_get('vector', r); 
        if n[0] not in 'PC': worst[n[0]] = max(worst.get(n[0], 0), float(np.abs(v + S[n]['com'] - r.reshape(-1, 3)).max()))
print('origin error m', {k: round(x, 8) for k, x in worst.items()}); print('open or doubled edges per kind', holes); print('arm', [k.name for k in B['ARM'].data.shape_keys.key_blocks], len(B['ARM'].data.vertices)); import resource; print('MEM GB %.2f' % (resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6))
