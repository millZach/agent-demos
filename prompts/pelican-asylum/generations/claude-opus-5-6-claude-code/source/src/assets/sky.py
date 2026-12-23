"""The night storm over Null Island: sky, cloud decks, lightning, rain and the air between things.

The sky itself is heavens.py's traced cloud, moved and lit here; the rain is rain.py's.

    setup_world(scene)                    storm sky on the scene's world
    root = build_sky()                    moon, cloud decks, lightning, rain
    render_tweaks(scene, fast=False)      volume settings the clouds need (call after render.setup)
    set_lightning(root, k, bolt=0)        0 = night, 1 = the big flash: hard side and rim light from the bolt
    flash(t, at, length=1.0)              the double flicker envelope for a strike at film time `at`
    set_flash(root, t, at, strength=1.0, length=1.0, bolt=0)    set_lightning driven from film time
    set_rain(root, t, cam_pos, cam_target=None, amount=1.0)
    set_clouds(root, t, on=True)
    set_visible(root, on)                 for indoor shots
    fogged(tree, shader)                  aerial haze for any opaque material (brightens with lightning)

Everything is a pure function of its arguments, so any frame renders alone. World units match shots.py.
"""

from assets.hide import hide as _hide
import math
import os
import tempfile

import bpy
import numpy as np
from mathutils import Vector

import shots

from . import geo, heavens, mats
from .geo import Builder, V, norm
from .props import light

MOON_DIR = heavens.MOON                     # low behind the clock tower, in a break in the cloud
FOG_NIGHT = np.array((0.0088, 0.0112, 0.0155))
FOG_FLASH = np.array((0.020, 0.026, 0.043))  # what a strike adds to the air: not much, or the frame whites out
MOON_COLOR = (0.66, 0.77, 1.0)
MOON_RIM_TRAVEL = (0.36, -0.86, -0.38)        # the back moon; island.py's sea trims its reflection of it
HORIZON_GLOW = (0.017, 0.020, 0.026)          # moonlight in the haze on the horizon, toward the moon
SEA_Z = -26.0                               # the island stands this far out of the water
# The three strikes of the film. path: the channel, from the cloud to what it hits. lights: (x, y, z, watts, size) along
# the near part of it. key, back: far light on everything, as (direction of travel, sun strength). arms: extra branches
# that must go somewhere. thick: metres. All at full strength, k = 1.
SEED0 = 3202        # strike 1's two arms through the pair


def _struck(dx, dy, dz):
    """A point on the falling pair at the moment the first strike lands, measured from its middle."""
    try:
        import ride
        c = ride.centre(shots.T['lightning_1'])
    except (ImportError, AttributeError):
        c = (0.0, -46.78, 30.07)
    return c[0] + dx, c[1] + dy, c[2] + dz


STRIKES = (
    dict(at='lightning_1',                                   # beside the falling pair: one arm of it goes through them
         path=((-120.0, 110.0, 640.0), (-40.0, 10.0, 210.0), (-13.5, -40.0, 58.0), (-10.5, -45.0, 33.0), (-15.0, -43.0, 6.0), (-21.0, -39.5, SEA_Z)),
         arms=(((-11.6, -43.6, 36.0), _struck(0.0, 0.25, 0.66)), (_struck(-0.05, -0.15, -0.72), (-7.5, -43.5, 12.0))),
         lights=((-10.5, -44.0, 38.0, 26000.0, 0.8), (-12.0, -44.0, 18.0, 30000.0, 0.8), (-19.0, -40.5, -14.0, 60000.0, 0.8)),
         key=((0.62, -0.10, -0.60), 5.0), back=((0.25, -0.78, -0.42), 4.5), thick=0.018, eye=(5.0, -48.0, 30.0)),
    dict(at='lightning_2',                                   # behind and to the right: rakes the front of the building
         path=((330.0, 620.0, 640.0), (250.0, 470.0, 330.0), (205.0, 330.0, 90.0), (190.0, 300.0, SEA_Z)),
         arms=(), lights=(),
         key=((-0.90, 0.24, -0.40), 18.0), back=((-0.42, -0.72, -0.50), 11.0), thick=0.10, eye=(0.0, -14.0, 1.0)),
    dict(at='lightning_3',                                   # onto the gate, where the second one has just come down
         path=((-90.0, 170.0, 640.0), (-46.0, 90.0, 260.0), (-13.0, 14.0, 84.0), (-5.6, -3.0, 32.0), (-1.95, -6.93, 5.2)),
         arms=(((-6.4, -1.5, 36.0), (-30.0, -9.0, 9.0)), ((-1.95, -6.95, 5.1), (0.6, -9.6, 0.0)), ((-9.0, 6.0, 62.0), (24.0, 6.0, 19.5))),
         lights=((-5.0, -5.5, 24.0, 210000.0, 0.8), (-2.2, -8.2, 6.5, 36000.0, 0.5), (-12.0, 8.0, 70.0, 320000.0, 1.2)),
         key=((0.48, 0.56, -0.67), 15.0), back=((-0.30, -0.80, -0.45), 7.0), thick=0.055,     # key from the front: the wings, the rocks and the yard, not the tower alone
         eye=(2.5, -92.0, 66.3)),
)
BOLTS = tuple((q['path'][0], q['path'][-1]) for q in STRIKES)

