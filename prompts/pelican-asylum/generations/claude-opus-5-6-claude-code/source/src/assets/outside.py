"""The whole outside, version 3: rock, sea, asylum, grounds, gate, door, lighthouse and storm, and the controls the film uses.
The gate, the sign and the front door stand where island.py put them, so the walk in still fits.

    root = outside.load(path)                                     about 10 s; path is what outside.save wrote
    outside.set_time(root, t, camera, target, outdoors=True)      everything outside at film time t: sea, rain, sky,
                                                                  lightning, lamps, beam, gate, front door, the crash
    outside.set_visible(root, False)                              indoors: all of it out of the picture but KEEP

The storm (sky.py) is part of it: load() and build() make it, or take over the one that is already there."""
from assets.hide import hide as _hide
import gc
import math

import bpy
import numpy as np

import shots

from . import asylum, cliff, crash, geo, grounds, island, night, ocean, site, sky

_p = {}
KEEP = ('entrance', 'door_planks', 'door_iron')         # stays in every picture, so that the rooms stay shut


def build(parent=None, detail='full', sea=True, only=None, over=None, weather=True):
    """over: {'rock': 'low'} builds one part at another detail, for tests."""
    big = detail == 'full'
    of = lambda k: (over or {}).get(k, detail)
    want = lambda k: only is None or k in only
    root = geo.empty('outside', parent)
    parts = _p[root.name] = island._parts[root.name] = dict(lamps=[], rooms=[])
    if want('rock'):
        cliff.build(root, of('rock'))
    if sea and want('sea'):
        parts['sea'] = ocean.Sea(root, of('sea'))
    if want('asylum'):
        parts['rooms'] = asylum.build(root, of('asylum'))['rooms']
        island._front_door(root, parts)
    if want('court'):
        grounds.cobbles(root, big)
        island._gate(root, parts)
        grounds.fence(root)
        grounds.bicycles(root, big)
    if want('fog'):
        night.fog(root)
    if want('land'):
        grounds.graves(root)
        grounds.trees(root, big)
        grounds.grass(root, big)
    if want('light'):
        grounds.lighthouse(root, parts)
        set_beam(root, 1.0)
    for ob in root.children_recursive:                                   # the old gate and door in the new, weathered stone
        if ob.name.startswith(('gate_stone', 'door_stone')):
            ob.data.materials.clear()
            ob.data.materials.append(asylum.stonework())
    _ready(root, weather, want('court'), want('asylum'))
    gc.collect()
    return root


def _ready(root, weather, court, roofs):
    """What a build and a load both need once the solid things stand: the clocks in their materials, and the weather."""
    parts = _p[root.name]
    if court:
        parts['cards'] = night.cards(root)
        parts['halos'] = [night.wisps().node_tree.nodes['HALO%d' % i] for i in range(len(night.HALOS))]
    seen = {s.material for ob in root.children_recursive if ob.type != 'EMPTY' for s in ob.material_slots if s.material}
    parts['clocks'] = [n for m in seen if m.node_tree for n in m.node_tree.nodes if n.name.startswith('TIME')]
    _clear_glass(parts['lamps'])
    if court:
        parts['crash'] = crash.Crash(root)
    if not weather:
        return
    live = [ob for ob in bpy.data.objects if ob.name in sky._parts and ob.name.startswith('sky')]
    if not live:
        sky.setup_world(bpy.context.scene)
        live = [sky.build_sky()]
        night.light(live[0])
    parts['sky'] = live[0].name
    if court:
        parts['court_moon'] = night.court_moon(live[0], root)
    parts['break_moon'] = night.break_moon(live[0])
    night.light(live[0])                                                 # again, now that there is a sea to spare
    night.only_sea()
    if roofs:
        parts['blow'] = night.RoofMist(root)


def _clear_glass(lamps):
    """Each lantern is lit by a soft ball of light nobody should see; without this its panes mirror the ball as big white discs."""
    c = bpy.data.collections.get('panes_not_lit') or bpy.data.collections.new('panes_not_lit')
    for ob in bpy.data.objects:
        if ob.type == 'MESH' and '_panes' in ob.name and ob.name not in c.objects:
            c.objects.link(ob)
            c.collection_objects[-1].light_linking.link_state = 'EXCLUDE'
    for lamp, _, _ in lamps:
        lamp.light_linking.receiver_collection = c


set_gate, set_front_door, set_beam = island.set_gate, island.set_front_door, island.set_beam


def set_rainfall(root, t):
    """The clocks in the materials: rings on the puddles, water running down the walls, the drifting fog."""
    for node in _p[root.name]['clocks']:
        node.outputs[0].default_value = t


