"""The whole film in Blender: every finished part, posed from a frame number alone.

    B="blender -b --factory-startup --python-exit-code 1 --python film/build.py --"
    $B --from 48 --to 144 --outdir film/frames   (--to is exclusive; frames before 48 and from 1428 are 2D)
    $B --frames 132,187,1142 --outdir out --res 1280x720
        [--samples 160] [--threshold 0.03] [--legs long|short] [--haze] [--keep-exr] [--overwrite]
    $B --dry --frames 132,187                              pose and time it, render nothing, no GPU
    $B --preview --frames 132 --outdir out                 CPU point splat of what is in the picture
    $B --check --from 48 --to 1440 --step 3                geometry checks, render nothing
    $B --digest --frames 192,132 --outdir out              state of each frame, to compare two processes

Timing, camera, events and layout come from shots.py; what only the film needs from film/stage.py. Every
frame is set from its time alone and every cache that remembers the last pose is cleared first, so a chunk
of frames in its own process gives the same pixels as one long run.

The birds and the rooms are their owners' (assets/); the two in the cell are built as stills/bird.py builds
them. The film adds only what none of them does: the stoop and the watching outdoors, the bicycle held while
it is wheeled, and the second falling card.
"""
import argparse
import math
import os
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage  # noqa: E402  (also puts the project root on sys.path)
from stage import shots, smooth, lerp, window  # noqa: E402

from assets import (bike, cell, corridor, dayroom, door, island, motion, props, render, sky,  # noqa: E402
                    transform)
from mathutils import Euler  # noqa: E402
from assets.geo import V  # noqa: E402
from assets.jacket import BOUND_SHAPE, Inmate, OldJacket  # noqa: E402
from assets.orderly import Orderly  # noqa: E402
from assets.pelican import STAND, Pelican  # noqa: E402
from assets.poses import LOITER  # noqa: E402

T = shots.T
FPS = shots.FPS
# name: (seed, level of detail). The rocker is at full detail: the camera goes into its eye.
PATIENTS = dict(arguer=(5, 1), spoonist=(9, 1), pedaller=(13, 1), counter=(17, 1), rocker=(19, 0))

# the lamps of the two macro eyes, as stills/bird.py macro() has them: name, (right, up, back toward the
# camera) from the eye in metres, watts, colour, size
MACRO = (('key', (-0.20, 0.18, 0.12), 0.80, props.WARM, 0.07),
         ('fill', (0.28, -0.02, 0.16), 0.16, (0.72, 0.82, 1.0), 0.20),
         ('rim', (0.16, 0.20, -0.14), 0.45, props.MOON, 0.06))
SEE_THROUGH = ('haze', 'rain', 'cloud', 'beam', 'glass', 'pane', 'bolt')
# The walk in. The open gate leaf, pillar and sign board (to about frame 268), then the front door's jamb and wall
# (from about 292), come between one bird at a time and the moon, and the lamps behind them are screened too, so
# that bird went black. Over these frames part of the moonlight that is cut off still reaches the three birds, and
# nothing else: first frame, end (exclusive), frames to ramp in, frames to ramp out, share that gets through.
MOON_LIFT = (212, 340, 10, 16, 0.68)
# what a framing subject is made of (objects that may be "in front of" its point)
OWN = dict(flat=('xf',), rider=('xf', 'rider', 'bike'), ours=('ours',), party=('ours', 'bike', 'orderly'),
           strapped=('jacket',), inmate=('inmate',), bound=('jacket', 'inmate'),
           eyeB=('jacket',), eyeR=('rocker',), spoons=('spoonist', 'spoon', 'dayroom'), fall2=('xf',))


def turn(a, b, k):
    """From heading a to heading b the short way, degrees."""
    return a + ((b - a + 180.0) % 360.0 - 180.0) * k


def fresh(bird):
    """Forget what was posed before, so a frame does not depend on the one before it."""
    bird._last_M = None
    if bird.hand_obs:
        bird._held = np.full_like(bird._held, np.inf)


def put(bird, state):
    fresh(bird)
    motion.apply(bird, dict(state, pose=dict(STAND, **state['pose'])))


def head_of(state):
    return tuple(motion.to_world(state, state['pose']['head']))


def eye_is_at(state, eye, facing):
    """Is the left eye of a posed bird at `eye`, looking along `facing` degrees?"""
    at, axis = motion.eye_position(state['pose'], 1)
    h, f = math.radians(state['heading']), math.radians(facing)
    out = (math.cos(h) * axis[0] - math.sin(h) * axis[1], math.sin(h) * axis[0] + math.cos(h) * axis[1])
    return (np.linalg.norm(motion.to_world(state, at) - np.array(eye)) < 0.03
            and out[0] * math.cos(f) + out[1] * math.sin(f) > 0.9)


def setup_scene(res, samples, threshold, gpu=True):
    """Call once, on an empty file, before Film()."""
    render.clear()
    sc = bpy.context.scene
    if gpu:
        render.setup(res[0], res[1], samples, threshold)
        sky.render_tweaks(sc, fast=False)
    else:
        sc.render.engine = 'CYCLES'
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.use_persistent_data = False