_fog_nodes = []       # RGB nodes holding the haze colour, one per fogged material
_amb_nodes = []       # (value node, base, gain): things that brighten with the flash
_parts = {}


# ---------------------------------------------------------------- air

def _moon_haze(t, away):
    """Moonlit haze low on the horizon in direction `away` from the eye. The sky and the far sea both add it, so
    they meet in one colour."""
    flat = t.vmath('NORMALIZE', t.vmath('MULTIPLY', away, (1.0, 1.0, 0.0)), (0.0, 0.0, 0.0))
    toward = t.n('VectorMath', {'operation': 'DOT_PRODUCT'})
    t.set(toward, '0', flat)
    t.set(toward, '1', tuple(norm(V(*MOON_DIR))))
    k = t.math('POWER', t.math('MAXIMUM', toward.outputs['Value'], 0.0), 6.0)
    return t.vmath('MULTIPLY', t.n('CombineXYZ', None, X=k, Y=k, Z=k).outputs[0], HORIZON_GLOW)


def fogged(t, shader, density=0.0052, start=9.0):
    """Mix `shader` toward the night haze with distance from the camera (camera rays only)."""
    cam = t.n('CameraData')
    path = t.n('LightPath')
    d = t.math('MAXIMUM', t.math('SUBTRACT', cam.outputs['View Distance'], start), 0.0)
    f = t.math('SUBTRACT', 1.0, t.math('EXPONENT', t.math('MULTIPLY', d, -density)))
    f = t.math('MULTIPLY', f, path.outputs['Is Camera Ray'])
    t.m.cycles.emission_sampling = 'NONE'          # haze is not a lamp: without this every brick joins the light tree
    colour = t.n('RGB')
    colour.label = 'FOG'
    colour.outputs[0].default_value = (*FOG_NIGHT, 1.0)
    _fog_nodes.append(colour)
    away = t.vmath('MULTIPLY', t.n('NewGeometry').outputs['Incoming'], (-1.0, -1.0, -1.0))
    far = t.ramp(cam.outputs['View Distance'], 120.0, 600.0)         # only the open sea is this far off
    lit = t.vmath('MULTIPLY', _moon_haze(t, away), t.n('CombineXYZ', None, X=far, Y=far, Z=far).outputs[0])
    glow = t.n('Emission', None, Color=t.vmath('ADD', colour.outputs[0], lit), Strength=1.0)
    mix = t.n('MixShader')
    t.set(mix, '0', f)
    t.set(mix, '1', shader.outputs[0] if isinstance(shader, bpy.types.Node) else shader)
    t.set(mix, '2', glow.outputs[0])
    return mix


def _value(t, base, gain):
    """A value node that reads `base` at night and `base * (1 + gain)` in the full flash."""
    node = t.n('Value')
    node.label = 'AMB %r %r' % (base, gain)
    node.outputs[0].default_value = base
    _amb_nodes.append((node, base, gain))
    return node.outputs[0]


def adopt(materials):
    """Take on the haze and flash nodes of materials that came out of a saved file."""
    for m in materials:
        for n in m.node_tree.nodes if m.node_tree else ():
            if n.label == 'FOG':
                m.cycles.emission_sampling = 'NONE'
                _fog_nodes.append(n)
            elif n.label.startswith('AMB '):
                _, base, gain = n.label.split()
                _amb_nodes.append((n, float(base), float(gain)))


# ---------------------------------------------------------------- world

class _World(mats.Tree):
    def __init__(self, world):
        world.use_nodes = True
        self.m = world
        self.t = world.node_tree
        self.t.nodes.clear()
        self.out = self.t.nodes.new('ShaderNodeOutputWorld')

    def dot(self, a, b):
        node = self.n('VectorMath', {'operation': 'DOT_PRODUCT'})
        self.set(node, '0', a)
        self.set(node, '1', b)
        return node.outputs['Value']

    def scale(self, vec, k):
        node = self.n('VectorMath', {'operation': 'SCALE'})
        self.set(node, '0', vec)
        sock = next(s for s in node.inputs if s.name == 'Scale')
        if isinstance(k, bpy.types.NodeSocket):
            self.t.links.new(k, sock)
        else:
            sock.default_value = k
        return node.outputs[0]


def _drifted(t, d, high, wind, clock):
    """Where in the traced picture to look for the cloud now seen in direction d: the layer lies `high` metres up and has
    blown along since it was traced."""
    z = t.n('SeparateXYZ', None, Vector=d).outputs['Z']
    reach = t.math('DIVIDE', high, t.math('MAXIMUM', z, 0.05))
    go = t.scale((*wind, 0.0), clock)
    return t.vmath('NORMALIZE', t.vmath('SUBTRACT', t.scale(d, reach), go), (0, 0, 0))


