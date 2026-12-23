"""Paints the sky of Time once: the deep folds of violet, teal, rose and gold behind everything, as one round picture.   tools/b light time/bake_sky.py -- [width 6144]"""
import sys, math
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen/time"]
import bpy, look, tm_sky
a = look.args(); W = int(a[0]) if a else 6144
look.empty(); tm_sky.world(paint=True); 
if len(a) > 1: tm_sky.gas()      # with the painted clouds of `space` too: too busy, not used
s = look.setup((W, W // 2), 24, exr=True, denoise=False); d = bpy.data.cameras.new("round"); d.type = "PANO"; d.panorama_type = "EQUIRECTANGULAR"; d.clip_end = 20000; o = bpy.data.objects.new("round", d); s.collection.objects.link(o); s.camera = o; o.location = (0, -20, 20); o.rotation_euler = (math.pi / 2, 0, -math.pi / 2); s.cycles.transparent_max_bounces = 64; s.cycles.use_adaptive_sampling = False
look.shoot(tm_sky.PAINTED); s.render.image_settings.file_format = "JPEG"; s.render.resolution_percentage = 25; look.shoot("look/time/sky_round.jpg")