class Film:
    def __init__(self, legs='long', haze=False):
        self.reach_legs = legs == 'long'
        sc = bpy.context.scene
        self.groups = {}
        started = time.time()
        sky.setup_world(sc)
        # the front door and the wall round it stay in every shot, so rooms stay shut (as island.set_visible)
        self.land = self._group('island', lambda: island.build_island(haze=haze),
                                keep=('entrance', 'door_planks', 'door_iron'))
        self.storm = self._group('sky', sky.build_sky)
        self.hall = self._group('corridor', self._corridor)
        self.celldoor = self._group('door', door.build_cell_door)
        self.day = self._group('dayroom', dayroom.build_dayroom)
        self.iso = self._group('cell', cell.build_isolation)

        self.ours = self._group('ours', lambda: Pelican('ours', pose=dict(LOITER), seed=3, sprawl=True))
        self.orderlies = self._group('orderlies', self._orderlies)
        # the two of the cell, as the bird owner's stills build them
        self.jacket = self._group('jacket', lambda: Pelican(
            'jacket', pose=motion.strapped(T['eye_match'])['pose'], garment=OldJacket, beak_strap=True, seed=29,
            scruff=1.8, closeup=True, shape=BOUND_SHAPE))
        self.inmate = self._group('inmate', Inmate)
        self.patients = self._group('patients', lambda: {
            name: Pelican(name, pose=dict(getattr(motion, name)(30.0)['pose']), seed=seed, lod=lod,
                          closeup=name == 'rocker')
            for name, (seed, lod) in PATIENTS.items()})
        for who, state, eye, facing in (
                ('rocker', motion.rocker(T['eye_match']), shots.EYE_R, shots.EYE_R_FACING),
                ('bound one', motion.strapped(T['eye_match']), shots.EYE_B, shots.EYE_B_FACING)):
            if not eye_is_at(state, eye, facing):
                print('NOTE the eye match is off: the %s is not looking from where shots.py has its eye' % who)
        self.hidden_clouds = None
        self.macro = self._group('macro', lambda: [
            (props.light('macro_' + name, 'AREA', (0.0, 0.0, 0.0), watts, color, size=size), offset, watts)
            for name, offset, watts, color, size in MACRO])

        self.rider = self._group('rider', lambda: motion.rider_bird(reach=self.reach_legs))
        self.bike = self._group('bike', self._bike)
        self.xf = self._group('xf', lambda: transform.build_transform(self.rider, self.bike))
        real = transform.transform_of(self.xf).real
        self.gates = [m for ob in real for m in ob.modifiers if m.name.startswith('gate')]

        self.cam = render.camera((0.0, -10.0, 2.0), (0.0, 0.0, 2.0), 45.0, fstop=2.8, name='film_cam')
        loose = [o.name for o in sc.collection.objects
                 if o.type != 'EMPTY' and o != self.cam and not o.name.startswith(('entrance', 'door_', 'splash'))]
        if loose:
            print('NOTE objects in no group (always in the picture): %s%s' % (loose[:12], ' ...' if len(loose) > 12
                                                                              else ''), flush=True)
        self.moon_lift = self._moon_lift()
        self.fall_lights = self._rider_lights()
        print('built in %.0f s, %d objects' % (time.time() - started, len(sc.objects)), flush=True)

    # ------------------------------------------------------------ building

    def _group(self, name, make, keep=()):
        """Build something and gather what it added into a collection that can be taken out of the picture
        without touching the hide flags the parts' own set functions use."""
        had = set(bpy.data.objects)
        made = make()
        col = bpy.data.collections.new('film_' + name)
        bpy.context.scene.collection.children.link(col)
        for ob in [o for o in bpy.data.objects if o not in had]:        # by name: the same in every process
            if ob.type == 'EMPTY' or ob.name.startswith(keep or ('\0',)):
                continue
            for c in list(ob.users_collection):
                c.objects.unlink(ob)
            col.objects.link(ob)
        self.groups[name] = col
        return made

    def _corridor(self):
        hall = corridor.build_corridor()
        # Diffuse skylight through the open entrance. The jamb screens the hard moon
        # just as the left orderly crosses it, before the first pendant lights its coat.
        bounce = props.light('threshold_sky', 'AREA', (-0.48, 0.24, 1.82), 6.5,
                             (0.53, 0.68, 1.0), hall, target=(-0.45, 2.15, 0.92), size=1.08)
        bounce.data.shape, bounce.data.size_y = 'RECTANGLE', 1.56
        bounce.visible_camera = bounce.visible_glossy = False
        return hall

    def _orderlies(self):
        out = {}
        for name, kind in (('orderly_a', 'a'), ('orderly_b', 'b')):
            o = out[name] = Orderly(kind, name=name)
            for side in (1, -1):
                # the reaching wing takes its colours from its first shape: make it here, always the same
                o.reach(side, V(0.5, side * 0.35, 0.6))
                o.reach(side, None)
        return out

    def _bike(self):
        had = set(bpy.data.objects)
        root = bike.build_bike()
        for ob in [o for o in bpy.data.objects if o not in had]:
            if ob.data and ob.data.users > 1:                           # chain links share meshes; the
                ob.data = ob.data.copy()                                # transform writes on each one
        return root

    def _rider_lights(self):
        # The long, cool break in the cloud and the warmer reflection from the lit
        # courtyard are broad sources. Restrict them to the rider and metalwork so
        # they never sweep over the building or light the paper as the camera falls.
        receivers = bpy.data.collections.new('fall_receivers')
        for name in ('rider', 'bike'):
            for ob in self.groups[name].objects:
                if ob.type in ('MESH', 'CURVES'):
                    receivers.objects.link(ob)
        for entry in receivers.collection_objects:
            entry.light_linking.link_state = 'INCLUDE'
        rig = []
        for name, offset, size, power, color in stage.FALL_LIGHTS:
            ob = props.light(name, 'AREA', offset, 0.0, color, target=(0, 0, 0), size=size[0])
            ob.data.shape, ob.data.size_y = 'RECTANGLE', size[1]
            ob.light_linking.receiver_collection = receivers
            ob.visible_camera = ob.visible_volume_scatter = False
            ob.hide_render = ob.hide_viewport = True
            rig.append((ob, offset, power))
        return rig

    def _light_fall(self, t, segment):
        fade = stage.fall_light_level(t) if segment == 'A' else 0.
        for ob, offset, watts in self.fall_lights:
            ob.hide_render = ob.hide_viewport = not fade
            ob.data.energy = watts * fade
            if fade:
                # Follow the fall in world axes. The bicycle turns through the light.
                target = Vector(shots.fall(t)[0])
                ob.location = target + Vector(offset)
                props.aim(ob, target)

    def _moon_lift(self):
        """Two copies of the moon that light only the three birds of the walk in, hidden outside MOON_LIFT: one
        shadowed by everything, one shadowed by the birds alone. Inside it moon_key leaves the three to them, so a
        bird in the open gets exactly the moon it had."""
        moon = bpy.data.objects['moon_key']
        birds = [ob for name in ('ours', 'orderlies') for ob in self.groups[name].objects]

        def linking(name, state):
            col = bpy.data.collections.new(name)
            for ob in birds:
                col.objects.link(ob)
            for entry in col.collection_objects:
                entry.light_linking.link_state = state
            return col

        only_birds, all_but_birds = linking('only_birds', 'INCLUDE'), linking('all_but_birds', 'EXCLUDE')
        copies = []
        for name, blockers in (('moon_birds', None), ('moon_birds_unblocked', only_birds)):
            lamp = moon.copy()
            lamp.data = moon.data.copy()
            lamp.name = name
            bpy.context.scene.collection.objects.link(lamp)
            lamp.light_linking.receiver_collection = only_birds
            lamp.light_linking.blocker_collection = blockers
            lamp.hide_render = lamp.hide_viewport = True
            copies.append(lamp)
        return moon, all_but_birds, copies

    def _lift_moon_shadow(self, f):
        first, end, rise, fall, full = MOON_LIFT
        share = full * smooth(first - 1, first + rise, f) * (1 - smooth(end - 1 - fall, end, f))
        moon, all_but_birds, copies = self.moon_lift
        moon.light_linking.receiver_collection = all_but_birds if share else None
        for lamp, k in zip(copies, (1 - share, share)):
            lamp.hide_render = lamp.hide_viewport = not share
            lamp.data.energy = moon.data.energy * k

    # ------------------------------------------------------------ one moment

    def apply(self, f, segment=None):
        """Set the scene for frame f. segment is shots.segment_of unless forced (the eye dissolve takes
        both 'A' and 'B')."""
        t = f / FPS
        segment = segment or stage.segment(t)
        pos, target, lens = stage.camera(t, segment)
        self.exposure = stage.exposure(t, pos, segment)
        vis = stage.visible(t, segment, pos)
        for name, col in self.groups.items():
            col.hide_render = col.hide_viewport = name not in vis
        self.vis = vis
        outdoors = 'island' in vis

        self._weather(t, segment, outdoors, pos, target)
        corridor.set_corridor(self.hall, t, eye=pos)
        dayroom.set_dayroom(self.day, t)
        cell.set_isolation(self.iso, t)
        door.set_cell_door(self.celldoor, t, segment)
        self._ride(t, segment, pos)
        states = self._party(t, segment) if segment in ('A', 'B') and t >= T['front_door_open'] else {}
        if 'patients' in vis:
            for name in PATIENTS:
                states[name] = getattr(motion, name)(t)
                put(self.patients[name], states[name])
        self.states = states
        self._lift_moon_shadow(f)
        self._light_fall(t, segment)
        self._light_eye(pos, segment)
        self._aim(t, segment, pos, target, lens)
        bpy.context.view_layer.update()
        return t

    def _weather(self, t, segment, outdoors, pos, target):
        a = segment == 'A'
        island.set_gate(self.land, shots.gate_swing(t) / 87.0)
        # shut while the interiors are out of the picture altogether
        island.set_front_door(self.land, shots.front_swing(t) / 91.0 if outdoors and segment != 'C' else 0.0)
        island.set_sea(self.land, t)
        island.set_rainfall(self.land, t)
        island.set_lamps(self.land, t)
        island.set_beam(self.land, 3.55 + 0.9 * t)
        island.set_splash(self.land, t - T['crash'] if a else 100.0)
        if segment == 'C' and self.hidden_clouds is None:
            self.hidden_clouds = self._clouds_in_the_way()
        # Preserve the banks behind the roof during the low gate reveal and second flash.
        sky.set_clouds(self.storm, t, on=outdoors and (pos[2] > 6.0 or t < T['walk'] + 0.65))
        if segment == 'C':
            for ob in self.groups['sky'].objects:
                if ob.name in self.hidden_clouds:
                    ob.hide_render = ob.hide_viewport = True
        at, strength = stage.flash(t)
        sky.set_flash(self.storm, t, at, strength if outdoors else 0.0)
        drift = stage.camera_velocity(t) if a and outdoors else (0., 0., 0.)
        sky.set_rain(self.storm, t, pos, target, 1.0 if outdoors and t > T['tab_close'] + 0.1 else 0.0,
                     camera_velocity=drift)

    def _light_eye(self, pos, segment):
        eye, strength = stage.macro(pos, segment)
        if not strength:                                    # its collection is out of the picture
            return
        eye = np.array(eye, float)
        ahead = eye - np.array(pos, float)
        ahead /= np.linalg.norm(ahead)
        right = np.cross(ahead, (0.0, 0.0, 1.0))
        right /= np.linalg.norm(right)
        up = np.cross(right, ahead)
        for lamp, (r, u, back), watts in self.macro:
            at = eye + right * r + up * u - ahead * back
            lamp.location = at
            lamp.rotation_euler = Vector(eye - at).to_track_quat('-Z', 'Y').to_euler()
            lamp.data.energy = watts * strength

    def _clouds_in_the_way(self):
        """The clouds that would come between the lens and the second card, or hide the island under it, at
        any time of that shot. Worked out over the whole shot, so none pops in or out during it."""
        meter, out = Clouds(self), set()
        for u in np.arange(T['fall_2'], T['loop'], 0.25):
            sky.set_clouds(self.storm, float(u), on=True)
            bpy.context.view_layer.update()
            pos = stage.camera(float(u), 'C')[0]
            for point, limit in ((shots.fall2(float(u))[0], 0.05), ((0.0, shots.GATE_Y, 1.0), 0.35)):
                out |= {name for name, depth in meter.depth(pos, point)[1] if depth > limit}
        print('second fall: clouds taken out of the way: %s' % (', '.join(sorted(out)) or 'none'), flush=True)
        return out

    # ------------------------------------------------------------ the rider, the card, the bicycle

    def _ride(self, t, segment, eye):
        a = segment == 'A'
        xf, wheels = self.xf, self.bike
        falling = a and T['fall_start'] <= t < T['crash']
        gated = a and T['fall_start'] <= t < T['transform_end']
        for m in self.gates:
            m.show_render = m.show_viewport = gated
        if segment == 'C':
            self._second_card(t, eye)
            return
        if falling:
            p, spin, k, _ = stage.card_place(t)
            xf.location, xf.rotation_euler, xf.scale = p, (0.0, math.radians(spin), 0.0), (k,) * 3
            wheels.location, wheels.rotation_euler, wheels.scale = (0, 0, 0), (0, 0, 0), (1, 1, 1)
        else:
            xf.location, xf.rotation_euler, xf.scale = (0, 0, 0), (0, 0, 0), (1, 1, 1)
        if not a:
            return
        if falling and t >= T['transform']:
            theta = bike.THETA0 + stage.pedal(t)
            bike.set_bike(wheels, theta, 0.0, 0.0)
            fresh(self.rider)
            self.rider.pose(**motion.rider(t, theta, reach=self.reach_legs,
                                           panic=smooth(T['transform_end'], T['transform_end'] + 0.35, t)))
            bpy.context.view_layer.update()
            motion.hold_bars(self.rider, wheels)
        if gated:
            transform.set_transform(self.xf, shots.transform_amount(t), frame=stage.card_frame(t),
                                    gain=2.0 ** -self.exposure)
        if t >= T['crash']:
            b = shots.bike(t)
            wheels.location = b['pos']
            wheels.rotation_euler = (math.radians(b['roll']), math.radians(b['spin']), math.radians(b['heading']))
            wheels.scale = (b['scale'],) * 3
            theta = bike.THETA0 + stage.pedal(T['crash'])
            roll = shots.bike_roll(t) / (bike.R * b['scale']) - bike.GEARING * (theta - bike.THETA0)
            bike.set_bike(wheels, theta, roll, b['bent'])

    def _second_card(self, t, eye):
        """The drawing that falls after the slam: the whole of it flat, frightened, pedalling, tipped to
        face the lens."""
        centre, spin, size = shots.fall2(t)
        to = Vector(eye) - Vector(centre)
        turned = (-math.atan2(to.z, math.hypot(to.x, to.y)), math.radians(spin), 0.0)
        k = shots.BIRD * size / shots.PAIR_SIZE
        self.xf.rotation_euler, self.xf.scale = turned, (k,) * 3
        self.xf.location = Vector(centre) - Euler(turned, 'XYZ').to_matrix() @ (Vector(shots.RIDER_CENTRE) * k)
        transform.set_transform(self.xf, 0.0, frame=stage.second_frame(t), gain=2.0 ** -self.exposure)

    # ------------------------------------------------------------ ours and the orderlies

    def _party(self, t, segment):
        states = motion.party(t)
        a = segment == 'A'
        ours = states['ours']
        if t < T['crash'] + 0.45:                       # thrown from the wreck to where it is hauled up
            k = smooth(T['crash'], T['crash'] + 0.45, t)
            w = shots.WRECK
            ours = states['ours'] = dict(ours, x=lerp(w[0], ours['x'], k), y=lerp(w[1], ours['y'], k),
                                         z=ours['z'] + 0.4 * math.sin(math.pi * k),
                                         heading=turn(0.0, ours['heading'], k))
        if a and t >= T['crash']:
            put(self.ours, ours)
        if not a:       # asked for by name: the dissolve draws the cell before party() has anyone in it
            states['inmate'], states['strapped'] = motion.inmate(t), motion.strapped(t)
            put(self.inmate, states['inmate'])
            put(self.jacket, states['strapped'])
        for name in ('orderly_a', 'orderly_b'):
            self._orderly(name, states[name], t, a, ours)
        return states

    def _orderly(self, name, st, t, a, ours):
        """motion.party's walk and, in the cell, all it does there. Outdoors this adds the stoop to haul it up,
        the turn to watch it once stopped, and the wing on the bicycle."""
        first = name == 'orderly_a'
        if a:
            p = dict(STAND, **st['pose'])
            haul = window(t, T['haul'] - 0.5, T['haul_end'] + 0.3, 0.5)             # stoop and lift
            if haul:
                p['pitch'] += 0.28 * haul
                p['head_pitch'] += 0.25 * haul
                for key, dx, dz in (('head', 0.08, -0.16), ('neck1', 0.03, -0.07), ('neck2', 0.06, -0.12)):
                    x, y, z = p[key]
                    p[key] = (x + dx * haul, y, z + dz * haul)
            watch = smooth(T['arrive'] + 0.4, T['arrive'] + 1.6, t)
            if watch:                                       # stopped, they watch it and not the room
                p = motion.look(p, st, head_of(ours), watch)
            st['pose'] = p
        o = self.orderlies[name]
        fresh(o.bird)
        o.apply(st)
        if first and a and T['bike_take'] - 0.2 <= t < T['bike_drop'] + 0.3:
            point = np.array(bike.anchor(self.bike, 'saddle')) + (0.0, 0.0, 0.03)
            if self._within(st, 1, point):
                o.reach(1, motion.to_local(st, point))

    @staticmethod
    def _within(st, side, point, span=0.95):
        shoulder = motion.to_world(st, (0.12, side * 0.15, 0.50))
        return float(np.linalg.norm(np.asarray(point) - shoulder)) < span

    # ------------------------------------------------------------ camera

    def subject(self, name, t):
        """World point of a framing subject (shots.SUBJECTS) at the moment just applied, or None for a name
        this does not know or a bird that is not there."""
        st = self.states

        def head(*who):
            heads = [head_of(st[w]) for w in who if w in st]
            return tuple(np.mean(heads, axis=0)) if len(heads) == len(who) else None

        if name in ('flat', 'rider') and t < T['crash']:
            return stage.card_place(t)[3]
        if name in ('ours', 'flat', 'rider'):
            return head('ours')
        if name == 'party':
            return tuple(motion.to_world(st['ours'], (0.1, 0.0, 0.75))) if 'ours' in st else None
        if name == 'bound':
            return head('strapped', 'inmate')
        if name in ('strapped', 'inmate') or name in PATIENTS:
            return head(name)
        if name == 'spoons':
            return (6.6, 12.85, 0.85)
        for card, side, y, _ in shots.CARDS:
            if card == name:
                return (side * shots.CARD_X, y - 0.02, shots.CARD_Z)
        if name == 'eyeR':
            return tuple(shots.EYE_R)
        if name == 'eyeB':
            return tuple(shots.EYE_B)
        if name == 'fall2':
            return shots.fall2(t)[0]
        return None

    def _aim(self, t, segment, pos, target, lens):
        cam = self.cam
        pos, target = Vector(pos), Vector(target)
        cam.location = pos
        cam.rotation_euler = (target - pos).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        forward = (target - pos).normalized()
        total = share = 0.0
        for name, weight in stage.focus(t):
            if name in ('eyeR', 'eyeB'):                     # each side of the dissolve focuses on its own eye
                name = dict(A='eyeR', B='eyeB').get(segment, name)
            point = self.subject(name, t)
            d = max(0.05, ((Vector(point) if point else target) - pos).dot(forward))
            total += weight / d                              # a rack is even in dioptres
            share += weight
        distance = share / total
        # Hold the visible iris through the blink and turn. The generic focus list has a
        # gap here and the camera's aim point drops to the sternum before the turn.
        if segment == 'B':
            follow = window(t, T['eye_match'] + 0.55, T['door_open_end'] + 0.35, ease=0.45)
            if follow:
                state = self.states['strapped']
                eyes = [motion.to_world(state, motion.eye_position(state['pose'], s)[0]) for s in (1, -1)]
                near = min((Vector(e) - pos).dot(forward) for e in eyes)
                iris = max(0.05, near - 0.0115 * smooth(0.30, 0.60, near))
                distance = 1.0 / lerp(1.0 / distance, 1.0 / iris, follow)
        stop = stage.fstop(t, distance, pos)
        if stop:
            # the two macro eyes: the subject is the eyeball's centre and the iris is 11.5 mm in front of it
            # (bird.result.md), where a wide aperture is under 1 mm deep. Stopped to the bird owner's f/18 at
            # 60 mm, and harder on a longer lens so the blur on screen stays that (previz.result.md). Eased in,
            # so the depth does not jump.
            macro = 1 - smooth(0.3, 0.6, distance)
            hard = 18.0 * max(1.0, lens / 60.0) ** 2
            distance, stop = distance - 0.0115 * macro, lerp(stop, hard, macro)
        cam.data.dof.use_dof = bool(stop)
        if stop:
            cam.data.dof.aperture_fstop = stop
            cam.data.dof.aperture_blades = 7
            cam.data.dof.focus_distance = distance

    # ------------------------------------------------------------ pictures

    def shoot(self, f, outdir, keep_exr=False, overwrite=False, tweak=None):
        """Render frame f to outdir/NNNNN.png (and NNNNN.b.png on the dissolve). Returns seconds, or None
        if it was there already. tweak(film): change the posed scene first (a test still, never a film frame)."""
        t = f / FPS
        if stage.dissolving(t):
            passes = (('A', '%05d' % f), ('B', '%05d.b' % f))
        else:
            passes = ((stage.segment(t), '%05d' % f),)
        outdir = Path(outdir).resolve()
        outdir.mkdir(parents=True, exist_ok=True)
        todo = [(s, n) for s, n in passes
                if overwrite or not ((outdir / (n + '.png')).exists() and (outdir / (n + '.png')).stat().st_size)]
        if not todo:
            return None
        started = time.time()
        for segment, name in todo:
            clock = time.time()
            self.apply(f, segment)
            if tweak:
                tweak(self)
            posed = time.time() - clock
            bpy.context.scene.cycles.seed = f
            exr, raw, part = (str(outdir / (name + end)) for end in ('.exr', '.raw.png', '.part.png'))
            rendered = render.render(exr)
            clock = time.time()
            render.develop(exr, raw, self.exposure)
            render.finish(raw, part, seed=f, bloom=stage.bloom(t))
            os.replace(part, outdir / (name + '.png'))
            os.remove(raw)
            if not keep_exr:
                os.remove(exr)
            print('RENDERED %s pose %.1f s render %.1f s finish %.1f s, %s'
                  % (name, posed, rendered, time.time() - clock, memory()), flush=True)
        return time.time() - started

    def preview(self, f, path, width=960, height=540, tweak=None):
        """CPU point splat of what is in the picture: flat vertex colour and one lambert term, no textures, no
        light. For framing, poke-through and missing things. One object at a time (assets/preview.py takes the
        whole scene at once, which this scene is too big for)."""
        self.apply(f)
        if tweak:
            tweak(self)
            bpy.context.view_layer.update()
        sc = bpy.context.scene
        depsgraph = bpy.context.evaluated_depsgraph_get()
        M = np.array(self.cam.matrix_world)
        R, o = M[:3, :3], M[:3, 3]
        focal = self.cam.data.lens / self.cam.data.sensor_width * width
        key = np.array((-0.5, -0.7, 0.6)) / math.sqrt(1.1)
        depth = np.full(width * height, np.inf)
        img = np.full((width * height, 3), 0.1)
        rng = np.random.default_rng(1)
        out_of_picture = {ob for name, col in self.groups.items() if name not in self.vis for ob in col.objects}
        card = transform.transform_of(self.xf)

        def splat(tri, colour):
            cen = (tri.mean(1) - o) @ R
            z = -cen[:, 2]
            sx = cen[:, 0] / np.maximum(z, 0.05) * focal + width / 2
            sy = -cen[:, 1] / np.maximum(z, 0.05) * focal + height / 2
            normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
            length = np.linalg.norm(normal, axis=1)
            seen = (z > 0.1) & (sx > -100) & (sx < width + 100) & (sy > -100) & (sy < height + 100)
            want = np.where(seen, np.minimum(1.5 * length * (focal / np.maximum(z, 0.1)) ** 2, 6000), 0)
            count = np.floor(want + rng.random(len(tri))).astype(int) * seen
            upto, start = np.cumsum(count), 0
            while start < len(tri):                                  # 1.5 million points at a time, however
                end = int(np.searchsorted(upto, upto[start] + 1_500_000)) + 1      # close the lens is
                n = count[start:end]
                i = np.repeat(np.arange(len(n)) + start, n)
                start = end
                if not len(i):
                    continue
                r1, r2 = np.sqrt(rng.random(len(i))), rng.random(len(i))
                p = (tri[i, 0] * (1 - r1)[:, None] + tri[i, 1] * (r1 * (1 - r2))[:, None]
                     + tri[i, 2] * (r1 * r2)[:, None])
                q = (p - o) @ R
                pz = -q[:, 2]
                px = (q[:, 0] / np.maximum(pz, 0.05) * focal + width / 2).astype(int)
                py = (-q[:, 1] / np.maximum(pz, 0.05) * focal + height / 2).astype(int)
                ok = (pz > 0.1) & (px >= 0) & (px < width) & (py >= 0) & (py < height)
                i, pz, p, at = i[ok], pz[ok], p[ok], (py * width + px)[ok]
                order = np.argsort(-pz)
                order = order[pz[order] < depth[at[order]]]
                unit = normal[i[order]] / np.maximum(length[i[order]], 1e-12)[:, None]
                view = o - p[order]
                view /= np.linalg.norm(view, axis=1)[:, None]
                unit *= np.where(np.sum(unit * view, axis=1) < 0, -1.0, 1.0)[:, None]
                shade = 0.35 + 0.75 * np.clip(unit @ key, 0, 1) + 0.15 * np.clip(np.sum(unit * view, axis=1), 0, 1)
                depth[at[order]] = pz[order]
                img[at[order]] = np.clip(colour[i[order]] * shade[:, None], 0, 1) ** (1 / 2.2)

        skip = ('haze', 'water', 'puddle', 'rain', 'beam', 'bolt', 'glass', 'pane')
        for ob in sc.objects:
            if (ob.type not in ('MESH', 'CURVES') or ob in out_of_picture or ob.hide_render
                    or any(k in ob.name for k in skip)):
                continue
            W = np.array(ob.matrix_world)
            if ob.type == 'CURVES':
                attrs = ob.data.attributes
                n = len(attrs['position'].data)
                p = np.empty(n * 3, np.float32)
                attrs['position'].data.foreach_get('vector', p)
                c = np.full(n * 4, 0.6, np.float32)
                if 'col' in attrs:
                    attrs['col'].data.foreach_get('color', c)
                p = p.reshape(-1, 4, 3) @ W[:3, :3].T + W[:3, 3]
                c = c.reshape(-1, 4, 4)[:, 0, :3]
                side = np.array((0.0004, 0.0, 0.0004))
                for k in range(3):
                    splat(np.stack([p[:, k] - side, p[:, k] + side, p[:, k + 1]], axis=1), c)
                continue
            ev = ob.evaluated_get(depsgraph)                          # with the transform's gates applied
            me = ev.to_mesh()
            if me and me.polygons:
                me.calc_loop_triangles()
                co = np.empty(len(me.vertices) * 3, np.float32)
                me.vertices.foreach_get('co', co)
                tri = np.empty(len(me.loop_triangles) * 3, np.int32)
                me.loop_triangles.foreach_get('vertices', tri)
                co, tri = co.reshape(-1, 3).astype(float), tri.reshape(-1, 3)
                colour = np.full((len(co), 3), 0.45)
                a = me.attributes.get('col')
                if a and a.domain == 'POINT':
                    c = np.empty(len(co) * 4, np.float32)
                    a.data.foreach_get('color', c)
                    colour = c.reshape(-1, 4)[:, :3].astype(float)
                if ob.name.startswith(card.name + '_card') or ob.name.startswith(card.name + '_shards'):
                    colour[:] = 0.8                                   # drawn parts only, as a pale cut-out
                    tri = tri[(card.opaque(co)[tri] > 0.5).any(1)]
                splat((co @ W[:3, :3].T + W[:3, 3])[tri], colour[tri].mean(1))
            ev.to_mesh_clear()
        render.write_png(path, (img.reshape(height, width, 3) * 255).astype(np.uint8))


