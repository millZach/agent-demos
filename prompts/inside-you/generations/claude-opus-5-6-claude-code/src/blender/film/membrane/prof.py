"""blender -b --factory-startup -t 8 -P film/membrane/prof.py : seconds that moving the scene takes, without drawing"""
import sys, time; sys.path[:0] = ['/root/work/insideyou/film', '/root/work/insideyou/lead']; sys.argv = ['x']
import stage, bpy, scene_membrane as sc, cProfile, pstats; sys.modules['stage'] = stage; stage.start(); T = time.time(); sc.build(stage); print('build', time.time() - T)
for t in (11.0, 11.5, 12.0):
    T = time.time(); sc.at(stage, t); a = time.time() - T; T = time.time(); bpy.context.view_layer.update(); d = bpy.context.evaluated_depsgraph_get(); b = time.time() - T; T = time.time(); n = sum(1 for _ in d.object_instances); print('at', round(a, 2), 'graph', round(b, 2), 'count', n, round(time.time() - T, 2), flush=True)
p = cProfile.Profile(); p.enable(); sc.at(stage, 12.3); p.disable(); pstats.Stats(p).sort_stats('cumtime').print_stats(14)
