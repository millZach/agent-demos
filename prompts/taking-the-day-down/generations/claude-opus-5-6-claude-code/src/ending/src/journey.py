"""The whole way of the silk through the film as one single movement: over the range, caught on the horns of the ridge, across the lake, off the roofs of the village with its hem in the weathercock, up the highest mountain and over it. All times are film seconds.
python journey.py tag=j1 [key=value ...]     writes data/pull/<tag>/x_0000.npy ... (numbered in pictures of the film, 60 a second) and meta.npz"""
import json, os, sys, time
import numpy as np
own = dict(a.split('=', 1) for a in sys.argv[1:])
import pull as P
from pull import *

# What differs from pull.py, and what the film adds. `ridge`: the film second at which the five seconds on the ridge begin.
P.kv.update(dict(thorns=1, start=250., longer=2500., creep=90., f1=160., vm=150., v1=150., wgo=230., brake=.7, each=2, tag='j1', pre=4.2, rest=1.,
                 lead='-560:140,-425:40,-310:140,-205:50,-130:130,-62:20,40:140,128:160,200:140,262:20,365:120,468:100', free='262:3.05,-425:2.95,-205:3.2,-62:3.6'))
FILM = dict(ridge=3.6, end=19.5, pace='6.4:1,6.8:.6,8.9:.6,9.9:1',                                    # how fast the silk's own clock runs (slower: heavier)
            way='8.7:110,9.5:190,10.3:270,11.2:320,12.4:340,13.2:330,13.8:240,14.3:90,15.6:75,16.2:240,17:650,18:1000,19.5:1100',      # speed of the pull after the ridge, metres per film second
            catch=14.6, letgo=15.7, keep_=1.2, water=2.2, hug2=5., calmwave='9.4:1,11.2:0')
for k_, v_ in own.items():
    if k_ in FILM: FILM[k_] = type(FILM[k_])(v_)
    else: P.kv[k_] = type(P.kv[k_])(v_)
line_ = lambda s: np.array(sorted((float(a.split(':')[0]), float(a.split(':')[1])) for a in s.split(','))).T
PACE, WAY, CALM = line_(FILM['pace']), line_(FILM['way']), line_(FILM['calmwave']); R0 = FILM['ridge']


def eased(x, K):
    """Between the keys, without corners."""
    i = int(np.clip(np.searchsorted(K[0], x) - 1, 0, len(K[0]) - 2)); return float(K[1][i] + (K[1][i + 1] - K[1][i]) * ramp(x, K[0][i], K[0][i + 1]))