def set_splash(root, since, pos=None):
    """The crash, `since` seconds after it; before it (or 100) there is nothing."""
    if 'crash' in _p[root.name]:
        _p[root.name]['crash'].update(since)


def set_sea(root, t):
    """Costs about two seconds, so the same moment is not made twice."""
    parts = _p[root.name]
    if 'sea' in parts and parts.get('sea_at') != t:
        parts['sea'].update(t)
        parts['sea_at'] = t


def _hides_sea(eye):
    """Down in the forecourt or the porch: walls, building and cliff head hide the water."""
    fc = site.FORECOURT
    return eye[2] < 5.0 and abs(eye[0]) < 24.0 and fc['y0'] + 1.0 < eye[1] < 4.0


def set_visible(root, on):
    """Take the outside and its weather out of the picture, but for the inside of the front wall."""
    parts = _p[root.name]
    tops = [root] + [bpy.data.objects[parts['sky']]] * ('sky' in parts)
    for ob in [q for top in tops for q in (top, *top.children_recursive)]:
        if ob.name.startswith(KEEP):
            continue
        if not on:
            if 'was' not in ob:
                ob['was'] = int(ob.hide_render)
            sky.put_away(ob, True)
        elif 'was' in ob:
            _hide(ob, bool(ob['was']))
            del ob['was']


# What a lens down in the forecourt cannot see: the water and all that hangs over it, the rock, the lighthouse.
UNSEEN = ('sea', 'spray', 'mist', 'haze_bank', 'rock', 'lh_', 'boulder', 'lighthouse', 'roof_mist')
CHEAP = True                                                            # False: all of it stays, to compare


def _court(root, t, on):
    """For a lens down in the forecourt: what it cannot see is put away, the fog is cards, and there is a moon on the birds."""
    parts = _p[root.name]
    if parts.get('court') != on:
        parts['court'] = on
        for ob in root.children_recursive:
            if ob.name.startswith(UNSEEN) and ob.type != 'LIGHT':
                sky.put_away(ob, on)
        if 'cards' in parts:
            sky.put_away(parts['cards'], not on)
    if 'court_moon' in parts:
        k = 1.0 - float(geo.smoothstep(10.2, 11.5, t)) if on else 0.0
        for lamp, full in zip(parts['court_moon'], (RIM, RAIN_LIT)):
            sky.put_away(lamp, k <= 0)
            sky.tell(lamp.data, 'energy', k * full)
    if 'break_moon' in parts:
        k = BREAK * float(geo.smoothstep(55.8, 56.7, t) * (1 - geo.smoothstep(58.75, 59.0, t)))
        sky.put_away(parts['break_moon'], k <= 0)
        sky.tell(parts['break_moon'].data, 'energy', k)


RIM, RAIN_LIT, BREAK = 6.0, 2.0, 2.2


def set_time(root, t, camera_position, camera_target, outdoors=True, camera_velocity=(0., 0., 0.), flash=1.0, rain=1.0):
    """The whole outside as it is at film time t. Pure function of what it is given.

    camera_velocity: metres a second, for the slant of the rain past a moving lens. flash, rain: 0 takes them away.
    Indoors only the doors move; put the outside away with set_visible or its collection."""
    parts, T = _p[root.name], shots.T
    last = t >= T['fall_2']                                              # the last scene: gate and door are shut again
    set_visible(root, outdoors)
    if parts.get('leaves'):
        set_gate(root, 0.0 if last else shots.gate_swing(t) / 87.0)
    if parts.get('doors'):
        set_front_door(root, shots.front_swing(t) / 91.0 if outdoors and not last else 0.0)
    if not outdoors:
        return
    low = CHEAP and _hides_sea(camera_position)
    if not low:
        set_sea(root, t)
    _court(root, t, low)
    set_rainfall(root, t)
    set_lamps(root, t)
    if 'beam' in parts:
        much = 0.0 if low else beam_shows(t)
        set_beam(root, beam_angle(t), much > 0)
        sky.tell(grounds.beam_mat().node_tree.nodes['BEAM'].outputs[0], 'default_value', much)
    set_splash(root, 100.0 if last else t - T['crash'])
    if 'blow' in parts and not low:
        parts['blow'].update(t)
    if 'sky' in parts:
        S = bpy.data.objects[parts['sky']]
        if not low:                                                      # the film may have borrowed the key for the walk in
            for ob in S.children:
                if ob.name.startswith('moon_key'):
                    night.spare_sea(ob)
                elif ob.name.startswith('sea_moon'):                     # its glitter would outshine the last strike
                    sky.tell(ob.data, 'energy', 0.75 - 0.40 * float(geo.smoothstep(55.0, 56.5, t)))
        sky.set_clouds(S, t, not low)
        at = max([T[q['at']] for q in sky.STRIKES if T[q['at']] <= t + 0.004], default=T['lightning_1'])
        sky.set_flash(S, t, at, flash)
        thin = 1.0 - 0.35 * float(geo.smoothstep(55.6, 56.4, t) * (1 - geo.smoothstep(58.8, 59.3, t)))      # it eases off while the moon is out
        sky.set_rain(S, t, camera_position, camera_target, rain * thin, camera_velocity)


