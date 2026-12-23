import bpy, sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE), HERE, os.path.join(os.path.dirname(HERE), 'machine')]
import machine, crack, geo
O = machine.build(); c = crack.build_crack(O['M_lid']); crack.key_run(c, 36.8); K = O['M_lid'].data.shape_keys.key_blocks['bow']
def z(o): e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); v = np.empty(len(e.data.vertices) * 3, np.float32); e.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)
bpy.context.scene.frame_set(2300); K.value = 0; bpy.context.view_layer.update(); a = z(c).copy(); K.value = .004; bpy.context.view_layer.update(); b = z(c); r = np.hypot(a[:, 0], a[:, 1]); print('bow followed, largest error mm %.5f' % (1e3 * np.abs(b[:, 2] - a[:, 2] - .004 * machine.bow_shape(r)).max()), 'z range mm', a[:, 2].min() * 1e3, a[:, 2].max() * 1e3)
for f in (2207, 2208, 2210, 2212, 2250, 2255, 2258, 2300, 2305, 2310, 2400): bpy.context.scene.frame_set(f); print(f, 'hidden' if c.hide_render else 'shown', round(c['front'], 3), end=' | ')
