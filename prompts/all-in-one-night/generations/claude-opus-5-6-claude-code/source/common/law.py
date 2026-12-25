"""The law of the film: time, sizes, positions, camera. Only the lead changes these files.
law_new.py: the film with ten worlds (60 s). law_old.py: the clock of the first plan (56 s, seven worlds). The moon, the star and the ridge were built with the old clock and keep it
until they are finished; the assembly moves them later by SHIFT pictures. Which law you get depends on the folder you work in."""
import os as _os, sys as _sys
_w = _os.getcwd() + "/ " + " ".join(_sys.argv); _here = _os.path.dirname(_os.path.abspath(__file__))
OLD_CLOCK = any(x in _w for x in ("christmas/w_moon", "christmas/star", "christmas/ridge")) and "christmas/film" not in _w
exec(compile(open(_here + ("/law_old.py" if OLD_CLOCK else "/law_new.py"), encoding="utf8").read(), "law", "exec"))
NW = len(WORLDS)
if OLD_CLOCK: LATER = 0.0; SHIFT = {}
if OLD_CLOCK and "christmas/ridge" in _w:             # the new way back and the new ending, told in the ridge's own clock (film second = own second + 9.5)
    _n = {"__name__": "law_new"}; exec(compile(open(_here + "/law_new.py", encoding="utf8").read(), "law_new", "exec"), _n); _cam = _n["camera"]; T_END = 50.5; NF = 3030
    def camera(f): return _cam(np.asarray(f) + 570)
    def project(f, X, w=2560, h=1440):
        p, q = camera(f); M = look(p, q); v = (np.asarray(X, float) - p) @ M; s = LENS / SENSOR * w
        return np.stack([w / 2 + s * v[..., 0] / -v[..., 2], h / 2 - s * v[..., 1] / -v[..., 2], -v[..., 2]], -1)
