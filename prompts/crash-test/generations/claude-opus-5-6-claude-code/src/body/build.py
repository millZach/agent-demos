"""Car exterior of Crash Test. blender -b --factory-startup -P body/build.py   (no card needed) writes parts/body.blend. Everything is built for the right side (+y) and mirrored."""
import sys; sys.path[:0] = ['/work/crash/src', '/work/crash/body']
from kit import *
from geo import *
fresh(); C = coll('body'); G = .0019 + .0008          # half a shut line + the bulge of the turned edge
OUT = lambda p: A(p[0]*0, np.sign(p[1]) if abs(p[1]) > .01 else 0, .35)
def add(name, vf, material, kind='solid', thick=.008, group='body', both=True, angle=42):
    for sfx, q in ((('_R', vf), ('_L', mir(vf))) if both else (('', vf),)):
        me = mesh(name+sfx, q[0], [tuple(int(i) for i in f) for f in q[1]]); me.set_sharp_from_angle(angle=math.radians(angle)); part(C, name+sfx, me, material, kind, thick, 'body', group+(sfx if both and group in ('door', 'quarter', 'fender', 'headlight') else ''))
# ------------------------------------------------------------------ the side of the car: one net from the brow to the tail
VS = [0, .10, .22, .36, .52, .70, .87, 1.0]
ST = [ # u     g0 (top inner edge)    g1                  g2                  g3 (crease)         g4                 g5                 g6                 g7 (bottom)
 (0.00, (.150,.530,.762), (.082,.700,.768), (.058,.850,.770), (.100,.962,.756), (.140,.968,.650), (.150,.960,.480), (.170,.950,.320), (.20,.92,.19)),
 (0.09, (.215,.565,.813), (.140,.722,.832), (.118,.868,.833), (.165,.982,.757), (.200,.980,.645), (.210,.972,.480), (.230,.962,.320), (.25,.93,.19)),
 (0.32, (.400,.690,.859), (.390,.802,.873), (.390,.922,.853), (.400,.992,.758), (.420,.987,.642), (.420,.983,.480), (.420,.970,.320), (.42,.94,.19)),
 (0.78, (.860,.752,.885), (.860,.846,.892), (.860,.938,.866), (.860,.998,.762), (.860,.992,.642), (.860,.990,.480), (.860,.977,.320), (.86,.945,.19)),
 (1.27, (1.35,.783,.912), (1.35,.866,.911), (1.35,.945,.881), (1.35,.997,.783), (1.35,.997,.652), (1.35,.996,.480), (1.35,.981,.318), (1.35,.945,.187)),
 (1.72, (1.80,.806,.938), (1.80,.876,.930), (1.80,.942,.892), (1.80,.992,.796), (1.80,1.001,.657), (1.80,.999,.480), (1.80,.983,.315), (1.80,.945,.185)),
 (2.32, (2.40,.832,.938), (2.40,.884,.927), (2.40,.942,.886), (2.40,.990,.792), (2.40,1.004,.657), (2.40,1.002,.480), (2.40,.984,.315), (2.40,.945,.185)),
 (2.95, (3.03,.842,.936), (3.03,.885,.923), (3.03,.941,.880), (3.03,.990,.785), (3.03,1.007,.650), (3.03,1.005,.480), (3.03,.985,.315), (3.03,.945,.187)),
 (3.62, (3.70,.850,.938), (3.70,.880,.912), (3.70,.928,.862), (3.70,.982,.773), (3.70,1.009,.645), (3.70,1.007,.478), (3.70,.987,.320), (3.70,.945,.200)),
 (4.07, (4.15,.862,.980), (4.15,.874,.918), (4.15,.908,.855), (4.15,.968,.765), (4.15,1.007,.642), (4.15,1.007,.476), (4.15,.988,.330), (4.15,.947,.220)),
 (4.47, (4.55,.880,1.038), (4.55,.872,.950), (4.55,.885,.866), (4.55,.950,.758), (4.55,1.002,.640), (4.55,1.006,.474), (4.55,.988,.340), (4.55,.947,.238)),
 (4.82, (4.90,.895,1.079), (4.90,.874,.968), (4.90,.862,.865), (4.90,.928,.750), (4.90,.994,.637), (4.90,1.002,.472), (4.90,.984,.350), (4.90,.944,.255)),
 (5.32, (5.40,.910,1.084), (5.40,.874,.975), (5.40,.836,.854), (5.40,.894,.738), (5.40,.974,.631), (5.40,.990,.470), (5.40,.970,.362), (5.40,.932,.278)),
 (5.58, (5.66,.918,1.088), (5.66,.872,.978), (5.66,.824,.850), (5.66,.874,.732), (5.66,.960,.628), (5.66,.978,.468), (5.66,.958,.368), (5.66,.922,.290))]
