"""City: materials. Everything is computed: rooms behind the windows, bricks, stone blocks, slates, snow, streets, clouds."""
from parts.city_kit import *
AMBER = (1.0, .50, .19)
LEVEL = dict(window=4.6, street=.42, lit=.50)      # brightness of rooms, of street light on walls, share of lit rooms

OWN = .2731      # number of our own building: more of its rooms are lit, more people stand at the windows
def ids():
    """(room, window, house numbers made different for every copy)"""
    a, w, h = xyz(attr('a1')); i = attr('iid', 'INSTANCER', 'Fac'); return a, w, h, i
def room(a, h, i):
    """is this room lit (0 or 1), its colour, its brightness"""
    r1, r2, r3 = white(a * 911.0, i * 377.0, 1.7); q1, q2, q3 = white(h * 531.0, i * 377.0, 9.1)
    own = ab(h - OWN) < .0004; lit = mx((r1 < mx(LEVEL['lit'] * .45 + LEVEL['lit'] * 1.1 * q2, own * .66)) * (a > 1e-5), a > 1.0)
    tone = ramp(r2, [(0, (1, .50, .16)), (.2, (1, .61, .26)), (.4, (1, .44, .12)), (.58, (1, .70, .37)), (.75, (1, .54, .20)), (.90, (1, .80, .54)), (.95, (.96, .33, .13)), (.985, (.66, .78, 1))], 'CONSTANT')
    return lit, tone, r3 * r3 * r3 * 1.9 + .26
def streetglow(v, k=1.0):
    p = nd('ShaderNodeNewGeometry', 'Position'); n = noise(p, .05, 1.0); return tint(vec(*AMBER), ex(mx(v, 0.0) * (-1 / 5.5)) * sat(n * 2.4 - .55) * LEVEL['street'] * k)