# ---------------------------------------------------------------- checks (nothing is rendered)

def see_through(ob):
    return any(k in ob.name for k in SEE_THROUGH)


def sight(origin, point, depsgraph):
    """Name of the first solid thing between the lens and a point, stopping 0.25 m short of it, or ''."""
    sc = bpy.context.scene
    direction = point - origin
    left = direction.length - 0.25
    direction.normalize()
    for _ in range(16):
        if left <= 0:
            return ''
        hit, loc, _, _, ob, _ = sc.ray_cast(depsgraph, origin, direction, distance=left)
        if not hit:
            return ''
        if not see_through(ob):
            return ob.name
        left -= (loc - origin).length + 0.01
        origin = loc + direction * 0.01
    return ''


class Clouds:
    """How much of the storm cloud lies between the lens and a point (optical depth)."""

    def __init__(self, film):
        grids = [sky._cloud_grid(seed) for seed in (11, 57, 93)]
        self.clouds = []
        for ob, _ in sky._parts[film.storm.name]['clouds']:
            i = int(ob.name[5:])
            self.clouds.append((ob, grids[sky.CLOUDS[i][4]], sky.CLOUDS[i][3]))

    def depth(self, a, b, steps=240):
        a, b = np.array(a), np.array(b)
        pts = a + (b - a) * ((np.arange(steps) + 0.5) / steps)[:, None]
        step = np.linalg.norm(b - a) / steps
        out = []
        for ob, grid, density in self.clouds:
            inv = np.array(ob.matrix_world.inverted())
            local = pts @ inv[:3, :3].T + inv[:3, 3]
            nx, ny, nz = grid.shape
            u = (local + (1.0, 1.0, 0.5625)) / (2.0, 2.0, 1.125) * (nx - 1, ny - 1, nz - 1)
            ok = np.all((u >= 0) & (u <= (nx - 1, ny - 1, nz - 1)), axis=1)
            idx = np.round(u[ok]).astype(int)
            d = float(grid[idx[:, 0], idx[:, 1], idx[:, 2]].sum()) * density * step
            if d > 0.02:
                out.append((ob.name, d))
        return sum(d for _, d in out), out