def _strip(t, d, folder, name):
    """Look up one of heavens' pictures along direction d: (colour, hidden)."""
    path = os.path.join(folder, name + '.exr')
    img = next((i for i in bpy.data.images if i.name == 'heavens_' + name), None)
    if img is None:
        img = bpy.data.images.load(path)
        img.name = 'heavens_' + name
        img.colorspace_settings.name = 'Non-Color'                       # already linear light
        img.alpha_mode = 'CHANNEL_PACKED'
    sep = t.n('SeparateXYZ', None, Vector=d)
    u = t.math('ADD', t.math('DIVIDE', t.math('ARCTAN2', sep.outputs['X'], sep.outputs['Y']), math.tau), 0.5)
    lo, hi = math.radians(heavens.LAT0), math.radians(heavens.LAT1)
    v = t.math('DIVIDE', t.math('SUBTRACT', t.math('ARCSINE', sep.outputs['Z']), lo), hi - lo)
    v = t.math('MINIMUM', t.math('MAXIMUM', v, 0.002), 0.998)
    node = t.n('TexImage', {'image': img, 'interpolation': 'Cubic', 'extension': 'REPEAT'},
               Vector=t.n('CombineXYZ', None, X=u, Y=v, Z=0.0).outputs[0])
    return node.outputs['Color'], node.outputs['Alpha']


def _moon(t, d):
    """The moon and what little night there is round it, behind all cloud."""
    m = norm(V(*MOON_DIR))
    side = norm(np.cross(m, (0.0, 0.0, 1.0)))
    up = np.cross(side, m)
    R = 0.0088                                                           # radians: a big moon, but a believable one
    x, y = t.math('DIVIDE', t.dot(d, tuple(side)), R), t.math('DIVIDE', t.dot(d, tuple(up)), R)
    r = t.math('SQRT', t.math('ADD', t.math('MULTIPLY', x, x), t.math('MULTIPLY', y, y)))
    ahead = t.math('GREATER_THAN', t.dot(d, tuple(m)), 0.5)
    face = t.n('CombineXYZ', None, X=x, Y=y, Z=0.0).outputs[0]
    seas = t.ramp(t.noise(t.vmath('ADD', face, (3.1, 1.7, 0.0)), 1.15, 5.0, 0.55, 0.4), 0.42, 0.60, 1.0, 0.42)
    fleck = t.ramp(t.noise(face, 5.5, 6.0, 0.65), 0.3, 0.7, 0.80, 1.15)
    disc = t.math('MULTIPLY', t.math('MULTIPLY', t.ramp(r, 0.965, 1.02, 1.0, 0.0), ahead), t.math('MULTIPLY', seas, fleck))
    halo = t.math('MULTIPLY', t.math('POWER', t.math('MAXIMUM', t.dot(d, tuple(m)), 0.0), 900.0), 0.10)
    halo = t.math('ADD', halo, t.math('MULTIPLY', t.math('POWER', t.math('MAXIMUM', t.dot(d, tuple(m)), 0.0), 60.0), 0.030))
    stars = t.n('TexVoronoi', None, Vector=d, Scale=190.0)
    star = t.math('MULTIPLY', t.ramp(stars.outputs['Distance'], 0.02, 0.075, 1.0, 0.0),
                  t.ramp(t.n('SeparateColor', None, Color=stars.outputs['Color']).outputs[0], 0.72, 1.0, 0.0, 0.35))
    col = t.vmath('ADD', (0.0062, 0.0078, 0.0120), t.scale((0.94, 0.97, 1.0), t.math('MULTIPLY', disc, 1.9)))
    return t.vmath('ADD', t.vmath('ADD', col, t.scale((0.66, 0.78, 1.0), halo)), t.scale((0.9, 0.95, 1.0), star))


def _over(t, front, hidden, back):
    return t.vmath('ADD', front, t.scale(back, t.math('SUBTRACT', 1.0, hidden)))


FLASH_FILL = 0.45                         # share of the lit sky, and gain of the dark one, that lights things rather than being seen
NIGHT_FILL = 6.0
DECK_GAIN, SCUD_GAIN = 0.62, 0.42            # moonlight in the traced cloud, to the film's exposure
SKY_FLASH = 0.80                             # brightness of the brightest cloud round a strike at k = 1


