"""How the happy people look: hair, clothes, colours (linear). The faces are in heads.py (FACE)."""
D = dict
HAIR = {
    "ama": D(style="cloud", col=(.022, .013, .009), stiff=.16, tip=.012, air=6., thick=1.1),
    "yara": D(style="flow", col=(.010, .008, .008), stiff=.05, tip=.0004, air=3., fall=.85, thick=1.6),
    "rosa": D(style="mop", col=(.13, .125, .12), stiff=.16, tip=.012, air=6., thick=1.2),
    "tomas": D(style="messy", col=(.030, .017, .010), stiff=.14, tip=.008, air=6., thick=1.4),
    "opa": D(style="old", col=(.72, .70, .66), stiff=.12, tip=.006, air=6., thick=1.4),
    "kito": D(style="twists", col=(.014, .010, .008), stiff=.06, tip=.002, air=4., thick=1.2),
    "mila": D(style="flow", col=(.16, .080, .035), stiff=.05, tip=.0004, air=3., fall=.85, thick=1.5),
    "beni": D(style="mop", col=(.020, .012, .008), stiff=.14, tip=.010, air=6., thick=1.2),
    "lumi": D(style="short", col=(.026, .013, .007), stiff=.10, tip=.004, air=5., thick=1.3),
}
# set = garments; bare_leg: how far down the thigh the clothes reach (0 = hip, 1 = knee and lower); sleeve: 0 = bare arms
WEAR = {
    "ama": D(h=.0125, sleeve=0., scoop=.06, bare_leg=.0, set=[D(kind="dress", name="dress", ease=.010, hem=.44, flare=.50, scoop=.06)], cols=D(dress=(.80, .36, .035))),
    "yara": D(h=.0130, sleeve=.17, scoop=.05, bare_leg=.15, set=[D(kind="dress", name="dress", ease=.012, hem=.60, flare=.42, scoop=.05, sleeve=.17)], cols=D(dress=(.55, .74, .72))),
    "rosa": D(air=11., fall=1., mu=.4, h=.0130, sleeve=.45, scoop=.05, bare_leg=.35, set=[D(kind="skirt", name="skirt", leg=.86, flare=.45), D(kind="top", name="top", ease=.026, sleeve=.45, hem=.10, scoop=.05, neck=.080, flare=.030)], cols=D(top=(.78, .72, .60), skirt=(.62, .07, .10))),
    "tomas": D(air=10., fall=1., mu=.4, h=.0130, sleeve=.50, scoop=.05, bare_leg=.5, set=[D(kind="trousers", name="trousers", ease=.028, leg=.93, flare=.020), D(kind="top", name="top", ease=.030, flare=.055, sleeve=.50, hem=.15, scoop=.05, neck=.080)], cols=D(top=(.72, .70, .62), trousers=(.10, .20, .30))),
    "opa": D(air=10., fall=1., mu=.4, h=.0130, sleeve=.60, scoop=.03, bare_leg=.5, set=[D(kind="trousers", name="trousers", ease=.028, leg=.90, flare=.020), D(kind="top", name="top", ease=.030, flare=.055, sleeve=.60, hem=.18, scoop=.03, neck=.078)], cols=D(top=(.75, .33, .16), trousers=(.60, .55, .42))),
    "kito": D(air=9., fall=1., mu=.45, h=.0130, sleeve=0., scoop=.10, bare_leg=.5, set=[D(kind="trousers", name="trousers", ease=.034, leg=.93, flare=.045), D(kind="top", name="top", ease=.016, sleeve=0, hem=.12, scoop=.08, neck=.080, flare=.052), D(kind="sash", name="sash", wide=.15, long=.85)], cols=D(top=(.10, .42, .46), trousers=(.76, .66, .46), sash=(.80, .20, .05))),
    "mila": D(h=.0105, sleeve=0., scoop=.03, bare_leg=.0, set=[D(kind="dress", name="dress", ease=.010, hem=.36, flare=.44, scoop=.03, strap=.066)], cols=D(dress=(.82, .60, .10))),
    "beni": D(air=10., fall=1., mu=.4, h=.0100, sleeve=.42, scoop=.01, bare_leg=.1, set=[D(kind="trousers", name="trousers", ease=.022, leg=.44, flare=.012), D(kind="top", name="top", ease=.022, flare=.055, sleeve=.42, hem=.12, scoop=.01, neck=.066)], cols=D(top=(.72, .14, .08), trousers=(.12, .22, .36))),
    "lumi": D(h=.0100, sleeve=.15, scoop=.02, bare_leg=.0, set=[D(kind="dress", name="dress", ease=.010, hem=.26, flare=.42, scoop=.02, strap=.062, sleeve=.15)], cols=D(dress=(.02, .44, .41))),
}
# ourselves at 6, 14, 30 and 75: the same big curls, the same loose linen, each time in another warm colour; hardly any weight, for they dance in space
_c = D(stiff=.10, tip=.012, air=4., fall=.40, thick=1.2, col=(.034, .0145, .0065))
HAIR.update(us6=D(style="curls 6", **_c), us14=D(style="curls 14", **_c), us30=D(style="curls 30", **_c), us75=D(style="curls 75", **{**_c, "col": (.40, .385, .36)}))
_w = lambda h, ease, leg, flare, neck, scoop, top, trousers, sleeve=.56: D(air=8., fall=.38, mu=.4, h=h, sleeve=sleeve, scoop=scoop, bare_leg=.5, set=[D(kind="trousers", name="trousers", ease=ease, leg=leg, flare=flare), D(kind="top", name="top", ease=ease + .002, flare=.060, sleeve=sleeve, hem=.17, scoop=scoop, neck=neck)], cols=D(top=top, trousers=trousers))
WEAR.update(us6=_w(.0102, .024, .84, .020, .066, .02, (.86, .50, .10), (.62, .54, .42)), us14=_w(.0125, .030, .90, .034, .074, .04, (.80, .23, .14), (.72, .66, .54)), us30=_w(.0130, .031, .92, .036, .080, .05, (.84, .77, .62), (.42, .33, .22)), us75=_w(.0130, .030, .92, .026, .079, .04, (.10, .37, .36), (.74, .69, .59)))
try:
    from heads import FACE
except Exception:
    FACE = {}
