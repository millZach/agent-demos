"""The whole film in Blender: every finished part, posed from a frame number alone.

    B="blender -b --factory-startup --python-exit-code 1 --python film/build.py --"
    $B --from 960 --to 1020 --step 2 --outdir out/preview --res 1920x1080 --samples 64      (exclusive end)
    $B --frames 132,187,1142 --outdir out/test --res 1280x720 --samples 48
    $B --check --from 312 --to 900 --step 6                     geometry checks, render nothing
    $B --dry --frames 132,187                                   pose and time it, render nothing

It renders linear .exr files, each with a .json beside it (exposure, bloom); film/develop.py turns them into finished
pictures on the CPU, film/post.py lays the page, the title and the prompt over them, film/run.py runs a whole film.

Timing, camera, events and layout come from shots.py and ride.py; what only the film needs from film/stage.py. Every
frame is set from its time alone and every cache that remembers the last pose is cleared first, so a chunk of frames
in its own process gives the same pixels as one long run. Only the parts the asked-for frames show are built.
"""
import argparse
import json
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
from stage import ride, shots, smooth, lerp, window  # noqa: E402

from assets.hide import hide as _hide  # noqa: E402
from assets import bike, crew, geo, motion, props, render, sky  # noqa: E402

T = shots.T
FPS = shots.FPS
OUTSIDE = os.environ.get('PELICAN_OUTSIDE', os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'cache', 'outside.blend'))
# the birds of each part, by their names in crew.py
BIRDS = dict(ours=('ours',), orderlies=('orderly_a', 'orderly_b'), jacket=('strapped',), inmate=('inmate',),
             patients=crew.PATIENTS)
PATIENTS = crew.PATIENTS

# the lamps of the two macro eyes, as stills/bird.py macro() has them: name, (right, up, back toward the
# camera) from the eye in metres, watts, colour, size
MACRO = (('key', (-0.20, 0.18, 0.12), 0.80, props.WARM, 0.07),
         ('fill', (0.28, -0.02, 0.16), 0.16, (0.72, 0.82, 1.0), 0.20),
         ('rim', (0.16, 0.20, -0.14), 0.45, props.MOON, 0.06))
SEE_THROUGH = ('haze', 'rain', 'cloud', 'beam', 'glass', 'pane', 'bolt', 'mist', 'fog', 'spray', 'steam')
# what a framing subject is made of (objects that may be "in front of" its point)
OWN = dict(flat=('toon', 'xf', 'pair'), rider=('toon', 'xf', 'rider', 'bike', 'pair'), ours=('ours',),
           party=('ours', 'bike', 'orderly'), strapped=('strapped',), inmate=('inmate',), bound=('strapped', 'inmate'),
           eyeB=('strapped',), eyeR=('rocker',), spoons=('spoonist', 'spoon', 'dayroom'), fall2=('toon',))


def head_of(state):
    return tuple(motion.to_world(state, state['pose']['head']))


def eye_is_at(state, eye, facing):
    """Is the left eye of a posed bird at `eye`, looking along `facing` degrees?"""
    at, axis = motion.eye_position(state['pose'], 1)
    h, f = math.radians(state['heading']), math.radians(facing)
    out = (math.cos(h) * axis[0] - math.sin(h) * axis[1], math.sin(h) * axis[0] + math.cos(h) * axis[1])
    return (np.linalg.norm(motion.to_world(state, at) - np.array(eye)) < 0.03
            and out[0] * math.cos(f) + out[1] * math.sin(f) > 0.9)


def place(root, state):
    """Put a root where ride.pair says."""
    root.location = state['pos']
    root.rotation_mode = 'XYZ'                              # = Rz(heading) Ry(pitch) Rx(roll)
    root.rotation_euler = tuple(math.radians(state[k]) for k in ('roll', 'pitch', 'heading'))
    root.scale = (state['scale'],) * 3