def glass():
    with NewMat('c_glass') as m:
        a, w, h, i = ids(); ww, wh, geo = xyz(attr('a2')); uv = nd('ShaderNodeUVMap', uv_map='uv'); u, v, _ = xyz(uv); lit, tone, bri = room(a, h, i); w1, w2, w3 = white(w * 733.0, i * 377.0, 4.4); r1, r2, r3 = white(a * 613.0, i * 377.0, 8.8)
        g = nd('ShaderNodeNewGeometry', 'Incoming'); N = nd('ShaderNodeNewGeometry', 'Normal'); U = VM('NORMALIZE', VM('CROSS_PRODUCT', (0, 0, 1), N))
        du = VM('DOT_PRODUCT', g, U) * -1.0; dv = xyz(g)[2] * -1.0; dw = mx(VM('DOT_PRODUCT', g, N), .02)
        hw = r1 * 1.4 + 1.5; u0 = (r2 - .5) * 1.4; v0 = -.85; v1 = wh + .45; rd = r3 * 2.2 + 3.0
        big = lambda x: M('SIGN', x) * mx(ab(x), 1e-4)
        tu = (u0 + M('SIGN', du) * hw - u) / big(du); tv = ((dv > 0.0) * (v1 - v0) + v0 - v) / big(dv); tw = rd / dw; t = mn(mn(tu, tv), tw)
        hu, hv, hd = u + du * t, v + dv * t, dw * t; back = (tw < mn(tu, tv) + 1e-4); side = (tu < mn(tv, tw) + 1e-4) * (1.0 - back); up = (dv > 0.0) * (1.0 - back) * (1.0 - side)
        paper = ramp(r3, [(0, (.62, .55, .42)), (.22, (.40, .45, .36)), (.4, (.52, .30, .22)), (.55, (.40, .42, .46)), (.7, (.66, .56, .34)), (.85, (.70, .66, .58))], 'CONSTANT')
        stripe = sn((hu + hd) * 26.0) * .06 + 1.0; pic = (ab(hu - u0 - (w1 - .5) * 1.6) < .32) * (ab(hv - .95) < .26) * back; case = (ab(hu - u0 - (r1 - .5) * 3.0) < .5) * (hv < 1.05) * back
        col = mix(back + side, mix(up, (.17, .095, .05), (.72, .69, .62)), tint(paper, stripe)); col = mix(pic * .8, col, (.12, .10, .09)); col = mix(case * .85, col, (.10, .055, .03))
        lu, lv, ld = u0, v1 - .62, rd * .5; d2 = (hu - lu) * (hu - lu) + (hv - lv) * (hv - lv) + (hd - ld) * (hd - ld); E = 1.35 / (d2 + .55) + .20
        c = tint(col, E)
        # hanging lamp: how close the line of sight passes it
        pu, pv = lu - u, lv - v; dd = du * du + dv * dv + dw * dw; s = (pu * du + pv * dv + ld * dw) / dd; mu, mv, md = pu - du * s, pv - dv * s, ld - dw * s; miss = M('SQRT', mu * mu + mv * mv + md * md)
        c = VM('ADD', c, tint((1, .93, .8), (1.0 - step(miss, .10, .21)) * 2.6 * (r2 > .35)))
        # furniture and people as dark shapes at some depth
        def at(depth): k = depth / dw; return u + du * k, v + dv * k
        fu, fv = at(rd * .6); sofa = (fv < v0 + .55 + .35 * r1) * (ab(fu - u0 - (r2 - .5) * 1.8) < .85); c = tint(c, 1.0 - .72 * sofa)
        qu, qv = at(w2 * .9 + .55); px = (w1 - .5) * ww * .7; e1 = (qu - px) / .105; e2 = (qv - .74) / .135; head = (e1 * e1 + e2 * e2 < 1.0); body = (ab(qu - px) < M('SQRT', sat((.60 - qv) / .16)) * .225); own = ab(h - OWN) < .0004; man = mx(head, body) * (w3 > .84 - own * .26)
        qx = px + .52; f1 = (qu - qx) / .10; f2 = (qv - .66) / .125; man = mx(man, mx((f1 * f1 + f2 * f2 < 1.0), (ab(qu - qx) < M('SQRT', sat((.52 - qv) / .16)) * .20)) * (w3 > .92)); c = tint(c, 1.0 - .93 * man)
        su, sv = at(.12); leaf = noise(vec(su, sv, w * 40.0), 13.0, 2.0); plant = (sv < leaf * .85 * (1.0 - ab(su - (w2 - .5) * ww * .6) * 3.2)) * (w1 > .70); c = tint(c, 1.0 - .88 * plant)
        # curtains: pulled aside, thin and closed, or a blind half way down
        cu, cv = at(.08); fold = sn(cu * 46.0 + w1 * 20.0 + sn(cu * 17.0) * 1.4) * .22 + .78; open_ = ww * .5 * (w2 * .62 + .34); aside = step(ab(cu), open_, open_ + .03 + .10 * (1.0 - cv / wh)); thin = (r2 > .72); blind = step(cv, wh * (1.0 - .75 * w1), wh * (1.0 - .75 * w1) + .015) * (r1 > .80)
        cloth = tint(mix(r3, (.80, .62, .42), (.62, .60, .55)), fold * (.30 + .42 * cv / wh)); c = mix(mx(aside, thin * .72), c, cloth); c = mix(blind, c, tint((.72, .60, .42), .42))
        glowc = VM('MULTIPLY', c, tone); glowc = tint(glowc, lit * bri * LEVEL['window'] * (w1 * w1 * .9 + .55))
        dark = tint((.0016, .0019, .0026), 1.0); em = VM('ADD', glowc, dark)
        # glazing bars where the house has no real ones; frost in the corners
        bars = mx(mx(step(ab(u), ww * .5 - .085, ww * .5 - .065), step(ab(v - wh * .5), wh * .5 - .085, wh * .5 - .065)), mx(1.0 - step(ab(u), .028, .042), 1.0 - step(ab(v - wh * .68), .025, .038))) * (geo < .5)
        fro = noise(vec(u, v, w * 30.0), 6.0, 4.0, .65); frost = step(fro + .30 * step(ab(u), ww * .15, ww * .5) - .9 * v / wh, .62, .80) * .7
        em = tint(em, (1.0 - bars * .985) * (1.0 - frost * .55)); q1, q2, q3 = white(h * 531.0, i * 377.0, 3.3)
        base = mix(bars, mix(frost, (.004, .004, .005), (.45, .5, .58)), ramp(q1, [(0, (.40, .39, .36)), (.45, (.10, .055, .035)), (.7, (.05, .075, .06)), (.85, (.32, .30, .27))], 'CONSTANT'))
        wav = bump(noise(vec(u, v, w * 9.0), 1.6, 1.0), .006, 1.0)
        m.out(surf(base, mix_f(mx(bars, frost), .05, .7), 0.0, em, wav, .55))
    return m.m
