"""The largest doll of every row, painted as the owner of the room. Coordinates "p": z 0..1 height, face towards -y (as in mats.doll)."""
import numpy as np

from wallc.bl import N, material


def painted(kind):
    m, n = material("DOLL_" + kind)
    x, y, z = n.sep(n.attr("p", "Vector"))
    a = n.math("ARCTAN2", x, n.math("MULTIPLY", y, -1))
    sub = lambda v, k: n.math("SUBTRACT", v, k)

    def polar(cz, sx=.31, sz=1.0):
        u, v = n.math("MULTIPLY", a, sx), n.math("MULTIPLY", sub(z, cz), sz)
        return n.math("SQRT", n.math("ADD", n.math("MULTIPLY", u, u), n.math("MULTIPLY", v, v))), n.math("ARCTAN2", u, v), u, v

    def disc(cz, r, sx=.31, sz=1.0, ca=0.0):
        u, v = n.math("MULTIPLY", sub(a, ca), sx), n.math("MULTIPLY", sub(z, cz), sz)
        return n.ramp(n.math("SQRT", n.math("ADD", n.math("MULTIPLY", u, u), n.math("MULTIPLY", v, v))), r * 1.03, r * .97)

    hem = n.ramp(n.math("ABSOLUTE", sub(z, .50)), .024, .020)
    gold = (.44, .30, .09)
    if kind == "mole":
        c = n.mix((.055, .034, .022), (.014, .011, .010), n.ramp(z, .47, .49))
        r, t, u, v = polar(.74)
        ray = n.math("MULTIPLY", n.ramp(n.math("COSINE", n.math("MULTIPLY", t, 11)), -.25, .1), n.math("MULTIPLY", n.ramp(r, .125, .115), n.ramp(r, .030, .034)))
        c = n.mix(c, (.66, .22, .19), ray)
        c = n.mix(c, (.72, .32, .27), n.ramp(r, .046, .042))
        for s in (-1, 1):
            c = n.mix(c, (.05, .012, .010), disc(.74, .012, ca=s * .055))
            c = n.mix(c, (.62, .26, .20), n.math("MULTIPLY", disc(.33, .075, ca=s * .75), n.ramp(z, .20, .22)))
    elif kind == "mushrooms":
        c = n.mix((.21, .13, .07), (.62, .54, .42), n.ramp(z, .49, .47))
        c = n.mix(c, (.50, .33, .18), n.ramp(z, .66, .68))
        c = n.mix(c, (.70, .62, .50), n.math("MULTIPLY", n.ramp(n.voro(n.comb(n.math("MULTIPLY", a, 1.3), n.math("MULTIPLY", z, 5), 0), 2.4), .20, .16), n.ramp(z, .68, .70)))
        g = n.ramp(n.math("SINE", n.math("MULTIPLY", a, 46)), -.2, .2)
        c = n.mix(c, n.mix((.30, .20, .12), (.60, .48, .34), g), n.math("MULTIPLY", n.ramp(z, .57, .58), n.ramp(z, .67, .66)))
    elif kind == "snail":
        c = n.mix((.20, .125, .065), (.36, .255, .15), n.ramp(z, .47, .49))
        r, t, u, v = polar(.29)
        sp = n.math("FRACT", n.math("SUBTRACT", n.math("MULTIPLY", n.math("LOGARITHM", n.math("ADD", r, .004), 2.718), 1.35), n.math("DIVIDE", t, 6.2832)))
        sh = n.mix((.66, .50, .30), (.17, .075, .032), n.ramp(n.math("ABSOLUTE", sub(sp, .5)), .13, .08))
        c = n.mix(c, sh, n.ramp(r, .178, .172))
        for s in (-1, 1):
            st = n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", sub(a, s * .22)), .040, .030), n.math("MULTIPLY", n.ramp(z, .74, .75), n.ramp(z, .88, .87)))
            c = n.mix(c, (.55, .41, .26), st)
            c = n.mix(c, (.012, .010, .010), disc(.88, .024, ca=s * .22))
    elif kind == "hermit":
        c = n.mix((.15, .062, .026), (.46, .115, .045), n.ramp(z, .47, .49))
        q = n.math("MAXIMUM", n.math("DIVIDE", n.math("ABSOLUTE", a), .62), n.math("DIVIDE", n.math("ABSOLUTE", sub(z, .28)), .135))
        c = n.mix(c, (.30, .15, .065), n.ramp(q, 1.02, .98))
        c = n.mix(c, n.mix((.50, .40, .24), (.20, .12, .06), n.ramp(n.math("SINE", n.math("MULTIPLY", a, 60)), -.2, .2)), n.math("MULTIPLY", n.ramp(q, .80, .76), n.ramp(a, .16, .14)))
        c = n.mix(c, (.80, .50, .15), disc(.31, .062, ca=.38))
        for s in (-1, 1):
            c = n.mix(c, (.66, .40, .22), n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", sub(a, s * .20)), .045, .035), n.math("MULTIPLY", n.ramp(z, .70, .71), n.ramp(z, .85, .84))))
            c = n.mix(c, (.010, .009, .009), disc(.86, .026, ca=s * .20))
    else:
        c = n.mix((.10, .066, .036), (.52, .40, .24), n.ramp(z, .47, .49))
        for s in (-1, 1):
            w = n.math("ABSOLUTE", n.math("SUBTRACT", n.math("MULTIPLY", a, s), n.math("ADD", .16, n.math("MULTIPLY", n.math("ABSOLUTE", sub(z, .66)), 2.6))))
            c = n.mix(c, (.095, .060, .032), n.math("MULTIPLY", n.ramp(w, .050, .038), n.ramp(n.math("ABSOLUTE", sub(z, .68)), .17, .165)))
            c = n.mix(c, (.02, .013, .008), disc(.815, .013, ca=s * .10))
        c = n.mix(c, (.105, .068, .036), n.math("MULTIPLY", n.ramp(n.math("ABSOLUTE", a), .105, .085), n.ramp(z, .86, .85)))
    c = n.mix(c, gold, hem)
    c = n.mix(c, (.03, .015, .008), n.ramp(n.math("ABSOLUTE", sub(z, .455)), .004, .002))
    c = n.mix(c, (.36, .24, .13), n.ramp(n.noise(n.attr("p", "Vector"), 6, 6, .75), .64, .70, 0, .6))
    n.out(n.principled(Base_Color=c, Roughness=.30, Coat_Weight=.5, Coat_Roughness=.12))
    return m