def in_view(state, pos, target, lens, room=1.9):
    """Could any of a bird, or the shadow at its feet, be in the picture? room: metres round its middle."""
    to = np.array((state['x'], state['y'], state.get('z', 0.0) + 0.6)) - np.array(pos)
    far = np.linalg.norm(to)
    if far < room + 0.6:
        return True
    ahead = np.array(target, float) - np.array(pos)
    off = math.acos(np.clip(to @ ahead / far / np.linalg.norm(ahead), -1, 1))
    return off < math.atan(math.hypot(18.0, 10.2) / lens) + math.asin(min(1.0, room / far))


def setup_scene(res, samples, threshold, gpu=True):
    """Call once, on an empty file, before Film()."""
    render.clear()
    sc = bpy.context.scene
    sc.render.fps, sc.render.fps_base = FPS, 1.0
    if gpu:
        render.setup(res[0], res[1], samples, threshold)
        sky.render_tweaks(sc, fast=False)
        sc.render.use_persistent_data = True                # what stands still stays on the card
    else:
        sc.render.engine = 'CYCLES'
        sc.render.resolution_x, sc.render.resolution_y = res
        sc.render.use_persistent_data = False


class Film:
    """needs: the parts to build (stage.needs), so that a chunk of the film pays only for what it shows."""

    def __init__(self, needs):
        self.needs, self.groups = set(needs), {}
        for name, module in (('road', 'viaduct'), ('world', 'toon_world'), ('toon', 'toon_bird'), ('toon2', 'toon_bird')):
            if name in self.needs and not (Path(geo.__file__).parent / (module + '.py')).exists():
                print('NOTE %s.py is not there yet: the film goes without %s' % (module, name), flush=True)
                self.needs -= {name, 'xf'} if name == 'toon' else {name}
        sc = bpy.context.scene
        started = time.time()
        want = self.needs.__contains__
        self.pair_root = geo.empty('pair_root')             # carries the first ride: the cartoon and the real pair

        if want('outside'):
            # sky, storm, rock, sea and house in one. The front door and the wall round it stay in every shot, so
            # that rooms stay shut.
            from assets import outside
            self.land = self._group('outside', lambda: outside.load(OUTSIDE), keep=('entrance', 'door_planks', 'door_iron'))
        else:
            sky.setup_world(sc)
        self.night_world = sc.world
        if want('road'):
            from assets import viaduct
            self.road = self._group('road', viaduct.build_viaduct)
        if want('world'):
            from assets import toon_world
            self.sunny = self._group('world', toon_world.build_toon_world)
        if want('toon'):
            from assets import transform
            self.toon = self._group('toon', lambda: transform.toon_pair(self.pair_root, name='toon', seed=1))
        if want('toon2'):
            from assets import toon_bird
            self.pair2_root = geo.empty('pair2_root')
            self.toon2 = self._group('toon2', lambda: toon_bird.build_toon(self.pair2_root, name='toon2', seed=2))

        if want('corridor'):
            from assets import corridor, door
            self.hall = self._group('corridor', self._corridor)
            self.celldoor = self._group('door', door.build_cell_door)
        if want('dayroom'):
            from assets import dayroom
            self.day = self._group('dayroom', dayroom.build_dayroom)
        if want('cell'):
            from assets import cell
            self.iso = self._group('cell', cell.build_isolation)

        self.birds = {}
        for part, names in BIRDS.items():
            if want(part):
                self._group(part, lambda: self.birds.update({n: crew.build(n) for n in names}))
        if self.birds:
            from assets import breath
            self.air = self._group('air', breath.Air)
        if want('macro'):
            self.macro = self._group('macro', lambda: [
                (props.light('macro_' + name, 'AREA', (0.0, 0.0, 0.0), watts, color, size=size), offset, watts)
                for name, offset, watts, color, size in MACRO])
        if want('rider'):
            self.rider = self._group('rider', lambda: motion.rider_bird(ride.TURN0, parent=self.pair_root))
        if want('bike'):
            self.bike = self._group('bike', self._bike)
        if want('xf'):
            from assets import transform
            real = [ob for name in ('rider', 'bike') for ob in self.groups[name].objects if ob.type in ('MESH', 'CURVES')]
            self.xf = self._group('xf', lambda: transform.build_transform(
                self.toon['root'], self.toon['objects'], real, seed=9, toon_at=self.toon['at']))
        self.fall_lights = self._rider_lights() if self.groups.keys() & {'rider', 'toon', 'toon2'} else []

        self.cam = render.camera((0.0, -10.0, 2.0), (0.0, 0.0, 2.0), 45.0, fstop=2.8, name='film_cam')
        self.cam.data.clip_end = 5000
        for m in bpy.data.materials:                        # or every scattering surface is sampled as a lamp
            if m.name.startswith(('haze', 'eye_wet', 'slot_eyeball')):
                m.cycles.emission_sampling = 'NONE'
        loose = [o.name for o in sc.collection.objects
                 if o.type != 'EMPTY' and o != self.cam and not o.name.startswith(('entrance', 'door_', 'splash'))]
        if loose:
            print('NOTE objects in no group (always in the picture): %s%s' % (loose[:12], ' ...' if len(loose) > 12
                                                                              else ''), flush=True)
        print('built in %.0f s, %d objects, %s: %s' % (time.time() - started, len(sc.objects), memory(),
                                                       ' '.join(sorted(self.groups))), flush=True)

    # ------------------------------------------------------------ building

    def _group(self, name, make, keep=()):
        """Build something and gather what it added into a collection that can be taken out of the picture
        without touching the hide flags the parts' own set functions use."""
        clock, had = time.time(), set(bpy.data.objects)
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
        print('built %s %.1f s, %s' % (name, time.time() - clock, memory()), flush=True)
        return made

    def _corridor(self):
        from assets import corridor
        hall = corridor.build_corridor()
        # Diffuse skylight through the open entrance. The jamb screens the hard moon
        # just as the left orderly crosses it, before the first pendant lights its coat.
        bounce = props.light('threshold_sky', 'AREA', (-0.48, 0.24, 1.82), 9.0,
                             (0.86, 0.90, 1.0), hall, target=(-0.45, 2.15, 0.92), size=1.08)
        bounce.data.shape, bounce.data.size_y = 'RECTANGLE', 1.56
        bounce.visible_camera = bounce.visible_glossy = False
        return hall

    def _bike(self):
        had = set(bpy.data.objects)
        root = bike.build_bike(parent=self.pair_root)
        for ob in [o for o in bpy.data.objects if o not in had]:
            if ob.data and ob.data.users > 1:                           # chain links share meshes; the
                ob.data = ob.data.copy()                                # transform writes on each one
        return root

    def _rider_lights(self):
        # The long, cool break in the cloud and the warmer reflection from the lit
        # courtyard are broad sources. Restrict them to the rider and metalwork so
        # they never sweep over the building or light the paper as the camera falls.
        receivers = bpy.data.collections.new('fall_receivers')
        for name in ('rider', 'bike', 'toon', 'toon2', 'xf'):
            for ob in self.groups[name].objects if name in self.groups else ():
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
            _hide(ob, True)
            rig.append((ob, offset, power))
        return rig

    def _light_fall(self, t, segment):
        fade = stage.fall_light_level(t) if segment in 'AC' else 0.
        for ob, offset, watts in self.fall_lights:
            _hide(ob, not fade)
            ob.data.energy = watts * fade
            if fade:                                        # follows the fall in world axes; the pair turns through it
                p = ride.pair2(t)['pos'] if segment == 'C' else ride.centre(t)
                target = Vector(p) + Vector((0, 0, 0.7 if segment == 'C' else 0.0))
                ob.location = target + Vector(offset)
                props.aim(ob, target)

    # ------------------------------------------------------------ one moment

    def apply(self, f, segment=None):
        """Set the scene for frame f. segment is one of stage.passes(f): 'day', or a segment of shots.py."""
        t = f / FPS
        segment = segment or stage.passes(f)[0][0]
        self.segment = segment
        pos, target, lens = stage.camera(t, segment)
        self.exposure = stage.exposure(t, pos, segment)
        vis = stage.visible(t, segment, pos)
        if vis & set(BIRDS):
            vis.add('air')
        vis &= set(self.groups)
        for name, col in self.groups.items():
            _hide(col, name not in vis)
        self.vis = vis
        self.states = {}
        if segment == 'day':
            self._day(t)
        else:
            if bpy.context.scene.world is not self.night_world:
                bpy.context.scene.world = self.night_world
            if 'world' in self.groups:
                from assets import toon_world
                toon_world.set_day(bpy.context.scene, self.sunny, False)
            if 'outside' in self.groups:
                from assets import outside
                outside.set_time(self.land, t, pos, target, 'outside' in vis, stage.camera_velocity(t, segment))
            if 'road' in vis:
                from assets import viaduct
                viaduct.set_viaduct(self.road, t)
            if 'corridor' in vis:
                from assets import corridor, door
                corridor.set_corridor(self.hall, t, eye=pos)
                door.set_cell_door(self.celldoor, t, segment)
            if 'dayroom' in vis:
                from assets import dayroom
                dayroom.set_dayroom(self.day, t)
            if 'cell' in vis:
                from assets import cell
                cell.set_isolation(self.iso, t)
            self._ride(t, segment)
            if self.birds:
                self._flock(t, segment, vis, pos, target, lens)
            self._light_fall(t, segment)
            self._light_eye(pos, segment)
        self._aim(t, segment, pos, target, lens)
        bpy.context.view_layer.update()
        return t

    def _leave(self, t):
        """The end of the cell (stage.leave): its lamp dies, redder as it cools, and the lens goes for the window."""
        lamp, near, sharp = stage.leave(t)
        for ob in self.iso.children_recursive:
            if ob.name.startswith('cell_lamp_light'):
                full = ob.get('full') or (ob.data.energy, *ob.data.color)
                ob['full'] = tuple(full)
                ob.data.energy = full[0] * lamp
                ob.data.color = (full[1], full[2] * (0.55 + 0.45 * lamp), full[3] * (0.25 + 0.75 * lamp))
            elif ob.name.startswith('cell_lamp_bulb'):
                glow = next(n for n in ob.data.materials[0].node_tree.nodes if n.type == 'EMISSION').inputs['Strength']
                ob['full'] = ob.get('full') or glow.default_value
                glow.default_value = ob['full'] * lamp
        if near or sharp:
            cam = self.cam
            window = Vector((0.0, shots.CELL['y0'], 1.62))
            step = (window - cam.location).normalized() * 0.42 * near
            ahead = cam.matrix_world.to_quaternion() @ Vector((0.0, 0.0, -1.0))
            cam.location = cam.location + step
            focus = cam.data.dof.focus_distance - step.dot(ahead)
            cam.data.dof.focus_distance = 1.0 / lerp(1.0 / focus, 1.0 / (window - cam.location).dot(ahead), sharp)
        bpy.context.view_layer.update()

    def _day(self, t):
        for ob, _, _ in self.fall_lights:
            _hide(ob, True)
        from assets import toon_world
        toon_world.set_toon_world(self.sunny, t - ride.DURATION if t >= ride.LOOP else t)
        got = toon_world.set_day(bpy.context.scene, self.sunny, True)
        if isinstance(got, (int, float)):
            self.exposure = float(got)
        elif hasattr(toon_world, 'EXPOSURE'):
            self.exposure = float(toon_world.EXPOSURE)
        if 'toon' in self.vis:
            self._cartoon(t - ride.DURATION if t >= ride.LOOP else t)

    def _cartoon(self, t):
        place(self.pair_root, ride.pair(t))
        self.toon['at'](t)

    def _second_cartoon(self, t):
        from assets import toon_bird
        place(self.pair2_root, ride.pair2(t))
        toon_bird.set_toon(self.toon2, t, ride.crank2(t), ride.wheel2(t), ride.mood2(t), wet=1.0,
                           **toon_bird.performance(t, ride.mood2(t)))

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

    # ------------------------------------------------------------ the rides and the bicycle

    def _ride(self, t, segment):
        if 'toon2' in self.vis:
            self._second_cartoon(t)
            return
        if segment != 'A' or not self.vis & {'toon', 'bike'}:
            return
        if t < T['crash']:
            if 'toon' in self.vis:
                self._cartoon(t)
            else:
                place(self.pair_root, ride.pair(t))
            if 'rider' not in self.vis:
                return
            wheels = self.bike
            wheels.location, wheels.rotation_euler, wheels.scale = (0, 0, 0), (0, 0, 0), (1, 1, 1)
            self._pedal(t)
            self._turn(t)
            return
        # it has landed: the bicycle by itself, the bird is 'ours' now
        place(self.pair_root, dict(pos=(0, 0, 0), roll=0, pitch=0, heading=0, scale=1.0))
        b, wheels = shots.bike(t), self.bike
        wheels.location = b['pos']
        wheels.rotation_euler = (math.radians(b['roll']), math.radians(b['spin']), math.radians(b['heading']))
        wheels.scale = (b['scale'],) * 3
        theta = bike.THETA0 + ride.crank(T['crash'])
        roll = shots.bike_roll(t) / (bike.R * b['scale']) + self._freewheel(T['crash'])
        bike.set_bike(wheels, theta, roll, b['bent'])
        self._turn(t)

    def _turn(self, t):
        """Always, not only during the turn: it is what gives the real pair back whole when frames come in any order."""
        if getattr(self, 'xf', None) is not None:
            from assets import transform
            transform.set_transform(ride.real(t), t, self.xf)

    @staticmethod
    def _freewheel(t):
        """What to hand set_bike as roll, so that its wheels stand where ride.wheel has them."""
        return (ride.wheel(t) - bike.GEARING * ride.crank(t)) % math.tau

    def _pedal(self, t):
        bike.set_bike(self.bike, bike.THETA0 + ride.crank(t), self._freewheel(t), 0.0)
        r = self.rider
        r._last_M = None
        r._held = np.full_like(r._held, np.inf)
        pose, k = motion.riding(t), smooth(ride.TURN1, ride.TURN1 + 0.45, t)
        if k < 1:                                           # found inside the cartoon exactly as the cartoon sat
            from assets import toon_bird
            mood = ride.mood(t)
            inside = toon_bird.match_pose(t, ride.crank(t), mood, toon_bird.performance(t, mood)['look'])
            pose = motion.blend(dict(crew.STAND, **inside), dict(crew.STAND, **pose), k) if k > 0 else inside
        r.pose(**pose)
        bpy.context.view_layer.update()
        motion.hold_bars(r, self.bike)

    # ------------------------------------------------------------ the birds

    def _flock(self, t, segment, vis, pos, target, lens):
        """Everybody the picture shows, as motion.py has them now. Who cannot be in it is not posed at all."""
        here = self.states = crew.states(t, segment)
        for part, names in BIRDS.items():
            for name in names:
                if name not in self.birds:
                    continue
                st = here.get(name)
                seen = part in vis and st is not None and (
                    segment != 'A' or t < 21.0 or name[:2] in ('ou', 'or') or in_view(st, pos, target, lens)
                    or name == 'arguer' and 24.0 < t < 31.0)                                    # and in the mirror
                crew.show(self.birds[name], seen)
                if seen:
                    crew.put(self.birds[name], st)
        self.air.set(t, here, pos)

    # ------------------------------------------------------------ camera

    def subject(self, name, t):
        """World point of a framing subject (shots.SUBJECTS) at the moment just applied, or None for a name
        this does not know or a bird that is not there."""
        st = self.states

        def head(*who):
            heads = [head_of(st[w]) for w in who if w in st]
            return tuple(np.mean(heads, axis=0)) if len(heads) == len(who) else None

        if name in ('flat', 'rider') and t < T['crash']:
            return ride.centre(t)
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
            p = ride.pair2(t)['pos']
            return p[0], p[1], p[2] + 0.6 * ride.BIRD
        return None

    def _aim(self, t, segment, pos, target, lens):
        cam = self.cam
        pos, target = Vector(pos), Vector(target)
        cam.location = pos
        cam.rotation_euler = (target - pos).to_track_quat('-Z', 'Y').to_euler()
        cam.data.lens = lens
        forward = (target - pos).normalized()
        total = share = 0.0
        subjects = (('flat', 1.0),) if segment == 'day' else stage.focus(t)
        for name, weight in subjects:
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

    def shoot(self, f, what, name, outdir, overwrite=False, tweak=None):
        """Render one picture to outdir/name.exr, with a .json for develop.py. Returns seconds, or None if it was there
        already. tweak(film): change the posed scene first (tests only)."""
        t = f / FPS
        outdir = Path(outdir).resolve()
        outdir.mkdir(parents=True, exist_ok=True)
        if not overwrite and any((outdir / (name + e)).exists() and (outdir / (name + e)).stat().st_size
                                 for e in ('.json', '.png')):
            return None
        started = time.time()
        self.apply(stage.cell_time(t) * FPS if what == 'B' and t > stage.LEAVE[0] else f, what)
        if what == 'B':
            self._leave(t)
        if tweak:
            tweak(self)
        posed = time.time() - started
        bpy.context.scene.cycles.seed = f
        part = str(outdir / (name + '.part.exr'))
        rendered = render.render(part)
        os.replace(part, outdir / (name + '.exr'))
        note = json.dumps(dict(exposure=self.exposure, bloom=stage.bloom(t, what == 'day'), seed=f))
        (outdir / (name + '.json.part')).write_text(note)                   # last: it says the .exr is whole
        os.replace(outdir / (name + '.json.part'), outdir / (name + '.json'))
        print('RENDERED %s %s pose %.1f s render %.1f s, %s' % (name, what, posed, rendered, memory()), flush=True)
        return time.time() - started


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


