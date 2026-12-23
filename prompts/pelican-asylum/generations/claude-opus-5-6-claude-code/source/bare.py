"""A pelican only as far as its skin: enough to cut a jacket on, or to look at one without waiting for feathers."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'src'))
import numpy as np
from assets import geo, jacket, motion
from assets.pelican import BODY, SHAPE, STAND, Pelican, skeleton
from assets.poses import RESTRAINED
import shots


class Bare(Pelican):            # only as far as the skin: the cloth needs no more
    def __init__(self, pose, seed, shape=None):
        self.shape = dict(SHAPE, **(shape or {}))
        self.body_table, self.name, self.jacketed, self.seed = BODY, 'bare', True, seed
        self.scruff, self.detail, self.lod, self.closeup, self.morphs, self.parts, self.worn = 1.0, 1.0, 0, False, [], [], []
        self.p = dict(STAND, **pose)
        self.root = geo.empty('bare', None)
        self._frames()
        self.bind, self.neck_pts = skeleton(self.p)
        self.muzzle_obs = []
        self._skin()


def bird(which):
    if which == 'old':
        return Bare(motion.strapped(shots.T['eye_match'])['pose'], 29, jacket.BOUND_SHAPE), jacket.OldJacket
    return Bare(RESTRAINED, 3), jacket.DressingJacket


def on_cpu(w, h, spl):
    """render.setup() for a Blender with no card to itself: the same look, fewer rays."""
    import bpy
    sc = bpy.context.scene
    c, r = sc.cycles, sc.render
    r.engine = 'CYCLES'
    c.device, c.samples, c.use_adaptive_sampling, c.adaptive_threshold = 'CPU', spl, True, 0.05
    c.use_denoising, c.denoiser, c.denoising_input_passes = True, 'OPENIMAGEDENOISE', 'RGB_ALBEDO_NORMAL'
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.volume_bounces, c.transparent_max_bounces = 6, 3, 3, 1, 24
    c.sample_clamp_indirect, c.use_light_tree = 6.0, True
    sc.cycles_curves.shape = 'THICK'
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.image_settings.file_format, r.image_settings.color_mode, r.image_settings.color_depth = 'PNG', 'RGB', '16'
    sc.view_settings.view_transform, sc.view_settings.look = 'AgX', 'AgX - Medium High Contrast'
    sc.world = sc.world or bpy.data.worlds.new('w')
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes['Background']
    bg.inputs['Color'].default_value, bg.inputs['Strength'].default_value = (0.006, 0.009, 0.014, 1.0), 1.0