def setup_world(scene=None):
    """The storm, seen from anywhere: heavens' cloud drifting over a moon, and what set_lightning puts in it."""
    scene = scene or bpy.context.scene
    world = scene.world or bpy.data.worlds.new('storm')
    scene.world = world
    t = _World(world)
    d = t.vmath('NORMALIZE', t.n('TexCoord').outputs['Generated'], (0, 0, 0))
    z = t.n('SeparateXYZ', None, Vector=d).outputs['Z']
    clock = t.n('Value')
    clock.name = 'TIME'
    where = t.n('CombineXYZ')
    where.name = 'BOLT'                       # how strongly each of the three strikes is burning
    folder = heavens.folder()
    ray = t.n('LightPath').outputs            # a lit sky fills every shadow: seen and mirrored in full, it lights with less
    full = t.math('MAXIMUM', ray['Is Camera Ray'], ray['Is Glossy Ray'])
    burning = t.scale(where.outputs[0], t.math('ADD', t.math('MULTIPLY', full, 1.0 - FLASH_FILL), FLASH_FILL))
    if folder:
        boil = t.n('TexNoise', {'noise_dimensions': '4D'}, Vector=d, W=t.math('MULTIPLY', clock.outputs[0], 0.16), Scale=9.0, Detail=3.0)
        shift = t.scale(t.vmath('SUBTRACT', boil.outputs['Color'], (0.5,) * 3), 0.022)
        high = _drifted(t, t.vmath('ADD', d, shift), 650.0, (9.0, 12.0), clock.outputs[0])
        low = _drifted(t, t.vmath('ADD', d, t.scale(shift, 1.6)), 250.0, (12.0, 19.0), clock.outputs[0])
        fill = t.n('Value')
        fill.name = 'FILL'
        fill.outputs[0].default_value = NIGHT_FILL
        dim = t.math('ADD', t.math('MULTIPLY', full, t.math('SUBTRACT', 1.0, fill.outputs[0])), fill.outputs[0])
        deck, hid = _strip(t, high, folder, 'deck')
        col = _over(t, t.scale(deck, t.math('MULTIPLY', dim, DECK_GAIN)), hid, _moon(t, d))
        lit, _ = _strip(t, high, folder, 'flash')
        col = t.vmath('ADD', col, t.scale((0.66, 0.76, 1.0), t.math('MULTIPLY', t.dot(lit, burning), SKY_FLASH)))
        rag, rhid = _strip(t, low, folder, 'scud')
        raglit, _ = _strip(t, low, folder, 'scudflash')
        glow = t.math('MULTIPLY', t.dot(raglit, burning), SKY_FLASH)
        col = _over(t, t.vmath('ADD', t.scale(rag, t.math('MULTIPLY', dim, SCUD_GAIN)), t.scale((0.66, 0.76, 1.0), glow)), rhid, col)
    else:                                     # no pictures here: a plain night, so that everything still runs
        print('NOTE the traced sky is not here (bakesky.py); a plain one stands in', flush=True)
        n = t.ramp(t.noise(t.vmath('MULTIPLY', d, (1.0, 1.0, 3.0)), 2.2, 8.0, 0.62), 0.35, 0.65, 0.006, 0.030)
        n = t.math('ADD', n, t.math('MULTIPLY', t.dot(where.outputs[0], (1.0, 1.0, 1.0)), 0.12))
        col = t.scale((0.80, 0.90, 1.0), n)
    # Haze at the horizon: the far sea fades to this same colour (fogged), so the sea's rim cannot show
    horizon = t.n('RGB')
    horizon.name = 'HORIZON'                  # looked up by name: calling setup_world again frees the old node
    horizon.outputs[0].default_value = (*FOG_NIGHT, 1.0)
    col = t.mix(t.ramp(z, 0.0, 0.050, 1.0, 0.0), col, t.vmath('ADD', horizon.outputs[0], _moon_haze(t, d)))
    col = t.scale(col, t.ramp(z, -0.28, -0.04, 0.12, 1.0))
    t.surface(t.n('Background', None, Color=col, Strength=1.0))
    world.cycles.sampling_method, world.cycles.sample_map_resolution = 'MANUAL', 256
    return world


def set_fill(gain):
    """How much more light the dark sky throws on things than it shows the lens."""
    world = bpy.context.scene.world
    if world and world.use_nodes and 'FILL' in world.node_tree.nodes:
        tell(world.node_tree.nodes['FILL'].outputs[0], 'default_value', float(gain))


def set_clock(t):
    """Move the sky. The last scene is a minute later but the same storm: its clock is set back so that the moon still
    stands in its gap."""
    world = bpy.context.scene.world
    if world and world.use_nodes and 'TIME' in world.node_tree.nodes:
        world.node_tree.nodes['TIME'].outputs[0].default_value = (t if t < 30.0 else t - 51.0) - 5.0


def render_tweaks(scene=None, fast=False):
    """The clouds are baked grids: ray-march them with long steps (the unbiased default is far noisier).

    Call after render.setup. fast=True is for film frames: steps over twice as long, no bounce inside volumes,
    fewer surface bounces. Samples and noise threshold stay whatever render.setup was given.
    """
    c = (scene or bpy.context.scene).cycles
    c.volume_biased = True
    c.volume_step_rate = 5.0 if fast else 2.2
    c.volume_max_steps = 80 if fast else 192
    c.volume_bounces = 0 if fast else 1
    if fast:
        c.max_bounces, c.diffuse_bounces, c.glossy_bounces = 5, 2, 3
        c.transmission_bounces, c.transparent_max_bounces = 4, 16
        c.sample_clamp_indirect = 3.0


# ---------------------------------------------------------------- cloud grids

def _worley(p, seed):
    """Distance to the nearest of one random point per unit cell. p: (N, 3)."""
    cell = np.floor(p).astype(np.int64)
    f = p - cell
    best = np.full(len(p), 9.0)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dz in (-1, 0, 1):
                c = cell + (dx, dy, dz)
                d = 0
                for a in range(3):
                    j = geo._hash(c[:, 0], c[:, 1], c[:, 2], seed + a * 31)
                    d = d + ((dx, dy, dz)[a] + j - f[:, a]) ** 2
                best = np.minimum(best, d)
    return np.sqrt(best)


