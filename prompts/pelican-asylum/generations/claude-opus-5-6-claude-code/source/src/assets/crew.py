"""Every real bird of the film by name, built and set from the time alone.

    birds = crew.Flock(('ours', 'orderly_a', 'orderly_b'))
    states = birds.set(t)                  # builds what is missing, poses all that are in the picture at t, hides the rest
    crew.build('arguer')                   # or one at a time;  crew.states(t) says who is where;  crew.put(bird, state)

Names: ours, orderly_a, orderly_b (the walk and, from the eye match, the cell), rider (with its bicycle, 'bike', if that is
asked for as well), arguer, spoonist, pedaller, counter, rocker (the day room), strapped, inmate (the cell; `inmate` is ours
from the eye match on)."""

from assets.hide import hide as _hide
import math

import numpy as np

from . import jacket, motion, quick
from .pelican import STAND, Pelican
from .poses import LOITER

jacket.geo = quick              # same calls and answers as geo, much sooner, and its trees can be let go of
PATIENTS = ('arguer', 'spoonist', 'pedaller', 'counter', 'rocker')
LOD = dict(arguer=1, spoonist=1, pedaller=1, counter=1)         # never nearer than three metres; the others are 0


def build(name, lod=None, parent=None):
    """One bird, and nothing left lying about from the making of it. lod None: what the film needs of that one."""
    made = _build(name, LOD.get(name, 0) if lod is None else lod, parent)
    quick.tidy()
    return made


def _build(name, lod, parent):
    if name.startswith('orderly'):
        from .orderly import Orderly
        return Orderly(name[-1], name=name, lod=lod, parent=parent)
    if name == 'inmate':
        from .jacket import Inmate
        b = Inmate(parent=parent)
        b._bare.append(b.bare.soak())           # still wet from the road
        b._body.append(b.bird.soak())
        return b
    if name == 'ours':
        return Pelican(name, pose=dict(LOITER), seed=3, sprawl=True, tip_drip=False, lod=lod, parent=parent)
    if name == 'rider':
        return motion.rider_bird(name=name, parent=parent)
    if name == 'bike':
        from . import bike
        return bike.build_bike(parent)
    from . import patients
    return patients.build(name, lod=lod, parent=parent)


def put(bird, state):
    """Set one bird, forgetting whatever was posed before."""
    b = getattr(bird, 'bird', bird) if type(bird).__name__ == 'Orderly' else bird
    b._last_M = None
    if getattr(b, 'hand_obs', None):
        b._held = np.full_like(b._held, np.inf)
    if type(bird).__name__ == 'Orderly':
        bird.apply(state)
    else:
        motion.apply(bird, dict(state, pose=dict(STAND, **state['pose'])))


def states(t, segment=None):
    """Who is in the film at t, and how: {name: state}. The rider is in it from TURN0 to the crash."""
    import ride
    import shots
    T = shots.T
    seg = segment or shots.segment_of(t)
    out = {}
    if seg not in 'AB' or t < ride.TURN0:
        return out
    if t < T['crash']:
        r = ride.pair(t)
        out['rider'] = dict(x=r['pos'][0], y=r['pos'][1], z=r['pos'][2], heading=r['heading'], pitch=r['pitch'], roll=r['roll'],
                            scale=r['scale'], pose=motion.riding(t))
    if t >= 3.4:
        out.update(motion.party(t) if seg == 'A' or t >= T['eye_match'] else motion.party(t))
        if t < T['crash']:
            out.pop('ours')
    if seg == 'A' and t >= 18.0:
        for name in PATIENTS:
            out[name] = getattr(motion, name)(t)
    if seg == 'B':
        out['inmate'], out['strapped'] = motion.inmate(t), motion.strapped(t)
        out.pop('ours', None)
    return out


class Flock:
    def __init__(self, names=(), lod=None, air=True):
        self.lod, self.birds, self.air = lod, {}, None if air else False
        for n in names:
            self.bird(n)

    def bird(self, name):
        if name not in self.birds:
            self.birds[name] = build(name, self.lod)
        return self.birds[name]

    def set(self, t, segment=None, only=None, eye=None):
        """eye: where the camera is, for the breath and the drips (none of them without it)."""
        here = states(t, segment)
        if only is not None:
            here = {k: v for k, v in here.items() if k in only}
        for name, st in here.items():
            if name == 'rider':
                self._ride(t, st, only is None or 'bike' in only)
            else:
                put(self.bird(name), st)
        for name, b in self.birds.items():
            show(b, name in here or (name == 'bike' and 'rider' in here))
        if eye is not None and self.air is not False:
            if self.air is None:
                from .breath import Air
                self.air = Air()
            self.air.set(t, here, eye)
        return here

    def _ride(self, t, st, wheels):
        import bpy
        b = self.bird('rider')
        b._last_M = None
        b._held = np.full_like(b._held, np.inf)
        turn = tuple(math.radians(st[k]) for k in ('roll', 'pitch', 'heading'))
        roots = [b.root]
        if wheels:
            from . import bike
            import ride
            root = self.bird('bike')
            bike.set_bike(root, bike.THETA0 + ride.crank(t), ride.wheel(t), 0.0)
            roots.append(root)
        for r in roots:
            r.rotation_mode, r.rotation_euler = 'XYZ', turn
            r.location, r.scale = (st['x'], st['y'], st['z']), (st['scale'],) * 3
        b.pose(**st['pose'])
        if wheels:
            bpy.context.view_layer.update()
            motion.hold_bars(b, self.birds['bike'])


def show(bird, on):
    """Take a bird out of the picture, or put it back, without touching what its parts say of themselves."""
    import bpy
    root = bird if isinstance(bird, bpy.types.Object) else bird.root
    was = root.get('_shown', True)
    if bool(was) == bool(on):
        return
    root['_shown'] = bool(on)
    sc = bpy.context.scene
    col = bpy.data.collections.get('_away') or bpy.data.collections.new('_away')
    if col.name not in sc.collection.children:
        sc.collection.children.link(col)
        _hide(col, True)
    for ob in root.children_recursive:
        if on:
            for c in [c for c in ob.users_collection if c == col]:
                c.objects.unlink(ob)
            for name in ob.get('_home', '').split('\n'):
                c = bpy.data.collections.get(name) or sc.collection
                if ob.name not in c.objects:
                    c.objects.link(ob)
        else:
            ob['_home'] = '\n'.join(c.name for c in ob.users_collection)
            for c in list(ob.users_collection):
                c.objects.unlink(ob)
            col.objects.link(ob)
