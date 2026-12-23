"""Rain running down things: rivulets that creep, join and glint, for any wall material."""


def rivulets(t, pos, mask, fine=26.0):
    """0..1 where a thread of water is running now, inside `mask`. Its clock is a value node called TIME."""
    clock = t.n('Value')
    clock.name = 'TIME'
    down = t.n('CombineXYZ', None, X=0.0, Y=0.0, Z=t.math('MULTIPLY', clock.outputs[0], 1.15)).outputs[0]
    wander = t.vmath('ADD', pos, t.vmath('MULTIPLY', t.n('TexNoise', None, Vector=pos, Scale=1.6, Detail=2.0).outputs['Color'], (0.22, 0.22, 0.0)))
    thread = t.noise(t.vmath('MULTIPLY', wander, (fine, fine, 0.32)), 1.0, 2.0, 0.55)
    beads = t.noise(t.vmath('ADD', t.vmath('MULTIPLY', wander, (fine * 0.6, fine * 0.6, 2.3)), down), 1.0, 3.0, 0.62)
    return t.math('MULTIPLY', t.math('MULTIPLY', t.ramp(thread, 0.53, 0.63), t.ramp(beads, 0.36, 0.60, 0.15, 1.0)), mask)


def wetted(t, pos, mask, rough, height, fine=26.0, sheen=0.075):
    """(roughness, height) with water running over them. It keeps to some parts of a wall and leaves others only damp."""
    some = t.ramp(t.noise(t.vmath('MULTIPLY', pos, (1.0, 1.0, 0.35)), 1.1, 3.0, 0.6), 0.44, 0.60)
    r = rivulets(t, pos, t.math('MULTIPLY', mask, some), fine)
    return t.math('ADD', t.math('MULTIPLY', rough, t.math('SUBTRACT', 1.0, r)), t.math('MULTIPLY', r, sheen)), \
        t.math('ADD', height, t.math('MULTIPLY', r, 0.10))