def main():
    t0 = time.time(); n = p_('n'); out = f"{DATA}/pull/{p_('tag')}"; os.makedirs(out, exist_ok=True); [os.remove(f'{out}/{f}') for f in os.listdir(out)]
    base = lambda: land(dilate=dict(hero=2, near=1, mid=1), pre='canopy_'); L = base(); v0 = p_('v0'); X, R, SU, SV, GAP, back, side, al, cell = laid(n, p_('start') + v0 * p_('pre'), base())
    q = np.load(f'{DATA}/village_lights.npz'); HOOK, VANE = q['hook'], q['vane']; x0, y0, d, nx, ny = grid('village'); x, y = np.meshgrid(x0 + (np.arange(nx) + .5) * d, y0 + (np.arange(ny) + .5) * d); r_ = np.hypot(x - VANE[0], y - VANE[1]); L.v = level('village', dev, np.maximum(np.load(f'{DATA}/canopy_village.npy'), VANE[2] + 2.6 - 2.1 * r_**.86).astype(np.float32), dilate=3)          # over the spire the cloth stands like a tent
    G = glide(); PINS = len(thorns.HORNS) + 1; C = Cloth(X, X * 0, R, SU, SV, GAP, ramp(back, p_('grip0'), p_('grip1')), ramp(back, p_('cl0'), p_('cl1')), p_('give') * ramp(back, p_('grip0'), p_('grip1')), 1 - ramp(back, .5 * p_('edge'), p_('edge')), 1 - ramp(np.minimum(side, np.linalg.norm(R[..., :2] - R[:, :1, :2], axis=2)), 20, 140), L, G, PINS); way = np.array([*PULL, 0.]); acr = np.array([PULL[1], -PULL[0]])
    hold = [dict(x=q[0], y=q[1], z=q[2] + .5, name=name, keep=thorns.horn(m)[5], at=None, off=None, horn=True) for m, name in enumerate(thorns.HORNS) for q in [thorns.tip(m)]] + [dict(x=float(HOOK[0]), y=float(HOOK[1]), z=float(HOOK[2]), name='cock', keep=FILM['keep_'], at=None, off=None, horn=False)]
    freed = pairs(p_('free')); K = len(hold); uv, to, k = np.zeros((K, 2), np.float32), np.zeros((K, 3), np.float32), np.zeros(K, np.float32); H_ = K - 1; state, hole, size = np.zeros(H_, np.int32), np.zeros((H_, 3), np.float32), np.ones((H_, 2), np.float32); cols = np.arange(n); row = {h['name']: np.abs(back - h['keep']).argmin(0) for h in hold}
    hs = sorted(hold[:-1], key=lambda h: h['x'] * PULL[1] - h['y'] * PULL[0]); hc = np.array([h['x'] * PULL[1] - h['y'] * PULL[0] for h in hs]); ha = np.array([h['x'] * PULL[0] + h['y'] * PULL[1] for h in hs]); rb, ra = np.polyfit(hc, ha, 1); bx, bt = np.full(PINS, 1e6, np.float32), np.full(PINS, 99., np.float32); bx[:H_], bt[:H_] = hc, [freed.get(h['name'], 99.) for h in hs]; bx[H_] = hc[-1] + 1e5; bt[H_] = bt[H_ - 1]; C.bx.assign(bx); C.bt.assign(bt)
    more = dict(rough=0., side=p_('side'), wave=0., wlen=p_('wlen'), wgo=p_('wgo'), wstart=p_('wstart'), wsoft=p_('wsoft'), crest=p_('crest'), ra=ra, rb=rb); dt0 = 1. / FPS / p_('sub')
    for f in range(int(p_('rest') * FPS * p_('sub'))): C.run(**dict(more, servo=0., speed=0., most=0., least=0., near=0., g=9.8, cd0=2., cd1=0., keep=.97, cling=p_('cling'), hug=0., dt=dt0, mu=.05, gust=0., t=0.))
    X1 = C.x.numpy(); nn = np.cross(np.gradient(X1, axis=1), np.gradient(X1, axis=0)); nn /= np.maximum(np.linalg.norm(nn, axis=2, keepdims=True), 1e-6); th = way - nn * (nn @ way)[..., None]; th /= np.maximum(np.linalg.norm(th, axis=2, keepdims=True), 1e-6); C.v.assign((th * v0).astype(np.float32)); C.line.assign((X1[..., 0] * PULL[1] - X1[..., 1] * PULL[0]).astype(np.float32)); print(f'ready {time.time()-t0:.0f} s', flush=True)
    first, loose, t = 99., None, -p_('pre'); T0 = R0 - p_('pre'); passed = np.full((hs and 4 or 4,), np.nan)
    for f in range(int(round((FILM['end'] - T0) * FPS)) + 1):
        T = T0 + f / FPS; rate = eased(T, PACE); num = int(round(T * FPS)); Xf = C.x.numpy()
        if num >= 0 and num % p_('each') == 0: np.save(f'{out}/x_{num:04d}.npy', Xf)
        for m, h in enumerate(hold):
            if h['at'] is None and (h['horn'] or T > 11.):
                q = Xf[row[h['name']], cols]; e = q[:, :2] - np.array([h['x'], h['y']]); s_, c_ = e @ PULL, e @ acr; near_ = np.abs(e @ PULL) < 900; i = int(np.where(near_, np.abs(c_), 1e9).argmin()); i = min(max(i, 1), n - 2); i2 = i + 1 if (c_[i] < 0) == (c_[i + 1] > 0) else i - 1; u = abs(c_[i]) / max(1e-6, abs(c_[i]) + abs(c_[i2])); ahead = s_[i] * (1 - u) + s_[i2] * u; above = float((q[i] * (1 - u) + q[i2] * u)[2] - h['z']); v_now = v0 if h['horn'] else 120.
                if ahead >= -v_now / FPS * .5 and abs(c_[i]) < 12 and (above >= p_('high') or ahead > 32): h['at'] = h['off'] = 98.; print(f"{T:5.2f} s misses {h['name']}, {above:.0f} m above it, {ahead:.0f} m past it", flush=True); continue
                late = h['horn'] and len([q_ for q_ in hold if q_['at'] is not None]) > 2 and t > max(first + .12, max([q_['at'] for q_ in hold if q_['at'] is not None and q_['at'] < 90] or [0]) + .07) and -30 < ahead < 0 and abs(above) < 30 and abs(c_[i]) < 12
                if ahead >= -v_now / FPS * .5 and abs(c_[i]) < 12 or late:
                    j = int(row[h['name']][i]); h['at'] = t; h['film'] = T; uv[m] = j, i * (1 - u) + i2 * u; h['from'] = q[i] * (1 - u) + q[i2] * u; to[m] = h['from']; h['ease'] = max(p_('ease'), above / 70., abs(ahead) / 75., -above / 90.); h['back'] = float(back[j, i]); C.measure(m, uv[m])
                    if h['horn']: size[m] = C.fam[0, 1, 'np'][j, i], C.fam[1, 0, 'np'][j, i]; hole[m] = uv[m, 0], uv[m, 1], thorns.thick(m, thorns.horn(m)[4]) + .2
                    print(f"{T:5.2f} s caught by {h['name']}, {back[j, i]:.0f} m from the hem, {above:.0f} m above it, {ahead:.1f} m past it", flush=True)
            if h['at'] is not None and h['off'] is None:
                k[m] = min(1., (t - h['at']) / .10 + .15); to[m] = where(m, h, t, freed.get(h['name'], 99)) if h['horn'] else h['from'] + (np.array([h['x'], h['y'], h['z']]) - h['from']) * float(ramp(t, h['at'] - .02, h['at'] + h['ease']))
                if h['horn']: state[m] = 1
                if (t >= freed.get(h['name'], 99) if h['horn'] else T >= FILM['letgo']) and t > h['at'] + .4: h['off'] = t; h['film_off'] = T; k[m] = 0; print(f"{T:5.2f} s slips off {h['name']}", flush=True); state[min(m, H_ - 1)] = 2 if h['horn'] else state[min(m, H_ - 1)]
        horns_ = hold[:-1]; caught = [h for h in horns_ if h['at'] is not None and h['off'] is None]; gone = [h for h in horns_ if h['off'] is not None and h['off'] < 90]; C.uv.assign(uv); C.to.assign(to); C.k.assign(k); C.horns[2].assign(state); C.horns[3].assign(hole); C.horns[4].assign(size)
        if gone and loose is None: loose = t
        held = sorted(h['at'] for h in horns_ if h['at'] is not None and h['at'] < 90); first = held[len(held) // 2] if len(held) > 2 else 99.; hard = p_('f0'); near0 = 1 - float(ramp(t, first, first + .35)) if held else 1.; more.update(rough=p_('rough') if held and loose is None else 0., wave=p_('wave') * eased(T, CALM) if T > CALM[0][0] else p_('wave')); near = 1 - float(ramp(t, held[0], held[0] + .30)) if held else 1.
        if t < first: speed = v0
        else: speed = p_('creep') + (v0 - p_('creep')) * float(np.exp(-(t - first) / p_('brake'))); hard = p_('f1')
        if loose is not None:
            b = float(ramp(t, loose, loose + .6)); last = max(h['off'] or 99. for h in horns_) if not caught else 99.; b2 = float(ramp(t, last, last + p_('go'))); speed += (p_('vm') - speed) * b; speed += (p_('v1') - speed) * b2; hard += (.35 * p_('f2') - hard) * b; hard += (p_('f2') - hard) * b2; near = p_('near2') * b2
        on = float(ramp(T, WAY[0][0] - .5, WAY[0][0] + .3)); speed += (eased(T, WAY) / rate - speed) * on; hug = p_('hug') * near0 + FILM['hug2'] * on; top = 420. + 1400. * float(ramp(T, 11.5, 16.5)); dt = rate * dt0; hard = hard + (1500. - hard) * float(ramp(T, 11.5, 16.5))
        for s in range(p_('sub')): C.run(servo=p_('servo'), speed=speed, most=hard, least=p_('brk') * (1 + 2 * on), near=near, g=9.8, cd0=p_('cd0'), cd1=p_('cd1'), keep=p_('keep'), cling=p_('cling'), hug=hug, dt=dt, mu=p_('mu'), gust=0., t=t + s * dt, top=top, water=FILM['water'] * on, **more)
        t += rate / FPS
        if f % 30 == 0:
            v = C.v.numpy() * rate; H = Xf[0]; at = [int(np.abs(H[:, 0] - x_).argmin()) for x_ in (-200, 0, 250, 450)]
            print(f"{T:5.2f} s pull {speed*rate:4.0f} | hem y/z/speed " + ' | '.join(f'{H[i, 0]:4.0f}: {H[i, 1]:5.0f} {H[i, 2]:4.0f} {v[0, i, 1]:5.0f}' for i in at) + f' | corner {H[-1, 0]:5.0f} {H[-1, 1]:5.0f} | far end y {Xf[-1, n // 2, 1]:6.0f} | {time.time()-t0:.0f} s', flush=True)
        if not np.isfinite(Xf).all(): print('the cloth has burst'); break
    np.savez(f'{out}/meta.npz', back=back.astype(np.float32), side=side.astype(np.float32), along=al.astype(np.float32), cell=cell.astype(np.float32), par=json.dumps({**P.kv, **FILM}), hold=json.dumps([{k_: (v_ if v_ is None or isinstance(v_, (bool, str)) else np.asarray(v_, float).tolist()) for k_, v_ in h.items()} for h in hold])); print(f'done {time.time()-t0:.1f} s', flush=True)


if __name__ == '__main__': main()