def _cloud_grid(seed, nx=128, nz=72):
    """Density in [0, 1] over a box 2 x 2 x 1.125: billowed on top, ragged and flatter underneath."""
    xs = np.linspace(-1, 1, nx)
    zs = np.linspace(-0.5625, 0.5625, nz)
    x, y, z = np.meshgrid(xs, xs, zs, indexing='ij')
    p = np.stack([x, y, z], axis=-1).reshape(-1, 3)
    shape = 1.0 - ((p[:, 0] / 0.92) ** 2 + (p[:, 1] / 0.92) ** 2
                   + (p[:, 2] / np.where(p[:, 2] > 0, 0.52, 0.34)) ** 2)
    near = shape > -0.75
    q = p[near]
    warp = np.stack([geo.fbm(q, 2.1, 3, seed + 40 + k) - 0.5 for k in range(3)], axis=1)
    w = q + warp * 0.55
    base = geo.fbm(w, 2.7, 5, seed, 0.58)
    billow = 1.0 - _worley(w * 4.6, seed + 7)
    fine = 1.0 - _worley(w * 10.5, seed + 19)
    d = shape[near] * 0.62 + (base - 0.5) * 2.1 + (billow - 0.45) * 0.62 + (fine - 0.45) * 0.26
    dens = np.zeros(len(p))
    dens[near] = geo.smoothstep(0.02, 0.62, d)
    wall = np.maximum(np.abs(p[:, 0]), np.maximum(np.abs(p[:, 1]), np.abs(p[:, 2]) / 0.5625))
    dens *= 1.0 - geo.smoothstep(0.80, 0.98, wall)
    dens[dens < 0.004] = 0.0
    return dens.reshape(nx, nx, nz).astype(np.float32)


def _cloud_file(seed):
    import openvdb

    folder = os.path.join(tempfile.gettempdir(), 'pelican-island-vdb')
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, 'cloud-v2-%d.vdb' % seed)
    if not os.path.exists(path):
        data = _cloud_grid(seed)
        grid = openvdb.FloatGrid()
        grid.copyFromArray(data, tolerance=0.001)
        grid.name = 'density'
        voxel = 2.0 / (data.shape[0] - 1)
        grid.transform = openvdb.createLinearTransform(voxelSize=voxel)
        grid.transform.postTranslate((-1.0, -1.0, -0.5625))
        part = path + '.%d.part' % os.getpid()
        openvdb.write(part, grids=[grid])
        os.replace(part, path)
    return path


@mats.cached
def storm_cloud_mat(density):
    t = mats.Tree('cloud%g' % density)
    d = t.attr('density').outputs['Fac']
    # shadow rays see a thinner cloud, so the decks do not black out the moonlit island under them
    shadow = t.n('LightPath').outputs['Is Shadow Ray']
    d = t.math('MULTIPLY', d, t.math('SUBTRACT', 1.0, t.math('MULTIPLY', shadow, 0.78)))
    d = t.math('MULTIPLY', d, _value(t, 1.0, -0.55))      # decks thin under a strike, or they read as a white-out
    scatter = t.n('VolumeScatter', None, Color=(0.78, 0.82, 0.90, 1), Anisotropy=0.45,
                  Density=t.math('MULTIPLY', d, density))
    amb = _value(t, 0.0042, 6.0)           # the glow a strike puts in every cloud; high values read as white fog
    glow = t.n('Emission', None, Color=(0.42, 0.56, 0.95, 1), Strength=t.math('MULTIPLY', d, amb))
    add = t.n('AddShader')
    t.set(add, '0', scatter.outputs[0])
    t.set(add, '1', glow.outputs[0])
    t.volume(add)
    return t.m


# The only cloud near enough to need a volume of its own: thin scud blowing round the rock and off the sea.
# position, half-size in x and y, vertical scale, density per metre, grid, turn
CLOUDS = (
    ((-88.0, 40.0, -9.0), 46.0, 12.0, 0.020, 2, 1.1), ((92.0, 34.0, -7.0), 52.0, 13.0, 0.018, 0, 3.9),
    ((-62.0, 74.0, 30.0), 44.0, 17.0, 0.013, 1, 2.0), ((50.0, 84.0, 38.0), 50.0, 18.0, 0.012, 2, 0.4),
)


def _clouds(parent):
    files = [_cloud_file(s) for s in (11, 57, 93)]
    grids = []
    for i, f in enumerate(files):
        vol = bpy.data.volumes.new('cloudgrid%d' % i)
        vol.filepath = f
        grids.append(vol)
    out = []
    datas = {}
    for i, (pos, half, tall, density, grid, turn) in enumerate(CLOUDS):
        key = (grid, density)
        if key not in datas:
            vol = grids[grid].copy()
            vol.materials.clear()
            vol.materials.append(storm_cloud_mat(density))
            datas[key] = vol
        ob = geo.link(bpy.data.objects.new('cloud%02d' % i, datas[key]), parent=parent)
        ob.location = pos
        ob.scale = (half, half * 0.82, tall)
        ob.rotation_euler = (0, 0, turn)
        out.append((ob, Vector(pos)))
    return out


# ---------------------------------------------------------------- lightning

@mats.cached
def storm_bolt_mat():
    """Object colour: r = how strongly it burns now. Attribute 'a': the share of the current in this branch."""
    t = mats.Tree('bolt')
    now = t.n('SeparateColor', None, Color=t.n('ObjectInfo').outputs['Color']).outputs[0]
    a = t.attr('a').outputs['Fac']
    k = t.math('MULTIPLY', t.math('MULTIPLY', now, a), 70.0)
    t.surface(t.n('Emission', None, Color=t.mix(a, (0.50, 0.58, 1.0), (0.80, 0.86, 1.0)), Strength=k))
    t.m.cycles.emission_sampling = 'NONE'                                # the lamps beside it do the lighting
    return t.m