def memory():
    "This process's resident memory, where the system says (Linux)."
    try:
        line = next(x for x in open('/proc/self/status') if x.startswith('VmRSS'))
        return 'holding %.1f GB' % (int(line.split()[1]) / 1024 ** 2)
    except (OSError, StopIteration):
        return 'memory unknown'


def check(film, todo):
    from bpy_extras.object_utils import world_to_camera_view

    sc = bpy.context.scene
    problems, told = [], 0
    for n, (f, what, _) in enumerate(todo):
        for t, kind, detail in problems[told:]:              # as found, so a stopped run still says them
            print('FOUND %.2f %s %s' % (t, kind, detail), flush=True)
        told = len(problems)
        if n % 20 == 0:
            print('checking frame %d, %s' % (f, memory()), flush=True)
        t = film.apply(f, what)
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
            if not a <= t < b:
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
    print('CHECK %d problem lines over %d pictures' % (len(lines), len(todo)))


# ---------------------------------------------------------------- command line

def size(text):
    w, h = text.lower().split('x')
    return int(w), int(h)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--frames', default='')
    p.add_argument('--from', dest='first', type=int, default=0)
    p.add_argument('--to', type=int, default=shots.FRAMES)
    p.add_argument('--step', type=int, default=1)
    p.add_argument('--what', default='', help='only these passes: day, A, B, C')
    p.add_argument('--outdir', default='')
    p.add_argument('--res', type=size, default=shots.OUTPUT)
    p.add_argument('--samples', type=int, default=96)
    p.add_argument('--threshold', type=float, default=0.02)
    p.add_argument('--overwrite', action='store_true')
    p.add_argument('--dry', action='store_true')
    p.add_argument('--check', action='store_true')
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
    if a.frames:
        todo = [q for x in a.frames.split(',') if x for q in stage.pictures(int(x), int(x) + 1)]
    else:
        todo = stage.pictures(a.first, a.to, a.step)
    todo = [q for q in todo if not a.what or q[1] in a.what.split(',')]
    if not (a.dry or a.check) and not a.outdir:
        sys.exit('--outdir is needed')
    setup_scene(a.res, a.samples, a.threshold, gpu=not (a.dry or a.check))
    film = Film(set().union(*(stage.needs(f / FPS, what) for f, what, _ in todo)))
    if a.check:
        check(film, todo)
    elif a.dry:
        for f, what, name in todo:
            clock = time.time()
            film.apply(f, what)
            print('DRY %s %s (%.2f s) posed in %.2f s, %s, in the picture: %s'
                  % (name, what, f / FPS, time.time() - clock, memory(), ' '.join(sorted(film.vis))), flush=True)
    else:
        took = [film.shoot(f, what, name, a.outdir, a.overwrite) for f, what, name in todo]
        took = [x for x in took if x is not None]
        print('DONE %d pictures, %.1f s each' % (len(took), sum(took) / max(len(took), 1)), flush=True)


if __name__ == '__main__':
    main()