def memory():
    "This process's resident memory, where the system says (Linux)."
    try:
        line = next(x for x in open('/proc/self/status') if x.startswith('VmRSS'))
        return 'holding %.1f GB' % (int(line.split()[1]) / 1024 ** 2)
    except (OSError, StopIteration):
        return 'memory unknown'


def check(film, frames):
    from bpy_extras.object_utils import world_to_camera_view

    sc = bpy.context.scene
    problems, clouds, depths, told = [], None, [], 0
    for n, f in enumerate(frames):
        for t, kind, detail in problems[told:]:              # as found, so a stopped run still says them
            print('FOUND %.2f %s %s' % (t, kind, detail), flush=True)
        told = len(problems)
        if n % 20 == 0:
            print('checking frame %d, %s' % (f, memory()), flush=True)
        t = film.apply(f)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        pos = film.cam.location.copy()
        near = 9.0, ''
        for d in ((x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if x or y or z):
            hit, loc, _, _, ob, _ = sc.ray_cast(depsgraph, pos, Vector(d).normalized(), distance=0.14)
            if hit and not see_through(ob) and (loc - pos).length < near[0]:
                near = (loc - pos).length, ob.name
        match = T.get('eye_match', -9.0)
        if near[1] and not match - 0.6 < t < match + 0.8:
            problems.append((t, 'lens against ' + near[1], '%.2f m' % near[0]))
        for a, b, name in shots.SUBJECTS:
            if not a <= t < b or name in ('flat', 'rider') and t < T['transform']:
                continue
            point = film.subject(name, t)                     # None also for a subject this does not know
            if point is None:
                problems.append((t, 'subject %s is not there' % name, ''))
                continue
            point = Vector(point)
            ndc = world_to_camera_view(sc, film.cam, point)
            if not (0.02 < ndc.x < 0.98 and 0.02 < ndc.y < 0.98 and ndc.z > 0):
                problems.append((t, 'subject %s out of frame' % name, '%.2f %.2f' % (ndc.x, ndc.y)))
                continue
            what = sight(pos, point, depsgraph)
            if what and not what.startswith(OWN.get(name, (name[:4],))):
                problems.append((t, 'subject %s behind %s' % (name, what), ''))
        second = stage.segment(t) == 'C'
        if second or T['fall_start'] <= t < T['transform_end']:
            clouds = clouds or Clouds(film)
            card = shots.fall2(t)[0] if second else stage.card_place(t)[3]
            total, parts = clouds.depth(tuple(pos), card)
            parts = [(n, d) for n, d in parts if not (second and n in film.hidden_clouds)]
            depths.append((sum(d for _, d in parts), t, parts))
    runs = {}
    lines = []
    for t, kind, detail in problems:
        run = runs.get(kind)
        if run and t - run[1] < 0.3:
            run[1], run[2] = t, run[2] + 1
            continue
        if run:
            lines.append(tuple(run) + (kind,))
        runs[kind] = [t, t, 1, detail]
    lines += [tuple(run) + (kind,) for kind, run in runs.items()]
    for a, b, n, detail, kind in sorted(lines):
        print('CHECK %6.2f - %6.2f  %-48s %s (%d)' % (a, b, kind, detail, n))
    print('CHECK %d problem lines over %d frames' % (len(lines), len(frames)))
    if depths:
        worst = max(depths)
        print('CHECK cloud between lens and card or pair, in the falls: worst optical depth %.2f at %.2f s %s'
              % (worst[0], worst[1], [(n, round(d, 2)) for n, d in worst[2]]))
        print('CHECK   by time: ' + '  '.join('%.2f:%.2f' % (t, d) for d, t, _ in depths[::3]))


def digest(film):
    """{thing: hash} of everything in the picture that a render would read, as it stands after apply().
    Two processes that agree on it give the same pixels for the same seed."""
    import hashlib

    def mix(*parts):
        h = hashlib.sha1()
        for part in parts:
            h.update(part.tobytes() if isinstance(part, np.ndarray) else repr(part).encode())
        return h.hexdigest()[:12]

    def read(items, name, width):
        a = np.empty(len(items) * width, np.float32)
        items.foreach_get(name, a)
        return a

    out = {}
    hidden = {ob for name, col in film.groups.items() if name not in film.vis for ob in col.objects}
    for ob in bpy.context.scene.objects:
        if ob in hidden or ob.hide_render or ob.type == 'EMPTY':
            continue
        parts = [np.round(np.array(ob.matrix_world, dtype=np.float32), 5), tuple(ob.color),
                 tuple((m.name, m.show_render) for m in ob.modifiers)]
        data = ob.data
        if ob.type == 'MESH':
            parts.append(read(data.vertices, 'co', 3))
            gated = any(m.show_render for m in ob.modifiers)
            for key, field, width in (('col', 'color', 4), ('hot', 'value', 1), ('gate', 'value', 1)):
                a = data.attributes.get(key)
                if a and (key != 'gate' or gated):
                    parts.append(read(a.data, field, width))
        elif ob.type == 'CURVES':
            parts.append(read(data.attributes['position'].data, 'vector', 3))
        elif ob.type == 'LIGHT':
            parts.append((round(data.energy, 4), tuple(data.color)))
        elif ob.type == 'CAMERA':
            parts.append((data.lens, data.dof.use_dof, data.dof.use_dof and (round(data.dof.aperture_fstop, 4),
                                                                          round(data.dof.focus_distance, 4))))
        out['object ' + ob.name] = mix(*parts)
    trees = [('world', w.node_tree) for w in [bpy.context.scene.world] if w]
    trees += [('material ' + m.name, m.node_tree) for m in bpy.data.materials if m.node_tree]
    trees += [('nodes ' + g.name, g) for g in bpy.data.node_groups]
    if 'xf' not in film.vis:          # the card is out of the picture and its gates are off: what they hold is spare
        trees = [(n, tree) for n, tree in trees if not n.split()[-1].startswith(film.xf.name + '_')]
    for name, tree in trees:
        values = []
        for node in tree.nodes:
            if node.bl_idname in ('ShaderNodeValue', 'ShaderNodeRGB'):
                v = node.outputs[0].default_value
                values.append((node.name, tuple(v) if hasattr(v, '__len__') else round(v, 6)))
            elif node.bl_idname == 'ShaderNodeEmission':
                values.append((node.name, round(node.inputs['Strength'].default_value, 6)))
            elif node.bl_idname == 'ShaderNodeTexImage' and node.image:
                values.append((node.name, os.path.basename(node.image.filepath)))
        if values:
            out[name] = mix(sorted(values))
    return out


# ---------------------------------------------------------------- command line

def size(text):
    w, h = text.lower().split('x')
    return int(w), int(h)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--frames', default='')
    p.add_argument('--from', dest='first', type=int, default=stage.FIRST_3D)
    p.add_argument('--to', type=int, default=shots.FRAMES)
    p.add_argument('--step', type=int, default=1)
    p.add_argument('--outdir', default='')
    p.add_argument('--res', type=size, default=(1920, 1080))
    p.add_argument('--samples', type=int, default=160)
    p.add_argument('--threshold', type=float, default=0.03)
    p.add_argument('--legs', choices=('long', 'short'), default='long')
    p.add_argument('--haze', action='store_true', help='wet air in the courtyard (dearer)')
    p.add_argument('--keep-exr', action='store_true')
    p.add_argument('--overwrite', action='store_true')
    p.add_argument('--dry', action='store_true')
    p.add_argument('--preview', action='store_true')
    p.add_argument('--check', action='store_true')
    p.add_argument('--digest', action='store_true', help='write each frame\'s scene state to outdir, to compare runs')
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    frames = ([int(x) for x in a.frames.split(',') if x] if a.frames else list(range(a.first, a.to, a.step)))
    flat = [f for f in frames if f < stage.FIRST_3D or stage.END_3D <= f < shots.FRAMES]
    if flat:
        print('%d frames are 2D (film/post.py: the opening and the page again at the end): skipped' % len(flat))
    frames = [f for f in frames if stage.FIRST_3D <= f < stage.END_3D]
    if not frames:
        return
    if not (a.dry or a.check) and not a.outdir:
        sys.exit('--outdir is needed')
    cpu = a.dry or a.preview or a.check or a.digest
    setup_scene(a.res, a.samples, a.threshold, gpu=not cpu)
    film = Film(legs=a.legs, haze=a.haze)
    if a.digest:
        out = Path(a.outdir).resolve()
        out.mkdir(parents=True, exist_ok=True)
        for f in frames:
            film.apply(f)
            state = digest(film)
            (out / ('digest-%05d.txt' % f)).write_text(''.join('%s %s\n' % (v, k) for k, v in sorted(state.items())))
            print('DIGEST %d: %d things' % (f, len(state)), flush=True)
    elif a.check:
        check(film, frames)
    elif a.dry:
        for f in frames:
            clock = time.time()
            film.apply(f)
            print('DRY %d (%.2f s) posed in %.2f s, %s, in the picture: %s'
                  % (f, f / FPS, time.time() - clock, memory(), ' '.join(sorted(film.vis))), flush=True)
    elif a.preview:
        out = Path(a.outdir).resolve()
        out.mkdir(parents=True, exist_ok=True)
        for f in frames:
            film.preview(f, str(out / ('preview-%05d.png' % f)))
            print('PREVIEW', f, flush=True)
    else:
        total, done = 0.0, 0
        for f in frames:
            seconds = film.shoot(f, a.outdir, a.keep_exr, a.overwrite)
            if seconds is not None:
                total, done = total + seconds, done + 1
        print('DONE %d frames, %.1f s each' % (done, total / max(done, 1)), flush=True)


if __name__ == '__main__':
    main()
