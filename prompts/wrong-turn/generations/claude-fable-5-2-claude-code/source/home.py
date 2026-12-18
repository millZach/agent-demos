"""HOME: back in the cockpit. His mug hand is still made of thread, and Dot finally points left.
Used by cockpit.py when CAST=home."""
from cast import *
import act, hands, skinhands as SH, yarn as YN
A_ = lambda *v: np.array(v, float)
H = lambda c: np.array(hexc(c)[:3])
S_ = {}

def wind(sdf, C, r0, pitch, cap=0.):
    """One continuous winding round a centre line, pressed onto the surface. cap closes the far end."""
    C = YN.resample(C, .01)[0]; T, N, B = frames(C); s = np.linspace(0, 1, len(C)); L = len(C) * .01; n = int(L / pitch * 60); q = np.linspace(0, len(C) - 1, n); i = q.astype(int); a = q * .01 / pitch * TAU; d = N[i] * np.cos(a)[:, None] + B[i] * np.sin(a)[:, None]; c = C[i]; t = np.full(n, r0)
    for _ in range(40): t = np.clip(t - .75 * sdf(np.float32(c + d * t[:, None])), .02, r0)
    P = c + d * t[:, None]
    if cap:
        m = int(cap / pitch * 60); k = np.linspace(0, 1, m); a2 = a[-1] + k * cap / pitch * TAU; e = C[-1]; d2 = (N[-1] * np.cos(a2)[:, None] + B[-1] * np.sin(a2)[:, None]) * np.cos(k * 1.45)[:, None] + T[-1] * np.sin(k * 1.45)[:, None]; t2 = np.full(m, r0)
        for _ in range(40): t2 = np.clip(t2 - .75 * sdf(np.float32(e + d2 * t2[:, None])), .02, r0)
        P = np.concatenate([P, e + d2 * t2[:, None]])
    return P

def build(P, D):
    o, nails = P['handR']; o.hide_render = True
    for g in nails: g.hide_render = True
    S_['skin'] = [o] + list(nails); S_['lay'] = []
    M = P['mug']; q = SH.grip_pose(); w, arm, pad = A_(*q['wrist']), SH.unit(q['arm']), SH.unit(q['pad']); F, R = q['F'], q['R']; side = F[3][0] - F[0][0]; TM = YN.wool_thread('thread_h')
    def palm(p):
        d = None
        for i in range(4): m = capsule(p, w + side * (i / 3 - .5) * .56, F[i][0], .145, R[i][0] * 1.10); d = m if d is None else U(d, m, .16)
        mid = sum(f[0] for f in F) / 4; d = U(d, capsule(p, w, w + arm * .62, .190, .200), .16); return U(d, capsule(p, w + (A_(*q['T'][0]) - w) * .18 + pad * .04, q['T'][0], .150, q['TR'][0] * 1.08), .10)
    r, pitch = .0255, .0475; base, hi = H('#DE3F04'), H('#FF7A12'); mid = sum(f[0] for f in F) / 4; tint = lambda X, k: np.clip(base * (1 - k) + hi * k, 0, 1)
    def lay(X, f, k): X = X[np.concatenate([[True], np.linalg.norm(np.diff(X, axis=0), axis=1) > 1e-5])]; _, n = SH.project(f, X, 1); S_['lay'].append((X + n * r * .6, n, tint(X, k), int(k * 100)))
    lay(wind(palm, [w + arm * .50, w + arm * .2, w * .5 + mid * .5, mid + (mid - w) * .10], .62, pitch, .16), palm, .18)
    for i, (J, rr) in enumerate(list(zip(F, R)) + [(q['T'], q['TR'])]):
        J = [A_(*j) for j in J]; C = bez(J, 120); f = lambda p, J=J, rr=rr: SH.U(capsule(p, J[0], J[1], rr[0], rr[1]), capsule(p, J[1], J[2], rr[1], rr[2]), .05) if len(J) == 3 else U(U(capsule(p, J[0], J[1], rr[0], rr[1]), capsule(p, J[1], J[2], rr[1], rr[2]), .05), capsule(p, J[2], J[3], rr[2], rr[3]), .05); lay(wind(f, C, rr[0] * 1.5, pitch, rr[-1] * 1.35), f, .10 + .09 * i)
    S_['lay'] = S_['lay'][1:] + S_['lay'][:1]; S_['M'], S_['TM'], S_['col'], S_['cut'] = M, TM, base, None
    S_['core'] = sculpt('hcore', lambda p: SH.hand(p, **q) + .018, *SH.BOX['grip'], .014, Mat('hcore', '#3A1002', .95).m, M)
    e = F[0][-1] + A_(-.02, -.10, -.04); YN.yarn('loose', bez([F[0][-1], e, e + A_(-.14, -.10, -.16), e + A_(-.10, -.12, -.52), e + A_(-.30, -.06, -.82), e + A_(-.22, -.16, -1.15)], 300), None, base, r, TM, M, fuzz=1.)

