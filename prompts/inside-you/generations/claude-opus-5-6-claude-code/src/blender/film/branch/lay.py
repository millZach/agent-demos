"""how long laying out a picture takes, function by function (no card): blender -b --factory-startup -t 8 -P lay.py -- <s,s,..>"""
import sys, time; T = [float(x) for x in sys.argv[-1].split(',')]; sys.path[:0] = ['/root/work/insideyou/film', '/root/work/insideyou/lead']; sys.argv = ['x']; import stage, path, cProfile, pstats, bpy; sys.modules['stage'] = stage
stage.start(); import scene_branch as sc; a = time.time(); sc.build(stage); print('BUILD %.1f' % (time.time() - a)); pr = cProfile.Profile()
for t in T:
    a = time.time(); bpy.context.scene.frame_set(round(t * 24)); b = time.time(); pr.enable(); sc.at(stage, t); pr.disable(); c = time.time(); stage.light(t); print('t %.2f frame_set %.2f at %.2f light %.2f' % (t, b - a, c - b, time.time() - c), flush=True)
pstats.Stats(pr).sort_stats('cumtime').print_stats(26)
