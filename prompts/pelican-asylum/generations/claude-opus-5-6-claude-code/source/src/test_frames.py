"""Film stills from the production camera. One scene build, no persistent render cache."""
import json
import os
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path[:0] = [str(root), str(root / 'film')]
import bpy
import build

job = json.loads((root / 'job.json').read_text())
out = root.parent / 'results'
width, height = job['size']
build.setup_scene((width, height), job['samples'], job['threshold'])
film = build.Film(haze=job['haze'])
if job['check']:
    build.check(film, job['check'])
for f in job['frames']:
    film.shoot(f, out)
    cam = film.cam.data
    print('OPTICS', f, round(cam.lens, 2), round(cam.dof.aperture_fstop, 2),
          round(cam.dof.focus_distance, 4), flush=True)
if job.get('gate_control'):
    # Exact gate study camera, independent of the film's blocking. Never used in production.
    def gate_study(scene):
        for name, group in scene.groups.items():
            group.hide_render = group.hide_viewport = name not in ('island', 'sky')
        build.island.set_gate(scene.land, 0.0)
        build.island.set_front_door(scene.land, 0.0)
        build.island.set_beam(scene.land, 1.9)
        build.island.set_sea(scene.land, 8.2)
        build.island.set_rainfall(scene.land, 8.2)
        build.sky.set_clouds(scene.storm, 8.2, True)
        build.sky.set_lightning(scene.storm, 0, 0)
        pos, target = (0.7, -15., 2.3), (0., -7., 2.65)
        build.sky.set_rain(scene.storm, 8.2, pos, target)
        build.render.camera(pos, target, lens=26, fstop=2.8, focus=(0., build.shots.GATE_Y, 3.))
        scene.exposure = 0.5
        bpy.context.view_layer.update()
    film.shoot(197, root.parent / 'study', tweak=gate_study)
    os.replace(root.parent / 'study' / '00197.png', out/'gate.png')
print('PREVIEW_OK', flush=True)