def _jagged(a, b, rng, eye, rough=0.105, grain=0.008, most=12, least=0.10):
    """A leader's path: kinked at every scale, down to about a dozen pixels of the picture as seen from `eye`."""
    pts = np.stack([np.asarray(a, float), np.asarray(b, float)])
    for level in range(most):
        d = np.diff(pts, axis=0)
        L = np.linalg.norm(d, axis=1, keepdims=True)
        mid = (pts[:-1] + pts[1:]) / 2
        split = L[:, 0] > np.maximum(grain * np.linalg.norm(mid - eye, axis=1), least)
        if not split.any():
            break
        off = rng.standard_t(5, (len(d), 3)) * 0.72
        off -= d * np.sum(off * d, axis=1, keepdims=True) / np.maximum(L, 1e-9) ** 2 * 0.85    # sideways, hardly along
        mid = mid + np.clip(off, -1.9, 1.9) * L * rough * (1.0 if level < 5 else 1.25)
        pts = np.insert(pts, np.flatnonzero(split) + 1, mid[split], axis=0)
    return pts


def _bolt(index, spec, parent):
    rng = np.random.default_rng(3100 + index)
    eye = V(*spec['eye'])
    V_, Q_, A_, n0 = [], [], [], 0

    def lay(p, r0, r1, a0, a1, sides=6):
        nonlocal n0
        r = np.linspace(r0, r1, len(p)) * rng.uniform(0.8, 1.2, len(p))
        # never thinner than a grain of the picture from where it is seen
        r = np.maximum(r, 0.00022 * np.linalg.norm(p - eye, axis=1) * np.linspace(1.0, 0.55, len(p)))
        v, q, _ = geo.tube(p, r, sides, caps=False)
        V_.append(v)
        Q_.append(np.asarray(q) + n0)
        A_.append(np.repeat(np.linspace(a0, a1, len(p)), sides))
        n0 += len(v)

    def branch(p, d, L, share, depth):
        """One arm: leaves the channel at 20 to 50 degrees, keeps heading down, forks again."""
        end = p + d * L
        pts = _jagged(p, end, rng, eye, 0.13)
        if np.linalg.norm(pts - eye, axis=1).min() < (0.5 * near.min() if near.min() > 40.0 else 3.2):       # one that comes at the lens would look like a rope
            return
        lay(pts, spec['thick'] * (0.55, 0.30, 0.18)[depth], spec['thick'] * 0.10, share, share * 0.25, 5 if depth == 0 else 4)
        if depth == 2:
            return
        for _ in range(rng.integers(2, 5) if depth == 0 else rng.integers(1, 4)):
            i = int(rng.uniform(0.15, 0.85) * len(pts))
            side = rng.normal(0, 1, 3)
            nd = norm(d + (side - d * (side @ d)) * rng.uniform(0.35, 0.75) + V(0, 0, -0.10))
            branch(pts[i], nd, L * rng.uniform(0.20, 0.48), share * rng.uniform(0.30, 0.6), depth + 1)

    way = [np.asarray(p, float) for p in spec['path']]
    trunk = [way[0][None]]
    for a, b in zip(way, way[1:]):
        trunk.append(_jagged(a, b, rng, eye)[1:])
    trunk = np.concatenate(trunk)
    lay(trunk, spec['thick'] * 1.15, spec['thick'], 1.0, 1.0, 6)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(trunk, axis=0), axis=1))])
    near = np.linalg.norm(trunk - eye, axis=1)
    for u in np.sort(rng.uniform(0.02, 0.93, 26)) ** 0.8:                 # arms all the way down, thickest near the cloud
        i = min(int(np.searchsorted(s, u * s[-1])), len(trunk) - 2)
        along = norm(trunk[min(i + 40, len(trunk) - 1)] - trunk[max(i - 40, 0)])
        side = rng.normal(0, 1, 3)
        side = norm(side - along * (side @ along))
        ang = rng.uniform(0.35, 0.85)
        L = min((s[-1] - s[i]) * 0.55, rng.lognormal(math.log(55.0), 0.6)) * float(np.clip(near[i] / 120.0, 0.16, 1.5))
        branch(trunk[i], norm(along * math.cos(ang) + side * math.sin(ang)), max(L, 3.0), rng.uniform(0.10, 0.42), 0)
    close = np.flatnonzero(near < 2.0 * near.min()) if near.min() < 40.0 else ()
    for k in range(13 if len(close) else 0):                              # and small ones on the stretch that fills the picture
        i = min(int(close[int((k + rng.random()) / 13 * len(close))]), len(trunk) - 2)
        side = rng.normal(0, 1, 3) * (0.35, 1.0, 1.0)
        branch(trunk[i], norm(norm(side) + V(0, 0, -0.55)), rng.uniform(3.5, 11.0), rng.uniform(0.12, 0.45), 0 if k % 3 else 1)
    ob = geo.mesh_obj('bolt%d' % index, np.concatenate(V_), np.concatenate(Q_), mat=storm_bolt_mat(), parent=parent, smooth=False, rest=False,
                      attrs={'a': (np.concatenate(A_), 'FLOAT')})
    V_, Q_, A_, n0 = [], [], [], 0
    if index == 0:
        rng = np.random.default_rng(SEED0)                                  # the pair of arms with no hooks in it, picked by eye
    for a, b in spec['arms']:
        near_by = np.linalg.norm(trunk - V(*a), axis=1)                       # it leaves the channel, wherever that went
        a = trunk[np.argmin(near_by)] if near_by.min() < 9.0 else np.asarray(a, float)
        close = np.linalg.norm((np.asarray(a, float) + V(*b)) / 2 - eye) < 40.0
        p = _jagged(a, b, rng, eye, 0.085, 0.006, least=0.045 if close else 0.10)
        start, end = np.linalg.norm(p[[0, -1]] - eye, axis=1)                  # as wide as a spark that near the lens: thin where it touches
        lay(p, spec['thick'] * ((0.16 if start < end else 0.42) if close else 0.62), spec['thick'] * ((0.16 if end < start else 0.34) if close else 0.40), 0.80, 0.66)
        for _ in range(5 if close else 0):                                    # fingers feeling for what it strikes
            tip = p[0] if np.linalg.norm(p[0] - eye) < np.linalg.norm(p[-1] - eye) else p[-1]
            i = int(np.argmin(np.abs(np.linalg.norm(p - tip, axis=1) - rng.uniform(0.15, 1.6))))
            branch(p[i], norm(norm(tip - p[i] + 1e-6) + rng.normal(0, 0.45, 3)), rng.uniform(0.12, 0.45), rng.uniform(0.10, 0.28), 2)
        for _ in range(4 if close else 7):
            i = int(rng.uniform(0.1, 0.95) * len(p))
            d = norm(norm(V(*b) - V(*a)) + rng.normal(0, 0.6, 3))
            branch(p[i], d, float(np.linalg.norm(np.subtract(b, a))) * rng.uniform(0.08, 0.30), rng.uniform(0.10, 0.30), 1)
    out = [ob]
    if V_:
        out.append(geo.mesh_obj('bolt%darm' % index, np.concatenate(V_), np.concatenate(Q_), mat=storm_bolt_mat(), parent=parent, smooth=False,
                                rest=False, attrs={'a': (np.concatenate(A_), 'FLOAT')}))
    for ob in out:
        ob.visible_diffuse = ob.visible_shadow = ob.visible_volume_scatter = False
        _hide(ob, True)
    return out