def mix_f(f, a, b): return (b - a) * f + a if not isinstance(f, (int, float)) else a + (b - a) * f

PAL = [(0, (.115, .058, .040)), (.12, (.170, .135, .100)), (.24, (.090, .085, .082)), (.35, (.205, .150, .085)), (.47, (.075, .040, .032)), (.58, (.150, .142, .130)), (.69, (.185, .110, .070)), (.80, (.105, .110, .095)), (.90, (.230, .200, .155))]
def wall():
    with NewMat('c_wall') as m:
        a, w, h, i = ids(); kind = xyz(attr('a2'))[2]; uv = nd('ShaderNodeUVMap', uv_map='uv'); u, v, _ = xyz(uv); h1, h2, h3 = white(h * 531.0, i * 377.0, 2.2); col = mix((kind > 1.1) * (kind < 1.5), ramp(h1, PAL, 'CONSTANT'), (.30, .262, .205))
        seed = h1 * 60.0; big = noise(vec(u, v, seed), .22, 4.0, .6); strk = noise(vec(u * 2.4, v * .10, seed), 1.0, 4.0, .6); fine = noise(vec(u, v, seed), 5.0, 3.0, .7)
        def bond(bw, bh, joint):
            y = v / bh; row = fl(y); x = u / bw + (M('MODULO', row, 2.0)) * .5; r = white(fl(x), row, seed)[0]; return r, mx(step(ab(fr_(x) - .5), .5 - joint / bw, .5 - joint / bw * .35), step(ab(fr_(y) - .5), .5 - joint / bh, .5 - joint / bh * .35))
        br, bj = bond(.25, .077, .010); sr, sj = bond(.98, .44, .016); isb = (kind < .5); iss = (kind > .5) * (kind < 1.5); nb, ns = near(30, 95), near(90, 260)
        c = tint(col, (big * 1.25 + .38) * (strk * .7 + .62)); c = tint(c, 1.0 + isb * nb * (br - .5) * .9 + iss * ns * (sr - .5) * .55 + (fine - .5) * .35 * near(20, 70)); j = isb * bj * nb + iss * sj * ns
        c = mix(j * .55, c, tint((.20, .19, .175), mix_f(iss, 1.0, .35))); blown = step(noise(vec(u * .9, v * 1.5, seed), 1.1, 5.0, .7), .665, .72) * .75; c = mix(blown, c, (.62, .67, .76))
        hgt = (1.0 - j) + fine * .4 + blown; m.out(surf(c, .88, 0, VM('MULTIPLY', c, streetglow(v)), bump(hgt, .012, near(12, 45) * .8), .2, 6.0))
    return m.m
def trim():
    with NewMat('c_trim') as m:
        a, w, h, i = ids(); uv = nd('ShaderNodeUVMap', uv_map='uv'); u, v, _ = xyz(uv); h1, h2, h3 = white(h * 531.0, i * 377.0, 2.2); p = nd('ShaderNodeNewGeometry', 'Position'); lit, tone, bri = room(a, h, i)
        n1, n2 = noise(p, .5, 4.0, .6), noise(VM('MULTIPLY', p, (3.0, 3.0, .35)), 1.0, 3.0); c = mix(.55, ramp(h1, PAL, 'CONSTANT'), mix(h2, (.26, .235, .195), (.16, .155, .15))); kd = xyz(attr('a2'))[2]; c = mix((kd > 1.1) * (kd < 1.5), c, (.36, .32, .255)); c = tint(c, (n1 * 1.1 + .42) * (n2 * .8 + .6))
        m.out(surf(c, .85, 0, VM('MULTIPLY', c, VM('ADD', streetglow(v), tint(tone, lit * bri * .055))), bump(noise(p, 9.0, 4.0, .65), .01, near(10, 40)), .2, 6.0))
    return m.m