SIDE = Net([s[0] for s in ST], VS, [s[1:] for s in ST]); VC = .36
def crease(P, u, v): a = .0105*np.clip(1-u/1.9, 0, 1)**1.2; P = P.copy(); d = v-VC; P[:, 1] += a*np.where(d < 0, np.exp(d/.07), 1.75*np.exp(-d/.035)-.75*np.exp(-d/.16)); return P       # the sharp line under the brow, fading into the door
SIDE.post = crease
ARCH = path([(.450,.540),(.51,.592),(.59,.632),(.72,.656),(.88,.656),(1.02,.618),(1.135,.535),(1.23,.420),(1.305,.290),(1.36,.190)], 200)
def zlow(x): return np.where(x < .450, .540, np.interp(x, ARCH[:, 0], ARCH[:, 1], right=.0))
def uat(v, x, **k): return SIDE.u_at(v, x, **k)
XD0, XD1 = lambda v: 1.79+.012*np.sin(np.pi*np.clip(v, 0, 1)), lambda v: 3.03-.0*v
VB = .905                                                                                                                             # door bottom
def side_patch(x0, x1, vs, n, u0=None):
    """grid between two x-lines (functions of v)"""
    ua = np.full(len(vs), u0) if u0 is not None else uat(vs, x0(vs)); ub = uat(vs, x1(vs)); s = n if np.ndim(n) else np.linspace(0, 1, n); return SIDE(ua+(ub-ua)*s[:, None], np.broadcast_to(vs, (len(s), len(vs))))
# front fender: lower edge follows the wheel opening
s = np.concatenate([np.linspace(0, .12, 16)[:-1], np.linspace(.12, 1, 96)]); vd = np.linspace(VC, 1, 260); uB = uat(np.array([.6]), 1.79-G)[0]
P = SIDE((s*uB)[:, None], vd[None]); low = P[..., 2] < zlow(P[..., 0]); vlow = np.where(low.any(1), vd[np.argmax(low, 1)], 1.0); k = np.ones(5)/5; vv = np.convolve(np.pad(vlow, 2, 'edge'), k, 'valid'); vlow = np.where((s > .16) & (s < .7), vv, vlow)
r1, r2 = np.linspace(0, VC, 19), np.linspace(0, 1, 23)[1:]; VV = np.concatenate([np.broadcast_to(r1, (len(s), 19)), VC+(vlow[:, None]-VC)*r2], 1)
ub = np.interp(VV[0], np.linspace(0, 1, 60), uat(np.linspace(0, 1, 60), XD0(np.linspace(0, 1, 60))-G)); ubb = np.stack([np.interp(VV[i], np.linspace(0, 1, 60), uat(np.linspace(0, 1, 60), XD0(np.linspace(0, 1, 60))-G)) for i in range(len(s))]) if False else np.interp(VV.ravel(), np.linspace(0, 1, 60), uat(np.linspace(0, 1, 60), XD0(np.linspace(0, 1, 60))-G)).reshape(VV.shape)
FEND = SIDE(ubb*s[:, None], VV); add('fender', sheet(FEND, OUT, 'uUvV'), 'paint_red', 'sheet', group='fender')
arch_edge = FEND[:, -1]
# door, rocker, quarter, skirt
vs = np.concatenate([np.linspace(0, VC, 19), np.linspace(VC, VB-.0029, 28)[1:]]); add('door', sheet(side_patch(lambda v: XD0(v)+G, lambda v: XD1(v)-G, vs, 66), OUT), 'paint_red', 'sheet', group='door')
vs = np.linspace(VB+.0029, 1, 6); add('rocker', sheet(side_patch(lambda v: XD0(v)+G, lambda v: XD1(v)-G, vs, 66), OUT), 'paint_red', 'sheet')
def xrear(z): return np.interp(z, [.26, .30, .60, .68, .74, .80, .86, .93, .97, 1.075], [5.440, 5.450, 5.470, 5.478, 5.475, 5.445, 5.405, 5.400, 5.440, 5.615])
def u_rear(vs):
    us = np.linspace(4.9, 5.58, 300); Q = SIDE(us[:, None], vs[None]); return np.array([np.interp(0, (Q[:, j, 0]-xrear(Q[:, j, 2])), us) for j in range(len(vs))])