# The return strokes of a strike: (seconds after the first, strength). Real ones flicker three to five times down one channel.
STROKES = ((0.0, 1.0), (0.052, 0.50), (0.118, 0.85), (0.205, 0.42), (0.265, 0.26))


def _strokes(d, fast, slow, share):
    v = 0.0
    for at, k in STROKES:
        u = d - at
        if u >= -0.004:
            u = max(u, 0.0)
            v = max(v, k * ((1 - share) * math.exp(-u / fast) + share * math.exp(-u / slow)))
    return v


def flash(t, at, length=1.0):
    """Light of a strike that lands at film time `at`: a hard hit, three or four flickers, and cloud that goes on glowing
    for a third of a second. `length` stretches the whole strike."""
    d = (t - at) / length
    return 0.0 if d < -0.004 or d > 0.95 else _strokes(d, 0.020, 0.115, 0.42) * (1.0 - geo.smoothstep(0.55, 0.95, d))


def channel(t, at, length=1.0):
    """The same for the bolt itself, which goes out between strokes."""
    d = (t - at) / length
    return 0.0 if d < -0.004 or d > 0.45 else _strokes(d, 0.013, 0.050, 0.22)


# ---------------------------------------------------------------- rain

def set_rain(root, t, cam_pos, cam_target=None, amount=1.0, camera_velocity=(0., 0., 0.)):
    """Rain round the camera (rain.py). amount 0 hides it."""
    _parts[root.name]['rain'].update(t, cam_pos, cam_target, amount, camera_velocity)


# ---------------------------------------------------------------- the whole sky

def _sun(name, travel, energy, color, parent, angle=0.03):
    L = bpy.data.lights.new(name, 'SUN')
    L.energy, L.color, L.angle = energy, color, angle
    ob = geo.link(bpy.data.objects.new(name, L), parent=parent)
    ob.rotation_euler = Vector(travel).normalized().to_track_quat('-Z', 'Y').to_euler()
    return ob


