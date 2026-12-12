"""The night storm over Null Island: sky, cloud decks, lightning, rain and the air between things.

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

import math
import os
import tempfile

import bpy
import numpy as np
from mathutils import Vector

from . import geo, mats
from .geo import Builder, V, norm
from .props import light

MOON_DIR = (-0.25, 0.93, 0.27)              # where the moon glows through the cloud: behind the tower
FOG_NIGHT = np.array((0.0085, 0.0125, 0.021))
FOG_FLASH = np.array((0.012, 0.016, 0.028))  # what a strike adds to the air: barely, or the frame whites out
FLASH_KEY, FLASH_RIM = 22.0, 15.0            # sun strength of the strike's side light and back light at k = 1
KEY_TRAVEL, RIM_TRAVEL = (-0.90, 0.24, -0.34), (0.40, -0.75, -0.53)     # for a bolt on the right; x flips
FLASH_CLOUD = (((16.0, 18.0, 30.0), 2500.0), ((-14.0, -26.0, 27.0), 500.0))   # lights inside the decks
MOON_COLOR = (0.46, 0.60, 1.0)
MOON_RIM_TRAVEL = (0.25, -0.88, -0.40)        # the back moon; island.py's sea trims its reflection of it
HORIZON_GLOW = (0.014, 0.019, 0.030)          # moonlight in the haze on the horizon, toward the moon
SEA_Z = -5.0                                # the island stands this far out of the water
BOLTS = (  # (from, to): forked strikes behind and beside the island
    ((30.0, 96.0, 52.0), (22.0, 78.0, SEA_Z)),
    ((-52.0, 74.0, 50.0), (-38.0, 62.0, SEA_Z)),
    ((10.0, 62.0, 40.0), (40.0, 52.0, SEA_Z)),
)
RAIN_VELOCITY = np.array((1.5, 0.5, -9.0))
INDOORS = (-12.2, 12.2, -0.3, 26.2, 7.0)    # x0, x1, y0, y1, roof: no rain in here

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
    colour = t.n('RGB')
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
    node.outputs[0].default_value = base
    _amb_nodes.append((node, base, gain))
    return node.outputs[0]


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


def setup_world(scene=None):
    """Layered storm cloud seen from anywhere, a moon behind it, and a flash value set by set_lightning."""
    scene = scene or bpy.context.scene
    world = scene.world or bpy.data.worlds.new('storm')
    scene.world = world
    t = _World(world)
    direction = t.vmath('NORMALIZE', t.n('TexCoord').outputs['Generated'], (0, 0, 0))
    sep = t.n('SeparateXYZ', None, Vector=direction)
    x, y, z = sep.outputs['X'], sep.outputs['Y'], sep.outputs['Z']
    den = t.math('ADD', t.math('MAXIMUM', z, 0.0), 0.17)
    p = t.n('CombineXYZ', None, X=t.math('DIVIDE', x, den), Y=t.math('DIVIDE', y, den), Z=0.0).outputs[0]
    warp = t.n('TexNoise', None, Vector=p, Scale=0.7, Detail=3.0).outputs['Color']
    pw = t.vmath('ADD', p, t.vmath('MULTIPLY', warp, (1.2, 1.2, 0.0)))
    n1 = t.noise(pw, 0.85, 9.0, 0.62)
    n2 = t.noise(pw, 2.7, 8.0, 0.66)
    d = t.math('ADD', t.math('MULTIPLY', n1, 0.70), t.math('MULTIPLY', n2, 0.30))
    cover = t.ramp(d, 0.43, 0.61)
    thick = t.ramp(d, 0.50, 0.70)

    clear = t.mix(t.ramp(z, 0.0, 0.55), (0.016, 0.023, 0.036), (0.0030, 0.0048, 0.0095))
    cloud = t.mix(thick, (0.030, 0.040, 0.061), (0.0042, 0.0056, 0.0095))
    col = t.mix(cover, clear, cloud)

    # the moon: a halo that leaks through thin cloud and lines its edges
    dm = t.math('MAXIMUM', t.dot(direction, tuple(norm(V(*MOON_DIR)))), 0.0)
    halo = t.math('ADD', t.math('MULTIPLY', t.math('POWER', dm, 55.0), 0.34),
                  t.math('MULTIPLY', t.math('POWER', dm, 7.0), 0.040))
    edge = t.math('MULTIPLY', t.math('MULTIPLY', cover, t.math('SUBTRACT', 1.0, cover)), 4.0)
    through = t.math('MULTIPLY', t.math('SUBTRACT', 1.0, t.math('MULTIPLY', thick, 0.86)),
                     t.math('ADD', 1.0, t.math('MULTIPLY', edge, 1.2)))
    col = t.vmath('ADD', col, t.scale((0.55, 0.69, 1.0), t.math('MULTIPLY', halo, through)))

    # lightning inside the cloud
    k = t.n('Value')
    k.name = 'FLASH'
    k.outputs[0].default_value = 0.0
    where = t.n('CombineXYZ')
    where.name = 'BOLT'
    c = t.math('MAXIMUM', t.dot(direction, where.outputs[0]), 0.0)
    # only the cloud round the bolt lights up; the rest of the sky stays dark so the bolt stands out
    lobe = t.math('ADD', 0.012, t.math('ADD', t.math('MULTIPLY', t.math('POWER', c, 70.0), 0.75),
                                       t.math('MULTIPLY', t.math('POWER', c, 10.0), 0.05)))
    structure = t.math('ADD', 0.30, t.math('MULTIPLY', t.math('MULTIPLY', cover, t.ramp(n2, 0.36, 0.66)), 1.7))
    f = t.math('MULTIPLY', k.outputs[0], t.math('MULTIPLY', lobe, structure))
    col = t.vmath('ADD', col, t.scale((0.55, 0.66, 1.0), f))
    # Haze at the horizon, laid over cloud, moon and lightning alike: the far sea fades to this same colour
    # (fogged), so from the horizon down the sky matches it and the sea's rim cannot show; above, it rises softly
    horizon = t.n('RGB')
    horizon.name = 'HORIZON'      # looked up by name: calling setup_world again frees the old node
    horizon.outputs[0].default_value = (*FOG_NIGHT, 1.0)
    col = t.mix(t.ramp(z, 0.0, 0.11, 1.0, 0.0), col, t.vmath('ADD', horizon.outputs[0], _moon_haze(t, direction)))
    col = t.scale(col, t.ramp(z, -0.28, -0.04, 0.12, 1.0))
    bg = t.n('Background', None, Color=col, Strength=1.0)
    t.surface(bg)
    return world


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


# position, half-size in x and y, vertical scale, density per metre, grid, turn
CLOUDS = (
    # upper deck: the camera drops through it first
    ((-13.0, -37.0, 22.5), 10.0, 8.0, 1.10, 0, 0.3), ((13.5, -34.0, 23.0), 11.0, 8.0, 1.05, 1, 2.2),
    ((-9.5, -23.0, 21.5), 9.0, 6.5, 0.95, 2, 4.0), ((10.0, -19.0, 22.0), 10.0, 7.0, 0.95, 0, 1.4),
    ((-1.0, -9.0, 25.0), 13.0, 7.0, 0.80, 1, 5.1), ((1.2, -39.0, 22.6), 6.0, 4.0, 0.22, 2, 0.9),
    # lower deck: the island appears as we punch out of it
    ((-12.0, -31.0, 15.0), 8.5, 6.0, 1.25, 1, 3.3), ((12.5, -29.0, 15.5), 9.0, 6.0, 1.20, 2, 0.1),
    ((-17.0, -13.0, 16.5), 10.0, 6.5, 0.90, 0, 2.7), ((17.0, -9.0, 15.5), 10.0, 6.5, 0.90, 1, 4.6),
    ((-1.8, -35.0, 15.8), 5.0, 3.0, 0.30, 0, 5.6), ((3.2, -28.5, 13.6), 5.0, 2.6, 0.20, 2, 2.4),
    ((0.6, -31.0, 19.6), 6.0, 3.0, 0.28, 1, 4.2),                      # right across the fall
    # far banks over the sea
    ((-70.0, 60.0, 30.0), 38.0, 14.0, 0.14, 2, 1.1), ((62.0, 85.0, 34.0), 46.0, 16.0, 0.12, 0, 3.9),
    # low scud against the foot of the rock
    ((-27.0, -6.0, -3.8), 11.0, 3.0, 0.20, 1, 0.5), ((27.0, 6.0, -3.6), 13.0, 3.2, 0.18, 2, 2.0),
    ((6.0, 42.0, -2.8), 18.0, 5.0, 0.14, 0, 4.4),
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
    t = mats.Tree('bolt')
    e = t.n('Emission', None, Color=(0.66, 0.74, 1.0, 1), Strength=90.0)
    t.surface(e)
    return t.m


def _jagged(a, b, rng, levels, rough=0.17):
    pts = [np.asarray(a, float), np.asarray(b, float)]
    for _ in range(levels):
        out = [pts[0]]
        for p, q in zip(pts, pts[1:]):
            mid = (p + q) / 2 + rng.normal(0, np.linalg.norm(q - p) * rough, 3) * (1.0, 0.5, 0.45)
            out += [mid, q]
        pts = out
    return np.array(pts)


def _bolt(index, a, b, parent):
    rng = np.random.default_rng(300 + index)
    B = Builder()
    trunk = _jagged(a, b, rng, 7)
    n = len(trunk)
    # Fine, tapering core. The glow comes from the hot core and cloud light.
    v, q, tri = geo.tube(trunk, np.linspace(0.095, 0.034, n), 5)
    B.add(v, q, tri)
    drop = np.subtract(b, a)
    for k in range(6):
        i = int(rng.uniform(0.08, 0.75) * n)
        end = trunk[i] + drop * rng.uniform(0.10, 0.28) + rng.normal(0, 8.0, 3) * (1.0, 0.4, 0.5)
        branch = _jagged(trunk[i], end, rng, 5, 0.2)
        v, q, tri = geo.tube(branch, np.linspace(0.038, 0.005, len(branch)), 4)
        B.add(v, q, tri)
        forks = np.random.default_rng(1817 + 10 * index + k)
        for frac in (0.26, 0.58, 0.73):
            p = branch[int(frac * len(branch))]
            q = p + 0.25 * (end - p) + forks.normal(0, (1.65, 0.55, 1.25))
            vein = _jagged(p, q, forks, 4, 0.24)
            v, faces, tri = geo.tube(vein, np.linspace(0.017, 0.002, len(vein)), 4)
            B.add(v, faces, tri)
    ob = B.object('bolt%d' % index, storm_bolt_mat(), parent, smooth=False)
    ob.visible_diffuse = ob.visible_shadow = False
    ob.hide_render = ob.hide_viewport = True
    return ob


def flash(t, at, length=1.0):
    """Brightness of a strike that lands at film time `at`: a hard hit for one frame, a second flicker, gone.

    `length` stretches the whole strike; at 1.0 it is over in about a third of a second (8 frames).
    """
    d = (t - at) / length
    if d < 0.0 or d > 0.42:
        return 0.0
    v = math.exp(-max(d - 0.042, 0.0) * 16.0)
    if d >= 0.14:
        v += 0.7 * math.exp(-(d - 0.14) * 20.0)
    return min(v, 1.2)


# ---------------------------------------------------------------- rain

@mats.cached
def storm_rain_mat():
    t = mats.Tree('rain')
    a = t.attr('a').outputs['Fac']
    clear = t.n('BsdfTransparent', None, Color=(1, 1, 1, 1))
    wet = t.n('BsdfTranslucent', None, Color=(0.75, 0.82, 0.92, 1))
    lit = t.n('BsdfDiffuse', None, Color=(0.75, 0.82, 0.92, 1))
    both = t.n('MixShader')
    t.set(both, '0', 0.5)
    t.set(both, '1', wet.outputs[0])
    t.set(both, '2', lit.outputs[0])
    glow = t.n('Emission', None, Color=(0.50, 0.62, 0.90, 1), Strength=_value(t, 0.075, 1.5))
    add = t.n('AddShader')
    t.set(add, '0', both.outputs[0])
    t.set(add, '1', glow.outputs[0])
    mix = t.n('MixShader')
    t.set(mix, '0', t.math('MULTIPLY', a, _value(t, 0.34, -0.80)))      # thinner under the hard flash suns
    t.set(mix, '1', clear.outputs[0])
    t.set(mix, '2', add.outputs[0])
    t.surface(mix)
    return t.m


class _Rain:
    """Streaks in a box that wraps around a centre carried with the camera."""

    def __init__(self, name, count, box, width, length, seed, parent):
        rng = np.random.default_rng(seed)
        self.box = np.array(box, float)
        self.base = rng.random((count, 3)) * self.box
        self.speed = rng.uniform(0.86, 1.15, count)
        self.width = width * rng.uniform(0.6, 1.5, count)
        self.length = length * rng.uniform(0.55, 1.45, count)
        self.keep = rng.random(count)
        v = np.zeros((count * 4, 3))
        i = np.arange(count)[:, None] * 4
        quads = i + np.arange(4)[None, :]
        alpha = np.tile((0.15, 0.15, 1.0, 1.0), count)
        self.ob = geo.mesh_obj(name, v, quads, mat=storm_rain_mat(), parent=parent, smooth=False, rest=False,
                               attrs={'a': (alpha, 'FLOAT')})
        self.ob.visible_shadow = self.ob.visible_diffuse = self.ob.visible_glossy = False

    def update(self, t, cam, centre, amount, camera_velocity=(0., 0., 0.)):
        lo = centre - self.box / 2
        velocity = RAIN_VELOCITY * self.speed[:, None]
        # One continuous gust across the shot. Position and shutter direction
        # use the same displacement and its derivative, even across batch boundaries.
        phase = 2.2 * t + self.base[:, 2] * 0.38
        gust = np.zeros_like(velocity)
        gust[:, 0] = 0.44 * np.sin(phase) + 0.21 * np.sin(0.91 * t)
        p = lo + np.mod(self.base + t * velocity + gust - lo, self.box)
        velocity[:, 0] += 0.968 * np.cos(phase) + 0.1911 * np.cos(0.91 * t)
        relative = velocity - np.asarray(camera_velocity)
        axis = norm(relative)
        to = cam - p
        side = norm(np.cross(axis, to)) * self.width[:, None] / 2
        # Preserve the near/far layer's original shutter at terminal speed. During
        # the dive most nearby drops briefly hang in the air alongside the rider.
        tail = p - relative * (self.length / np.linalg.norm(RAIN_VELOCITY))[:, None]
        v = np.stack([tail - side * 0.4, tail + side * 0.4, p + side, p - side], axis=1)
        x0, x1, y0, y1, roof = INDOORS
        inside = (p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > y0) & (p[:, 1] < y1) & (p[:, 2] < roof)
        gone = inside | (np.linalg.norm(to, axis=1) < 1.1) | (p[:, 2] < SEA_Z) | (self.keep > amount)
        v[gone] = v[gone][:, :1, :]
        geo.set_verts(self.ob, v.reshape(-1, 3))


def set_rain(root, t, cam_pos, cam_target=None, amount=1.0, camera_velocity=(0., 0., 0.)):
    parts = _parts[root.name]
    cam = np.array(cam_pos, float)
    fwd = norm(np.array(cam_target, float) - cam) if cam_target is not None else np.array((0.0, 1.0, 0.0))
    for layer, ahead in zip(parts['rain'], (5.5, 20.0)):
        layer.ob.hide_render = layer.ob.hide_viewport = amount <= 0
        if amount > 0:
            layer.update(t, cam, cam + fwd * ahead, amount, camera_velocity)


# ---------------------------------------------------------------- the whole sky

def _sun(name, travel, energy, color, parent, angle=0.03):
    L = bpy.data.lights.new(name, 'SUN')
    L.energy, L.color, L.angle = energy, color, angle
    ob = geo.link(bpy.data.objects.new(name, L), parent=parent)
    ob.rotation_euler = Vector(travel).normalized().to_track_quat('-Z', 'Y').to_euler()
    return ob


def build_sky(parent=None, clouds=True, rain=True):
    root = geo.empty('sky', parent)
    parts = _parts[root.name] = {}
    # moon from front-left onto the facade; a second from behind to rim the roofs, as the halo promises
    _sun('moon_key', (0.42, 0.68, -0.60), 2.3, MOON_COLOR, root)
    _sun('moon_rim', MOON_RIM_TRAVEL, 1.2, (0.55, 0.68, 1.0), root)
    # hard cold suns, aimed by set_lightning; they light surfaces only, never the haze or the clouds
    parts['flash_sun'] = _sun('flash_sun', KEY_TRAVEL, 0.0, (0.66, 0.76, 1.0), root, 0.008)
    parts['flash_back'] = _sun('flash_back', RIM_TRAVEL, 0.0, (0.60, 0.72, 1.0), root, 0.008)
    parts['flash_sun'].visible_volume_scatter = parts['flash_back'].visible_volume_scatter = False
    points = []
    for i, (pos, _) in enumerate(FLASH_CLOUD):
        points.append(light('flash_cloud%d' % i, 'POINT', pos, 0.0, (0.65, 0.74, 1.0), root, size=2.0))
        points[-1].visible_camera = points[-1].visible_glossy = False
    parts['points'] = points
    parts['bolts'] = [_bolt(i, a, b, root) for i, (a, b) in enumerate(BOLTS)]
    parts['clouds'] = _clouds(root) if clouds else []
    parts['rain'] = [_Rain('rain_near', 5200, (11.0, 11.0, 8.0), 0.0016, 0.17, 5, root),
                     _Rain('rain_far', 7000, (36.0, 36.0, 20.0), 0.0042, 0.34, 6, root)] if rain else []
    set_lightning(root, 0.0)
    return root


def set_clouds(root, t, on=True):
    for ob, home in _parts[root.name]['clouds']:
        ob.hide_render = ob.hide_viewport = not on
        ob.location = (home.x + 0.28 * t - 1.2, home.y + 0.06 * t, home.z)


def set_visible(root, on):
    """Hide the moon, clouds and rain for indoor shots (bolts stay under set_lightning)."""
    for ob in [root, *root.children_recursive]:
        if not ob.name.startswith('bolt'):
            ob.hide_render = ob.hide_viewport = not on
        elif not on:
            ob.hide_render = ob.hide_viewport = True


def set_lightning(root, k, bolt=0):
    """k in 0..1.2. Lights the sky, clouds, rain, haze and everything below from the side of bolt `bolt`."""
    parts = _parts[root.name]
    k = float(max(0.0, k))
    a, b = BOLTS[bolt]
    mid = norm((V(*a) + V(*b)) / 2 - V(0.0, -30.0, 10.0))
    world = bpy.context.scene.world
    if world and world.use_nodes and 'FLASH' in world.node_tree.nodes:
        world.node_tree.nodes['FLASH'].outputs[0].default_value = k
        where = world.node_tree.nodes['BOLT']
        for i in range(3):
            where.inputs[i].default_value = float(mid[i])
    for i, ob in enumerate(parts['bolts']):
        ob.hide_render = ob.hide_viewport = not (i == bolt and k > 0.22)
    side = 1.0 if (a[0] + b[0]) > 0 else -1.0
    # side light from the bolt's side, raking the front so sills and quoins throw shadows; back light from the other
    for sun, travel, strength in ((parts['flash_sun'], KEY_TRAVEL, FLASH_KEY),
                                  (parts['flash_back'], RIM_TRAVEL, FLASH_RIM)):
        travel = (travel[0] * side, travel[1], travel[2])
        sun.rotation_euler = Vector(travel).normalized().to_track_quat('-Z', 'Y').to_euler()
        sun.data.energy = strength * k
        sun.hide_render = k <= 0
    for ob, (_, power) in zip(parts['points'], FLASH_CLOUD):
        ob.data.energy = power * k
        ob.hide_render = k <= 0
    colour = (*(FOG_NIGHT + FOG_FLASH * k), 1.0)
    if world and world.use_nodes and 'HORIZON' in world.node_tree.nodes:
        world.node_tree.nodes['HORIZON'].outputs[0].default_value = colour
    for node in _fog_nodes:
        node.outputs[0].default_value = colour
    for node, base, gain in _amb_nodes:
        node.outputs[0].default_value = base * (1.0 + gain * k)


def set_flash(root, t, at, strength=1.0, length=1.0, bolt=0):
    """The whole strike from film time: light, sky and bolt. `strength` dims it, `length` stretches it."""
    envelope = flash(t, at, length)
    set_lightning(root, strength * envelope, bolt)
    _parts[root.name]['bolts'][bolt].hide_render = _parts[root.name]['bolts'][bolt].hide_viewport = envelope <= 0.22
    return strength * envelope