def beam_angle(t):
    """Two beams, once round in fourteen seconds. Laid for the last ride, where they sweep the sea to the left of the bird."""
    return (1.20 + (t - 3.85) * math.tau / 14.0) if t < 30.0 else (2.86 + (t - 55.1) * math.tau / 14.0)


def beam_shows(t):
    """How much of the shafts can be seen. None in the first ride: the lighthouse stands right behind the pair there, and
    whichever way they pointed they would come out of the bird. In the last ride they come up once it is clear of them."""
    return 0.0 if t < 30.0 else float(geo.smoothstep(56.8, 57.4, t))


def set_lamps(root, t):
    """Bad mains. Most lamps dip now and then; one window stutters all night."""
    def dips(i, odds):
        x = math.sin((int(t * 12) + i * 37) * 91.7) * 4375.85
        return (x - math.floor(x)) < odds

    for i, (lamp, bulb, power) in enumerate(_p[root.name]['lamps']):
        k = 0.25 if dips(i, 0.07 if i == 2 else 0.012) else 1.0
        for name, halo in zip(('gate_lamp-1', 'gate_lamp1', 'door_lamp'), _p[root.name].get('halos', ())):
            if lamp.name.startswith(name):
                sky.tell(halo.outputs[0], 'default_value', k)
        sky.tell(lamp.data, 'energy', power * k)
        sky.put_away(bulb, k < 1.0)
    for i, (lamp, power) in enumerate(_p[root.name]['rooms']):
        sky.tell(lamp.data, 'energy', power * (0.12 if dips(i + 11, 0.42 if i == 2 else 0.02) else 1.0))


# ------------------------------------------------------------------ saved once, loaded in seconds

def save(root, path):
    """Everything but the sea, which moves, into a file of its own."""
    parts = _p[root.name]
    for (lamp, bulb, power) in parts['lamps']:
        lamp['power'], lamp['bulb'] = power, bulb.name
    for i, (lamp, power) in enumerate(parts['rooms']):
        lamp['room'], lamp['power'] = i, power
    for kind in ('leaves', 'doors'):
        for hinge, sx in parts.get(kind, ()):
            hinge['hinge'], hinge['side'] = kind, sx
    if 'beam' in parts:
        parts['beam']['beam'] = 1
        for c in parts['cones']:
            c['cone'] = 1
    root['outside'] = 1
    made = ('sea', 'spray', 'mist', 'crash', 'roof_mist')                  # these move, and are made again by load()
    keep = {ob for ob in root.children_recursive if not ob.name.startswith(made)}
    bpy.data.libraries.write(path, {root, *keep}, compress=False, fake_user=False)


def load(path, parent=None, sea='full', weather=True):
    """sea: 'full', 'mid' or None. weather: make the sky, the lightning and the rain too (or take over the ones there are)."""
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = list(src.objects)
    old = [ob for ob in dst.objects if ob is not None]
    root = next(ob for ob in old if ob.get('outside'))
    for ob in old:
        bpy.context.scene.collection.objects.link(ob)
    root.parent = parent
    parts = _p[root.name] = island._parts[root.name] = dict(lamps=[], rooms=[], leaves=[], doors=[], cones=[])
    for ob in old:
        if 'bulb' in ob:
            parts['lamps'].append((ob, bpy.data.objects[ob['bulb']], ob['power']))
        elif 'room' in ob:
            parts['rooms'].append((ob, ob['power']))
        elif 'hinge' in ob:
            parts[ob['hinge']].append((ob, ob['side']))
        elif 'beam' in ob:
            parts['beam'] = ob
        elif 'cone' in ob:
            parts['cones'].append(ob)
    parts['rooms'].sort(key=lambda r: r[0]['room'])
    names = [ob.name for ob in old]
    for ob in [ob for ob in old if ob.name.startswith('splash')]:       # files saved before crash.py had one
        bpy.data.objects.remove(ob)
    sky.adopt({s.material for ob in root.children_recursive if ob.type != 'EMPTY' for s in ob.material_slots if s.material})
    for cone in parts['cones']:                                          # the beam's stuff from the code, so it can change without a new file
        cone.data.materials[0] = grounds.beam_mat()
    if sea:
        parts['sea'] = ocean.Sea(root, sea)
    _ready(root, weather, any(n.startswith('cobbles') for n in names), any(n.startswith('slates') for n in names))
    return root