def build_sky(parent=None, clouds=True, rain=True):
    from .rain import Rain
    root = geo.empty('sky', parent)
    parts = _parts[root.name] = {}
    # what gets under the storm: a grey wash from the open west, and the moon itself from behind, on the roofs' edges
    _sun('moon_key', (0.42, 0.68, -0.60), 2.3, MOON_COLOR, root)
    _sun('moon_rim', MOON_RIM_TRAVEL, 1.2, (0.55, 0.68, 1.0), root)
    # hard cold suns, aimed by set_lightning; they light surfaces only, never the haze or the clouds
    parts['flash_sun'] = _sun('flash_sun', STRIKES[1]['key'][0], 0.0, (0.72, 0.80, 1.0), root, 0.06)
    parts['flash_back'] = _sun('flash_back', STRIKES[1]['back'][0], 0.0, (0.62, 0.73, 1.0), root, 0.05)
    parts['flash_back'].visible_glossy = False       # or half the sea turns to snow
    parts['flash_sun'].visible_volume_scatter = parts['flash_back'].visible_volume_scatter = False
    parts['points'] = []
    for i, q in enumerate(STRIKES):
        lamps = [light('flash%d_%d' % (i, j), 'POINT', p[:3], 0.0, (0.72, 0.80, 1.0), root, size=p[4]) for j, p in enumerate(q['lights'])]
        for ob in lamps:
            ob.visible_camera = ob.visible_glossy = False
        parts['points'].append(lamps)
    parts['bolts'] = [_bolt(i, q, root) for i, q in enumerate(STRIKES)]
    parts['clouds'] = _clouds(root) if clouds else []
    parts['rain'] = Rain(root) if rain else None
    set_lightning(root, 0.0)
    return root


def set_clouds(root, t, on=True):
    for i, (ob, home) in enumerate(_parts[root.name]['clouds']):
        put_away(ob, not on)
        u = t if t < 30.0 else t - 51.0
        ob.location = (home.x + 2.6 * (u - 5.0), home.y + 3.4 * (u - 5.0), home.z + 0.5 * math.sin(u * 0.4 + i))
    set_clock(t)


def put_away(ob, away):
    """Hide or show; says nothing to Blender when that changes nothing, so that frames rendered in a row stay cheap."""
    if ob.hide_render != away or ob.hide_viewport != away:
        _hide(ob, away)


def tell(owner, name, value):
    """Set a number or a colour, only if it is a new one."""
    now = getattr(owner, name)
    if hasattr(value, '__len__'):
        if any(abs(a - b) > 1e-7 for a, b in zip(now, value)):
            setattr(owner, name, value)
    elif abs(now - value) > 1e-7:
        setattr(owner, name, value)


def set_visible(root, on):
    """Hide the moon, clouds and rain for indoor shots (bolts stay under set_lightning)."""
    for ob in [root, *root.children_recursive]:
        if not ob.name.startswith('bolt'):
            _hide(ob, not on)
        elif not on:
            _hide(ob, True)


def set_lightning(root, k, bolt=0, burn=None):
    """k in 0..1.2: how much light strike `bolt` (0, 1, 2 of STRIKES) throws on the sky, the haze and everything below.
    burn: how brightly its channel shows; the same as k unless given."""
    parts = _parts[root.name]
    k = float(max(0.0, k))
    burn = k if burn is None else float(max(0.0, burn))
    q = STRIKES[bolt]
    world = bpy.context.scene.world
    nodes = world.node_tree.nodes if world and world.use_nodes else {}
    if 'BOLT' in nodes:
        for i in range(3):
            tell(nodes['BOLT'].inputs[i], 'default_value', k if i == bolt else 0.0)
    for i, obs in enumerate(parts['bolts']):
        for ob in obs:
            show = burn if i == bolt else 0.0
            put_away(ob, show < 0.02)
            if show >= 0.02:
                tell(ob, 'color', (show, 0.0, 0.0, 1.0))
    for sun, (travel, strength) in ((parts['flash_sun'], q['key']), (parts['flash_back'], q['back'])):
        put_away(sun, k <= 0)
        if k > 0:
            if sun is parts['flash_sun']:                                      # the third comes down where the sea would mirror it as snow
                link = bpy.data.collections.get('sea_not_lit') if bolt == 2 else None
                if sun.light_linking.receiver_collection != link:
                    sun.light_linking.receiver_collection = link
            tell(sun, 'rotation_euler', Vector(travel).normalized().to_track_quat('-Z', 'Y').to_euler())
            tell(sun.data, 'energy', strength * k)
    for i, lamps in enumerate(parts['points']):
        for ob, p in zip(lamps, STRIKES[i]['lights']):
            put_away(ob, k <= 0 or i != bolt)
            if k > 0 and i == bolt:
                tell(ob.data, 'energy', p[3] * k)
    colour = (*(FOG_NIGHT + FOG_FLASH * k), 1.0)
    if 'HORIZON' in nodes:
        tell(nodes['HORIZON'].outputs[0], 'default_value', colour)
    for node in _fog_nodes:
        tell(node.outputs[0], 'default_value', colour)
    for node, base, gain in _amb_nodes:
        tell(node.outputs[0], 'default_value', base * (1.0 + gain * k))


def strike_of(at):
    """Which of the three strikes lands at film time `at`."""
    return min(range(len(STRIKES)), key=lambda i: abs(shots.T[STRIKES[i]['at']] - at))


def set_flash(root, t, at, strength=1.0, length=1.0, bolt=None):
    """The whole strike from film time: light, sky and bolt. `strength` dims its light, `length` stretches it. The bolt is
    the one that belongs to `at` unless named."""
    bolt = strike_of(at) if bolt is None else bolt
    envelope = flash(t, at, length)
    set_lightning(root, strength * envelope, bolt, channel(t, at, length))
    # the arms that touch the pair or the gate live for the first stroke only: what they touched has moved on
    for ob in _parts[root.name]['bolts'][bolt][1:]:
        if not -0.004 <= t - at < 0.045:
            put_away(ob, True)
    return strength * envelope
