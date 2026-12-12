"""blender -b --python still2a.py -- TREE OUT.png : the approved still look-2a again (same room, bird seed,
camera and lamps as the first lookdev script) with TREE's pelican, at 1280x720."""
import math
import os
import sys

root = os.path.abspath(sys.argv[sys.argv.index('--') + 1])
out = os.path.abspath(sys.argv[sys.argv.index('--') + 2])
sys.path.insert(0, root)

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

from assets import props, render  # noqa: E402
from assets.cell import build_cell  # noqa: E402
from assets.pelican import Pelican  # noqa: E402
from assets.poses import RESTRAINED  # noqa: E402

HEADING = math.radians(-132)


def world(bird, local):
    return np.array(bird.root.matrix_world @ Vector(tuple(local)))


render.clear()
render.setup(1280, 720, 384, 0.01)
build_cell(seat=(-0.215 * math.cos(HEADING), -0.215 * math.sin(HEADING)))
bird = Pelican(pose=RESTRAINED, jacket=True, beak_strap=True, seed=3)
bird.root.rotation_euler = (0, 0, HEADING)
bpy.context.view_layer.update()

head = world(bird, bird.p['head'])
tip = world(bird, bird.bill_axis([0.55])[0])
target = head * 0.52 + tip * 0.48 + np.array((0, 0, -0.026))
eye = world(bird, bird.from_head(np.array([[0.025, 0.04, 0.012]]))[0])
bearing = HEADING + math.radians(71)
pos = head + np.array((math.cos(bearing) * 1.62, math.sin(bearing) * 1.62, 0.035))
render.camera(tuple(pos), tuple(target), lens=72, fstop=2.2, focus=tuple(eye))
props.light('catch', 'AREA', tuple(pos + np.array((0.30, -0.10, 0.30))), 3.2, props.WARM, target=tuple(head),
            size=0.16)
props.light('rim', 'AREA', (-0.75, 0.65, 1.65), 16.0, props.MOON, target=tuple(head), size=0.15)

bpy.context.scene.cycles.seed = ord('a')
exr, raw = out + '.exr', out + '.raw.png'
print('render %.1f s' % render.render(exr), flush=True)
render.develop(exr, raw, 0.15)
render.finish(raw, out, seed=ord('a'))
os.remove(raw)
os.remove(exr)
print('wrote', out, flush=True)