SNOW = (.70, .755, .845)
def snow():
    with NewMat('c_snow') as m:
        a, w, h, i = ids(); p = nd('ShaderNodeNewGeometry', 'Position'); lit, tone, bri = room(a, h, i); n = noise(p, .8, 5.0, .62); grain = noise(p, 26.0, 2.0, .6); soot = step(noise(p, .23, 3.0), .52, .75) * .16
        c = tint(SNOW, 1.0 - soot + (n - .5) * .10); pat = sat(noise(p, .031, 2.0) * 4.2 - 2.1); e = VM('ADD', VM('MULTIPLY', c, tint(tone, lit * bri * .15)), tint((1, .55, .25), pat * .020)); rip = noise(VM('MULTIPLY', p, (1.0, 1.0, 2.6)), .34, 3.0, .55); hgt = n * .30 + rip * .55 + grain * .012 * near(6, 30) + noise(p, 4.0, 3.0, .6) * .05
        m.out(surf(c, .92, 0, e, bump(hgt, .35, .55), .25))
    return m.m
def slate():
    with NewMat('c_slate') as m:
        a, w, h, i = ids(); uv = nd('ShaderNodeUVMap', uv_map='uv'); u, v, _ = xyz(uv); h1, h2, h3 = white(h * 531.0, i * 377.0, 6.6); y = v / .24; row = fl(y); x = u / .26 + M('MODULO', row, 2.0) * .5; r = white(fl(x), row, h1 * 60.0)[0]; f = fr_(y); nb = near(20, 62)
        c = ramp(h2, [(0, (.062, .066, .078)), (.45, (.078, .070, .066)), (.65, (.110, .052, .036)), (.85, (.056, .066, .064))], 'CONSTANT'); c = tint(c, 1.0 + (r - .5) * 1.0 * nb); lay = step(noise(vec(u, v, h1 * 60.0), .9, 5.0, .68), .40, .66)
        c = mix(sat(lay * .60 + (1.0 - step(f, .05, .28)) * .5 * nb * step(noise(vec(u, v, 4.0), .6, 4.0, .7), .42, .66)), c, SNOW); m.out(surf(c, .62, 0, None, bump(f * -1.0 + r * .4, .02, nb), .4))
    return m.m
def plain(name, col, rough=.6, metal=0.0, var=.5, sc=3.0):
    with NewMat(name) as m: p = nd('ShaderNodeNewGeometry', 'Position'); m.out(surf(tint(col, noise(p, sc, 4.0, .6) * 2 * var + 1 - var), rough, metal, None, None, .35))
    return m.m
def frame():
    with NewMat('c_frame') as m:
        a, w, h, i = ids(); q1, q2, q3 = white(h * 531.0, i * 377.0, 3.3); lit, tone, bri = room(a, h, i); p = nd('ShaderNodeNewGeometry', 'Position'); c = tint(ramp(q1, [(0, (.40, .39, .36)), (.45, (.10, .055, .035)), (.7, (.05, .075, .06)), (.85, (.32, .30, .27))], 'CONSTANT'), noise(p, 6.0, 3.0) * .8 + .6)
        m.out(surf(c, .55, 0, VM('MULTIPLY', c, tint(tone, lit * bri * .12)), None, .4))
    return m.m
def house_mats(): return dict(wall=wall(), trim=trim(), snow=snow(), glass=glass(), frame=frame(), slate=slate(), metal=plain('c_metal', (.035, .037, .036), .5, .3), dark=plain('c_dark', (.060, .036, .027), .8))

