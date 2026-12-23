"""Take something out of the picture, or put it back, only when that is news. Assigning hide_render, even what it was already, makes
Blender go through the whole scene again before the next picture. merge.py puts this into the builders' modules.

What comes and goes all the time (blinking eyes in the doors, rings of the drips) is shrunk to nothing instead: one object more or
less, and Cycles builds every mesh of the scene anew."""

OFTEN = ('slot_eye', 'drip')
NOTHING, WHOLE = (1e-4, 1e-4, 1e-4), (1.0, 1.0, 1.0)


def hide(ob, off):
    off = bool(off)
    if ob.name.startswith(OFTEN):
        if ob.hide_render or ob.hide_viewport:
            ob.hide_render = ob.hide_viewport = False
        if (ob.delta_scale[0] < 0.5) != off:
            ob.delta_scale = NOTHING if off else WHOLE
        return
    if ob.hide_render != off:
        ob.hide_render = off
    if ob.hide_viewport != off:
        ob.hide_viewport = off