from act import kf, seg, decay, blink, ring, io, EASE
LAND = .95; UNDO = 2.20; LOOK = 3.60; GIVE = 4.45; DUR = 7.0
def pose(t, P, D, CO, co, cam, aim):
    act.pose(.2, P, D, CO, co, cam, aim); ob, b = bpy.data.objects, act.base; cam.clip_start = .004; br = math.sin(t * 1.9); fl = io(1 - seg(t, .35, LAND))  # fl: the last of the weightlessness
    # ---- he looks at the hand, then at Dot, then where Dot is pointing
    yaw = kf(t, (0, .16), (1.15, .16), (1.5, .16), (LOOK - .05, .18), (LOOK + .32, .47), (GIVE + .85, .47), (GIVE + 1.30, -.26), (DUR, -.30)); pit = kf(t, (0, .02), (.95, .02), (1.08, .10, 'out2'), (1.30, .05), (1.40, .05), (1.75, .22), (LOOK - .05, .20), (LOOK + .32, .03), (GIVE + .85, .05), (GIVE + 1.3, .02)); P['head'].rotation_euler = (pit + .010 * br, -.05 + .05 * kf(t, (2.0, 0.), (2.25, 1.), (2.75, 1.), (3.0, 0.)), yaw); P['head'].location.z = 5.15 + .018 * br
    ey = kf(t, (0, (.04, .05)), (1.28, (.04, .05)), (1.36, (.46, .13), 'snap'), (2.10, (.46, .13)), (2.16, (.44, -.02), 'snap'), (2.40, (.44, -.02)), (2.46, (.47, .14), 'snap'), (LOOK - .10, (.46, .13)), (LOOK - .02, (.13, .42), 'snap'), (GIVE + .62, (.13, .36)), (GIVE + .70, (.26, .40), 'snap'), (GIVE + .98, (.26, .40)), (GIVE + 1.06, (.04, -.44), 'snap'), (DUR, (.04, -.36))); up = kf(t, (1.36, 0.), (1.50, 1., 'out2'), (LOOK - .05, .9), (LOOK + .2, 0.), (GIVE + .68, 0.), (GIVE + .82, .9, 'out2'), (DUR, .55)); flat = kf(t, (LOOK + .05, 0.), (LOOK + .3, 1.), (GIVE + .66, 1.), (GIVE + .8, 0.)); bl = blink(t, .98, 2.28, LOOK - .06, 3.98, GIVE + 1.02, 6.45); lo = -.16 - .20 * up + .12 * flat; lo += (.62 - lo) * bl
    for n in 'LR': s = -1 if n == 'L' else 1; P['eye' + n].rotation_euler = (ey[0], 0, ey[1]); P['lidU' + n].rotation_euler = (lo + ey[0] * .18, 0, 0); P['lidD' + n].rotation_euler = (.46, 0, 0); P['brow' + n].location = b('brow' + n) + Vector((0, -.02 * up, .12 * up - .03 * flat)); P['brow' + n].rotation_euler = (0, s * (.12 * up - .16 * flat), 0)
    P['hat'].location = b('hat') + Vector((-.10 * fl, 0, .85 * fl + .05 * abs(ring(t, LAND, 17, .14)))); P['hat'].rotation_euler = (-.16 + .12 * fl, .05 - .30 * fl, .15 * fl)
    lift = kf(t, (1.45, 0.), (1.95, 1.), (LOOK - .1, 1.), (LOOK + .5, .25), (DUR, .15)); tw = kf(t, (1.9, 0.), (2.2, .30), (2.45, .30), (2.75, -.22), (3.05, -.05), (LOOK, 0.)); P['mug'].location = b('mug') + Vector((.05 * lift, -.12 * lift, .34 * lift + .015 * br + .05 * ring(t, LAND, 15, .15))); P['mug'].rotation_euler = (.04 + .05 * tw, -.06 + .04 * ring(t, LAND, 14, .2), .12 + tw); P['reach']('R', P['mug'], SH.grip_pose()); ob['coffee'].location = (0, 0, -.26 * fl); P['root'].location.z = .10 * fl
    # the coffee comes home one drop at a time
    top = b('mug') + P['root'].location * 0 + Vector((0, 0, .46)); W_ = P['root'].matrix_world.translation if False else Vector((-1.75, 0, 0))
    for i, o in enumerate(act._made['drops']):
        d1 = .38 + .065 * i; o.hide_render = not (0. < t < d1)
        if o.hide_render: continue
        rs = [.13, .085, .06, .105, .045, .07, .035, .05, .03][i]; m = P['mug'].matrix_world.translation; e = Vector((m.x, m.y, m.z + .30)); hi_ = e + Vector((.5 * math.sin(i * 2.1), .12 * math.cos(i * 3.), 1.5 + .35 * i)); k = EASE['in2'](seg(t, 0, d1)); o.location = hi_.lerp(e, k); o.data.vertices.foreach_set('co', np.float32(act._made['dir'] * rs * np.array([.86, .86, 1.3])).ravel()); o.data.update()
    # ---- one shake and it comes undone, from the fingertips back, into a heap on the desk
    u = EASE['in2'](seg(t, UNDO, UNDO + .95)) ** .75; lay, M, TM = S_['lay'], S_['M'], S_['TM']; S_['core'].hide_render = u > 0
    for o in S_['skin']: o.hide_render = u <= 0
    size = [len(L_[0]) for L_ in lay]; tot = sum(size); done = u * tot; end = None
    if S_['cut'] != u:
        YN.drop('hthread', 'hthread_fuzz'); acc = 0; S_['cut'] = u; S_['end'] = None
        for (X, n, col, sd), m in zip(lay, size):
            k = min(1, max(0, (done - acc) / m)); acc += m
            if k < 1: YN.yarn('hthread', X[::-1], n[::-1], col, .0255, TM, M, fuzz=.5, seed=sd, n=m, cut=int(k * m)); S_['end'] = S_['end'] if S_['end'] is not None else X[::-1][min(m - 1, int(k * m))]
    for o in bpy.data.objects:
        if o.name.startswith('loose'): o.hide_render = u > 0
    YN.drop('strand', 'strand_fuzz', 'heap', 'heap_fuzz')
    if u > 0:
        bpy.context.view_layer.update(); mg = M.matrix_world.translation
        if 'desk' not in S_: hit = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), Vector((mg.x - .10, mg.y - .62, mg.z - .75)), Vector((0, 0, -1))); S_['desk'] = hit[1] if hit[0] else Vector((mg.x - .10, mg.y - .62, .7)); print('DESK', tuple(round(v, 2) for v in S_['desk']), hit[4].name if hit[0] else None)
        G = S_['desk']; gone = seg(t, UNDO + .95, UNDO + 1.12); a = M.matrix_world @ Vector(tuple(S_['end'])) if S_['end'] is not None else None
        if a is not None: S_['last'] = a.copy()
        elif gone < 1: a = S_['last'].lerp(G + Vector((0, 0, .12)), gone ** 2)
        if a is not None and gone < 1:
            L_ = (a - G).length; w = np.linspace(0, 1, 40); lie = G + Vector((0, 0, .04 + .14 * u)); X = np.outer((1 - w) ** 3, a) + np.outer(3 * (1 - w) ** 2 * w, a + Vector((-.10, -.22, -.12)) * min(1, L_)) + np.outer(3 * (1 - w) * w * w, lie + Vector((.05, -.06, .55 * L_))) + np.outer(w ** 3, lie); X += (np.sin(w * math.pi)[:, None]) * .075 * np.stack([np.sin(w * 15 - t * 46), .6 * np.cos(w * 12 - t * 39), 0 * w], 1); YN.yarn('strand', bez(X, 260), None, S_['col'], .0255, TM, None, fuzz=1.)
        v = np.linspace(0, 1, 2600); ph = v * 46 + 1.3 * np.sin(v * 31); rr = .10 + .20 * (.5 + .5 * np.sin(v * 57.3)) * (1 - .45 * v); hp = np.stack([G.x + rr * np.cos(ph) * 1.25 + .03 * np.sin(v * 90), G.y + rr * np.sin(ph) * .8, G.z + .03 + .20 * v * (1 - (rr / .34) ** 2 * .7) + .02 * np.sin(v * 130)], 1); YN.yarn('heap', hp[::-1], None, S_['col'], .0255, TM, None, fuzz=.6, seed=9, n=1500, cut=int(1500 * (1 - u)))
    # ---- Dot: relieved, caught, and then, slowly, the claw
    k = kf(t, (GIVE, 0.), (GIVE + .22, .10), (GIVE + .45, .08), (GIVE + 1.02, 1.04), (GIVE + 1.2, 1.)); D['root'].location = b('dot') + Vector((0, 0, .012 * math.sin(t * 2.3) + .45 * fl + .07 * abs(ring(t, LAND, 13, .2)) - .05 * kf(t, (3.9, 0.), (4.2, 1.), (GIVE + .5, 0.)))); D['body'].rotation_euler = (kf(t, (0, -.16), (1.2, -.10), (3.8, -.08), (4.15, .10), (GIVE + .4, .06), (GIVE + 1.0, -.10)), .05 * k - .05 * ring(t, LAND, 10, .3), kf(t, (0, -.05), (1.5, -.10), (2.0, -.48), (LOOK + .3, -.48), (LOOK + .65, -.14), (GIVE, -.10), (GIVE + 1.0, -.44)))
    pl = kf(t, (0, (0., .02)), (1.40, (0., .02)), (1.48, (-.13, -.02), 'snap'), (LOOK + .10, (-.13, -.02)), (LOOK + .18, (-.13, .10), 'snap'), (LOOK + .52, (-.13, .10)), (LOOK + .60, (.13, -.08), 'snap'), (4.05, (.13, -.08)), (4.12, (.0, -.15), 'snap'), (GIVE + .20, (0., -.15)), (GIVE + .28, (-.13, .05), 'snap'), (DUR, (-.13, .05))); D['pupil'].location = (pl[0], 0, pl[1]); ld = kf(t, (0, .70), (1.1, .62), (1.5, .50), (LOOK + .1, .50), (LOOK + .2, .70, 'out2'), (3.9, .60), (4.2, .18), (GIVE + .9, .16), (DUR, .20)); cl = blink(t, .9, 2.6, LOOK + .56, GIVE + .24, 6.05); D['shut'](ld + (-.62 - ld) * cl); D['lid'].rotation_euler = (0, -.10 * k, 0)
    R_ = D['body'].rotation_euler.to_matrix(); hub = R_ @ Vector((-1.34, 0, -.12)); out = R_ @ Vector((-1, 0, 0)); low, hig = Vector((-.85, -1.70, -.96)), Vector((-1.86, -.78, 1.80)); K = D['clawL']; mid_ = Vector((-2.05, -1.55, .35)); q = max(0., k); K.location = low * (1 - q) ** 2 + mid_ * 2 * q * (1 - q) + hig * q * q; el = hub + out * .62 + Vector((0, -.45, -.55)); d0 = (K.location - el).normalized().lerp(Vector((-.15, -.75, -.5)), .35).normalized(); d = d0.lerp(Vector((-.95, -.12, .34)).normalized(), io(min(1, q))).normalized(); K.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); hands.close(D['jawL'], .3 + .65 * min(1, q)); w = K.location - d * .13; L = (w - hub).length
    ha = hub + (out * .8 + Vector((0, -.25, -.30))).normalized() * L * .42; hb = hub + out * 1.05 + Vector((0, -.25, .05)); h1 = ha.lerp(hb, min(1, q)); h2 = (w - d * L * .40).lerp(w - d * .55 + Vector((-.12, 0, -.95)), min(1, q)); act.retube(ob['hoseL'], [tuple((1 - u) ** 3 * hub + 3 * (1 - u) ** 2 * u * h1 + 3 * (1 - u) * u * u * h2 + u ** 3 * w) for u in [v / 14 for v in range(15)]], .088, act.HOSE)
    # ---- the cabin settles; the arrow on the screen changes its mind
    on = t > GIVE + 1.02; fk = 1 if t > GIVE + 1.30 or t < GIVE + 1.02 else (math.sin(t * 60) > 0); g = lambda n: bpy.data.materials[n].node_tree.nodes['Principled BSDF'].inputs['Emission Strength']; g('wayR').default_value = .25 if on else act._made['caps'].get('wayR', 3.); g('wayL').default_value = 9. * fk if on else .25
    for n, h_ in (('book2', .30), ('book1', .13)): ob[n].location = b(n) + Vector((.06 * fl, 0, h_ * fl))
    veer = io(seg(t, 5.75, DUR)); ob['dice'].rotation_euler = (.04 * math.sin(t * 1.3), .05 * math.sin(t * 1.7) + .30 * ring(t, LAND, 6, .6) - .9 * fl + .42 * veer, 0); ob['giant'].location = (6.6 + 15. * EASE['in2'](seg(t, 5.75, DUR + .2)), 36, 11.2)
    # ---- camera: up out of the mug, in on the hand, back for the answer
    bpy.context.view_layer.update(); m = P['mug'].matrix_world.translation + Vector((0, 0, .40)); wide = Vector((.15, -15.5, 5.6)); wt = Vector((.15, 0, 3.42)); u = io(seg(t, .05, 1.25)); z = math.exp(math.log(.10) + (math.log((wide - m).length) - math.log(.10)) * u); v = Vector((.02, -.35, .94)).normalized().lerp((wide - m).normalized(), io(seg(t, .12, .90))).normalized(); at = m + v * z; to = m.lerp(wt, io(seg(t, .45, 1.25)))
    c1 = io(seg(t, 1.55, 2.35)) * (1 - io(seg(t, LOOK + .05, LOOK + .85))); at = at.lerp(Vector((-.95, -11.4, 5.0)), c1); to = to.lerp(Vector((-1.35, -.8, 3.95)), c1); at.y += .8 * io(seg(t, GIVE, DUR)); n_ = lambda s: float(vnoise(np.array([t * 11., s, .3]), 4)); s_ = .22 * decay(t, LAND, .16) + .014 * u; at += Vector((n_(1.) * s_, 0, n_(2.) * s_)); face, dotf = Vector((-1.35, -1.9, 4.4)), Vector((1.6, -1.6, 3.6)); f = m.lerp(face, io(seg(t, .3, 1.1))).lerp(dotf, kf(t, (LOOK + .1, 0.), (LOOK + .5, .6), (GIVE + .9, .7), (GIVE + 1.3, .4)))
    aim(co, cam, tuple(at), tuple(to), tuple(f)); cam.dof.aperture_fstop = kf(t, (0., 1.6), (.9, .28), (1.3, .24)); co.rotation_euler.rotate_axis('Z', .05 * ring(t, LAND, 10, .22) - .05 * veer)