def ground():
    """terrain: snow, darker where people and cars go, lit by the street lamps. Attribute st: 1 in a street"""
    with NewMat('c_ground') as m:
        p = nd('ShaderNodeNewGeometry', 'Position'); st = attr('st', out='Fac'); n = noise(p, .5, 5.0, .65); wood = attr('wood', out='Fac')
        c = mix(sat(st * 1.3 - .25) * step(n, .40, .60) * .8, SNOW, (.16, .155, .16)); tr = noise(p, .22, 6.0, .75); c = mix(wood * step(tr, .40, .56), c, (.014, .017, .019))
        lum = noise(p, .045, 1.0); m.out(surf(c, .85, 0, VM('MULTIPLY', c, tint(vec(*AMBER), st * sat(lum * 2.6 - .45) * .60)), bump(n, .3, .5), .25))
    return m.m
def water():
    with NewMat('c_water') as m:
        p = nd('ShaderNodeNewGeometry', 'Position'); n = noise(p, .085, 5.0, .62, .6); ice = step(n, .50, .53); edge = noise(p, .5, 3.0); wv = noise(VM('MULTIPLY', p, (.5, 1.6, 1.0)), .8, 3.0, .6)
        m.out(surf(mix(ice, (.004, .006, .009), tint(SNOW, edge * .4 + .6)), mix_f(ice, .12, .9), 0, None, bump(mix_f(ice, wv * .30, n * 6.0), .12, .5), .5))
    return m.m
def clouds(gain=1.55, base=430.0):
    """the winter sky: a low layer of cloud with the light of the city on its underside, a darker blue gap here and there"""
    nt = bpy.context.scene.world.node_tree; old = G.nt; G.nt = nt; bg = nt.nodes['Background']; d = nd('ShaderNodeTexCoord', 'Generated'); x, y, z = xyz(d); zz = mx(z, 0.0) + .10; px, py = x / zz, y / zz
    q = vec(px * .55 + 3.1, py * .42 + 7.7, 0.0); warp = noise(q, .9, 3.0, .5); n = noise(vec(px * .55 + warp * .9, py * .42 - warp * .7, 1.7), 1.15, 7.0, .56); f = noise(vec(px * .9, py * .5 + warp, 5.2), 3.2, 5.0, .6)
    dens = step(n * .8 + f * .2, .36, .66); el = M('POWER', sat(z), .55)
    lowc = ramp(el, [(0, (.150, .102, .072)), (.20, (.118, .092, .078)), (.42, (.078, .074, .078)), (.72, (.039, .044, .054)), (1, (.026, .032, .043))]); gap = ramp(el, [(0, (.095, .070, .056)), (.25, (.046, .045, .050)), (.5, (.024, .027, .035)), (1, (.0135, .0170, .0250))])
    c = mix(dens, gap, lowc); c = tint(c, (f * .55 + .72) * (n * .7 + .65)); c = mix(step(z, -.10, -.01), (.030, .026, .024), c); dr = Vector((69.7, 368.4, 100)).normalized(); cs = VM('DOT_PRODUCT', d, tuple(dr)); gl = nd('ShaderNodeValue'); gl.k.node.name = 'gold'; gl.k.node.outputs[0].default_value = .5; halo = ex((cs - 1.0) * 110.0) * .085 + ex((cs - 1.0) * 16.0) * .026; c = VM('ADD', c, tint((1, .60, .27), halo * gl * (n * 1.5 + .15) * step(z, -.02, .03))); ga = nd('ShaderNodeValue'); ga.k.node.name = 'gala'; ga.k.node.outputs[0].default_value = 0.0; c = VM('ADD', c, tint(mix(sat(z * 1.6), (1, .60, .28), (1, .52, .24)), (ex(mx(z, 0.0) * -4.6) * .21 + .014) * ga * (step(n, .30, .72) * 1.35 + f * .35 + .10) * step(y, -.35, .75) * step(z, -.03, .03))); feed(bg.inputs[0], c); bg.inputs[1].default_value = gain; G.nt = old