KX0, KX1, KV = 3.715, 4.665, .795                                                                                                       # fender skirt
va = np.concatenate([np.linspace(0, .22, 13), np.linspace(.22, .52, 17)[1:], np.linspace(.52, KV, 14)[1:], np.linspace(KV, 1, 9)[1:]]); vq = np.linspace(0, 1, 60); e0 = np.interp(va, vq, uat(vq, 3.03+G)); e1 = np.interp(va, vq, uat(vq, KX0-G)); e2 = np.interp(va, vq, uat(vq, KX1+G)); e3 = u_rear(va)
seg = [e0+(e1-e0)*k for k in np.linspace(0, 1, 36)]+[e1+(e2-e1)*k for k in np.linspace(0, 1, 50)[1:]]+[e2+(e3-e2)*k for k in np.linspace(0, 1, 44)[1:]]; Uq = np.array(seg); QUA = SIDE(Uq, np.broadcast_to(va, Uq.shape))
keep = np.ones((Uq.shape[0]-1, len(va)-1), bool); jk = int(np.argmin(abs(va-KV))); keep[35:84, jk:] = False; add('quarter', sheet(QUA, OUT, keep=keep), 'paint_red', 'sheet', group='quarter')
kx = np.concatenate([np.linspace(0, .12, 14)[:-1], np.linspace(.12, .88, 36), np.linspace(.88, 1, 14)[1:]]); sx = KX0+(KX1-KX0)*kx; rd = np.clip(np.minimum(sx-KX0, KX1-sx)/.20, 0, 1)
zs = np.linspace(.206, .243, len(sx)); zs = zs+(.302-zs)*rd*rd*(3-2*rd); vd2 = np.linspace(.6, 1, 200); sk = []
for x_, z_ in zip(sx, zs): uc = uat(vd2, x_); Pc = SIDE(uc, vd2); ve = np.interp(-z_, -Pc[:, 2], vd2); vc = np.linspace(KV+.0062, ve, 9); sk.append(SIDE(np.interp(vc, vd2, uc), vc))
sk = np.stack(sk); sk[0, :, 0] += G; sk[-1, :, 0] -= G; add('skirt', sheet(sk, OUT), 'paint_red', 'sheet', group='quarter')
# dark returns behind the skirt gap and the wheel openings are left to the wheelhouses
# ------------------------------------------------------------------ roof, rear pillars, rear window: one surface
RU, RV = [0, .17, .40, .62, .81, 1], [0, .42, .72, .87, 1]
RN = mirror_net(RU, RV, [
 [(2.160,0,1.315), (2.165,.30,1.310), (2.180,.510,1.293), (2.190,.595,1.275), (2.200,.650,1.244)],
 [(2.390,0,1.361), (2.390,.32,1.357), (2.395,.535,1.339), (2.400,.628,1.317), (2.405,.688,1.280)],
 [(2.830,0,1.374), (2.830,.32,1.369), (2.830,.545,1.349), (2.830,.640,1.324), (2.830,.702,1.282)],
 [(3.480,0,1.326), (3.470,.33,1.319), (3.435,.590,1.288), (3.355,.672,1.253), (3.235,.722,1.232)],
 [(3.810,0,1.148), (3.795,.40,1.143), (3.692,.699,1.113), (3.622,.757,1.099), (3.545,.788,1.092)],
 [(4.100,0,.966), (4.080,.47,.964), (3.930,.782,.955), (3.882,.816,.951), (3.835,.846,.946)]])
UR, SI = .62, .72; sv = np.concatenate([np.linspace(-1, -SI, 9), np.linspace(-SI, SI, 65)[1:-1], np.linspace(SI, 1, 9)]); ru = np.linspace(0, UR, 72); full = np.concatenate([ru, np.linspace(UR, 1, 40)[1:]]); RP = RN(full[:, None], sv[None]); kp = np.ones((len(full)-1, len(sv)-1), bool); kp[71:, 8:72] = False
UP = lambda p: A(0, 0, 1)
add('roof', sheet(RP, UP, keep=kp), 'paint_white', 'sheet', group='roof', both=False)
gu, gs = np.linspace(UR+.012, .992, 40), np.linspace(-SI+.012, SI-.012, 72); add('rear_window', sheet(RN(gu[:, None], gs[None])-A(0, 0, .004), UP, turn=''), 'window', 'sheet', .006, 'rear_window', both=False)
# windshield
def wbase(a): a = np.asarray(a, float); th = a*np.pi/2; e = 2/2.6; y = .800*np.sign(th)*np.abs(np.sin(th))**e; x = 2.100-.540*np.abs(np.cos(th))**e; return np.stack([x, y, 1.000-.060*(np.abs(y)/.8)**2.2], -1)
def wtop(a): a = np.asarray(a, float); th = a*np.pi/2; y = .640*np.sign(th)*np.abs(np.sin(th))**.9; x = 2.150+.014*np.abs(a)**3; return np.stack([x-.012+.012*np.abs(a)**3, y, 1.309-.061*(np.abs(y)/.64)**3], -1)
def param(fn, n): q = fn(np.sign(np.linspace(-1, 1, 4001))*np.abs(np.linspace(-1, 1, 4001))**1.6); return even(q, n)
WB, WT = param(wbase, 90), param(wtop, 90); sw = np.linspace(0, 1, 34)
def shield(a, b): W = WB[:, None]*(1-sw[None, :, None])+WT[:, None]*sw[None, :, None]; n = unit(np.cross(np.gradient(WB, axis=0), WT-WB)); n = n*np.where((n[:, :1] > 0), -1, 1); return W+n[:, None]*.022*np.sin(np.pi*sw)[None, :, None]
WS = shield(0, 1); add('windshield', sheet(WS, A(-1, 0, .3), turn=''), 'window', 'sheet', .006, 'windshield', both=False)
# ------------------------------------------------------------------ hood
def gapline(us): return SIDE(us, np.zeros(len(us)))
def xhr(y): return 1.495+.115*(np.abs(y)/.8)**2
uh1 = float(np.interp(0, [0, 1], [0, 0])); uu = np.linspace(0, 2, 900); g = gapline(uu); UHR = float(np.interp(0, g[:, 0]-xhr(g[:, 1]), uu))
HT = [0, .35, .66, .84, 1]
HN = mirror_net([-.055, 0, .09, .32, .78, 1.2, UHR], HT, [
 [(.132,0,.711), (.152,.19,.715), (.175,.36,.721), (.189,.46,.724), (.200,.527,.726)],
 [(.084,0,.757), (.101,.19,.760), (.124,.36,.762), (.139,.46,.762), (.152,.530,.762)],
 [(.142,0,.827), (.152,.20,.826), (.174,.375,.821), (.194,.48,.812), (.215,.565,.813)],
 [(.385,0,.904), (.388,.23,.901), (.393,.44,.886), (.397,.575,.858), (.400,.690,.859)],
 [(.860,0,.948), (.860,.255,.945), (.860,.485,.930), (.860,.630,.892), (.860,.752,.885)],
 [(1.270,0,.968), (1.273,.265,.965), (1.280,.505,.951), (1.283,.655,.916), (1.285,.780,.907)],
 [(1.495,0,.982), (1.505,.27,.979), (1.540,.52,.966), (1.572,.67,.938), (1.605,.796,.926)]])
hu = np.concatenate([np.linspace(-.055, .09, 16), np.linspace(.09, UHR, 82)[1:]]); hs = np.linspace(-1, 1, 81); HP = HN(hu[:, None], hs[None]); eg = gapline(np.maximum(hu, 0)); eg = np.where(hu[:, None] < 0, HP[:, -1]*0+np.where(True, HP[:, -1], 0), eg)
eg = eg-A(0, 1, 0)*2*G; w = np.abs(hs)**6; d = eg-HP[:, -1]; dm = d*A(1, -1, 1); HP = HP+np.where(hs[None, :, None] > 0, d[:, None], dm[:, None])*w[None, :, None]; HP[-1, :, 0] = xhr(HP[-1, :, 1])-G
add('hood', sheet(HP, UP), 'paint_red', 'sheet', group='hood', both=False)
# cowl: between hood, fender or door edge and the windshield
q = np.linspace(-1, 1, 121); L = []
hr = np.stack([xhr(np.linspace(0, .796, 200))+G+.0013, np.linspace(0, .796, 200), np.interp(np.linspace(0, .796, 200), HP[-1, 40:, 1], HP[-1, 40:, 2])], 1); ug = np.linspace(UHR+.01, float(np.interp(2.118, g[:, 0], uu)) if g[-1, 0] > 2.118 else 2.0, 200); gl = gapline(ug)-A(0, .0045, .002)
O = np.concatenate([even(hr, 46), even(gl, 40)[1:]]); half_in = np.concatenate([even(WB[45:], 85)]); tt = np.linspace(0, 1, 85); inn = even(np.concatenate([[wbase(0)], WB[45:]]), 85); K = np.linspace(0, 1, 9)
CP = O[:, None]*(1-K[None, :, None])+(inn[:, None]-A(-.004, 0, .004))*K[None, :, None]; CP[..., 2] -= .012*(np.sin(np.pi*K)**2)[None]*np.clip(1.2-tt*1.3, 0, 1)[:, None]; CP = np.concatenate([(CP*A(1, -1, 1))[:0:-1], CP]); add('cowl', sheet(CP, UP, 'v'), 'paint_red', 'sheet', group='cowl', both=False)
# ------------------------------------------------------------------ trunk lid, tail inner sides, strip under the rear window
YT = .690; TX = [4.135, 4.5, 4.95, 5.25, 5.45, 5.55]; TZ = [.944, .930, .876, .806, .738, .700]; tz = lambda x: ncs(TX, np.array(TZ), x)
cz = [.962, .957, .917, .848, .768, .716]; TN = mirror_net([0, .365, .815, 1.115, 1.315, 1.415], [0, .5, .85, 1], [[(x+.066*k5, 0, c), (x+.035*k5, YT*.5, c*.94+z*.06), (x+.0105*k5, YT*.85, c*.45+z*.55), (x, YT, z)] for x, z, c, k5 in zip(TX, TZ, cz, [0, 0, 0, .3, .8, 1])])
tu, ts = np.linspace(0, 1.415, 74), np.linspace(-1, 1, 71); TP = TN(tu[:, None], ts[None]); TP[..., 1] *= (YT-G)/YT; TP[0, :, 0] += .002; add('trunk', sheet(TP, UP), 'paint_red', 'sheet', group='trunk', both=False)
rb = RN(np.ones(60), np.linspace(SI, 0, 60)); iy = np.argmax(rb[:, 1] < YT); rbA = rb[:iy+1]; kn = A(4.135-2*G+.0032, YT, .9445)
QL = np.concatenate([even(rbA, 8), even(np.stack([rbA[-1], kn]), 9)[1:], np.stack([np.linspace(4.135, 5.535, 76), np.full(76, YT+G), tz(np.linspace(4.135, 5.535, 76))], 1)]); nQ = len(QL)
fu = np.linspace(uat([0], 3.85)[0], u_rear(np.array([0.]))[0], 400); FT = SIDE(fu, np.zeros(400)); xf = np.concatenate([np.linspace(3.85, 4.16, 16), np.linspace(4.16, FT[-1, 0], 77)[1:]]); FE = np.stack([np.interp(xf, FT[:, 0], FT[:, i]) for i in range(3)], 1); xw = np.linspace(0, 1, 26)
h = np.clip((FE[:, 2]-QL[:, 2]), 0, 1); m1 = FE*.72+QL*.28; m2 = FE*.38+QL*.62; f = np.clip((xf-4.0)/.8, 0, 1)[:, None]; f = f*f*(3-2*f)
m1 = m1+f*(A(0, -.042, 0)-A(0, 0, 1)*h[:, None]*.30); m2 = m2+f*(A(0, .024, 0)-A(0, 0, 1)*h[:, None]*.37); IQ = Net([0, 1], [0, 1], np.zeros((2, 2, 3))); INN = np.stack([ncs([0, .3, .66, 1], np.stack([FE[i], m1[i], m2[i], QL[i]]), xw) for i in range(nQ)])
def trail(P):
    """pull the last columns to the slanted tail edge"""
    xe = xrear(P[-1, :, 2]); b_ = np.clip((.862-P[-1, :, 1])/.05, 0, 1); b_ = b_*b_*(3-2*b_); b_[P[-1, :, 2] > .93] = 0; xe = xe*(1-b_)+5.532*b_; k0 = 50; a = np.linspace(0, 1, P.shape[0]-k0)[:, None]; Q = P.copy(); x0 = P[k0-0:, :, 0][:1]; tar = x0+(xe[None]-x0)*a
    for j in range(P.shape[1]):
        pj = P[k0:, j]; 
        for c in (1, 2): Q[k0:, j, c] = np.interp(tar[:, j], pj[:, 0], pj[:, c])
        Q[k0:, j, 0] = tar[:, j]
    return Q
INN = trail(INN); add('tail_inner', sheet(INN, lambda p: A(0, -1, .8), 'V'), 'paint_red', 'sheet', group='quarter')
yy = np.linspace(-1, 1, 61); a = np.stack([np.interp(np.abs(yy)*YT, rb[::-1, 1], rb[::-1, i]) for i in range(3)], 1); a[:, 1] = yy*YT; b = np.stack([np.full(61, 4.135-2*G+.0032), yy*YT, TP[0, :, 2].mean()*0+np.interp(yy*YT, TP[0, :, 1], TP[0, :, 2])], 1); add('rear_deck', sheet(a[:, None]*(1-np.linspace(0, 1, 5)[None, :, None])+b[:, None]*np.linspace(0, 1, 5)[None, :, None], UP, 'V'), 'paint_red', 'sheet', both=False)
exec(open('/work/crash/body/trims.py').read())
# ------------------------------------------------------------------ save
save(C, 'body_try')                                            # tools/rebuild.sh turns it into body.blend
import pickle
D = []
for o in C.objects:
    F = np.array([(list(p.vertices)+[p.vertices[-1]])[:4] for p in o.data.polygons]); v = np.empty(len(o.data.vertices)*3, np.float32); o.data.vertices.foreach_get('co', v); D.append((v.reshape(-1, 3).astype(float), F, o.data.materials[0].name, o['kind'] == 'sheet'))
os.makedirs(ROOT+'/tmp', exist_ok=True); pickle.dump(D, open(ROOT+'/tmp/body.pkl', 'wb'))
