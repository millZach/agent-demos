"""The desert behind the tortoise: a landscape of wind made dunes (heights in metres), seen from a low rise, with sun, shadow, ripples and haze.
Drawn column by column into one long strip that goes round behind the den. -> cache/wallb/dunes.exr (linear, half), out/wallb/dunes.jpg (to look at)
./W -p -m 2 -t 3 src/wallb/build_dunes.py [w=3072] [fine=2]"""
import struct
import sys
from sd import *
from sd import J, noise1, sst

opt = dict(a.split("=") for a in sys.argv[1:] if "=" in a)
WIDE, HIGH = 8.60, 2.34                                                   # metres of the strip in the room
Z0, HOR = -1.17, .06                                                      # its lowest edge and the horizon, room heights
FOC = 6.9                                                                 # metres of strip per radian
EYE = 12.8
PW = int(opt.get("w", 3072))
FINE = int(opt.get("fine", 2))
SUN = np.array([-.84, -.30, .43]); SUN = SUN / np.linalg.norm(SUN)


@nb.njit(**J)
def prof(f, c):
    """one dune across the wind: a long slope up to the crest at c, then the steep side"""
    a = (f/c)**1.45
    b = (max(1 - f, 0.0)/(1 - c))**1.12
    k = .10
    h = max(k - abs(a - b), 0.0)/k
    return min(a, b) - h*h*k*.25


@nb.njit(**J)
def wave(x, y, ang, lam, s):
    ca, sa = np.cos(ang), np.sin(ang)
    u, v = x*ca + y*sa, -x*sa + y*ca
    u += lam*(.95*noise1(u/(3.6*lam), v/(2.4*lam), s*1.7, s) + .26*noise1(u/(1.3*lam), v/(1.1*lam), s*2.9, s + 1))
    q = u/lam
    i = np.floor(q)
    f = q - i
    a = .62 + .60*noise1(i*3.71, v/(1.9*lam), .5, s + 2)
    c = .70 + .06*noise1(i*1.3, v/(2.7*lam), 3.5, s + 3)
    return max(a, .06)*prof(f, c), f, c


@nb.njit(**J)
def height(x, y, G):
    """G: wind, length of the big dunes, place of the viewer x, y"""
    x, y = x + G[2], y + G[3]
    h1, f, c = wave(x, y, G[0], G[1], 11)
    h2, f2, c2 = wave(x, y, G[0] + .38, G[1]*.40, 21)
    m = sst(-.25, .45, noise1(x/140, y/140, 7.0, 31))
    big = 7.0*noise1(x/420, y/420, 2.0, 41)
    return G[1]*.158*h1 + G[1]*.040*h2*m*(1 - .75*h1) + big + .10*noise1(x/9, y/9, 1.0, 51), f > c


@nb.njit(parallel=True, **J)
def column(PW, PH, D, SUN, out, EYE, FOC, WIDE, HIGH, Z0, HOR, G):
    EYE = EYE + height(0.0, 0.0, G)[0]*.35 + 4.0
    n = len(D)
    pxr = PW/WIDE*FOC                                                       # points per radian
    sunc = np.array([1.52, 1.12, .70])
    skyc = np.array([.34, .34, .36])
    hz = np.array([1.42, 1.24, 1.00])
    for i in nb.prange(PW):
        az = ((i + .5)/PW - .5)*WIDE/FOC
        s, c = np.sin(az), np.cos(az)
        top = 0.0                                                          # row up to which the column is already filled
        glow = .5 + .5*np.cos(az + 1.2)
        px, py = -1.0, np.zeros(3)
        for j in range(PH):                                                # the sky first
            e = max(((j + .5)/PH*HIGH + Z0 - HOR)/FOC, 0.0)
            k = min(e/.060, 1.0)**.80
            for q in range(3):
                a = hz[q]*(1.02 + .10*glow)
                b = (.27, .50, .90)[q]
                out[i, j, q] = a + (b - a)*k*.72
        sky = out[i].copy()
        for m in range(n):
            d = D[m]
            x, y = d*s, d*c
            h, lee = height(x, y, G)
            row = (np.arctan2(h - EYE, d)*FOC + HOR - Z0)/HIGH*PH
            if row <= top and m > 0 and px >= 0:
                px = row
                continue
            # light on this point
            e = max(.10, d*.0012)
            hx, hy = height(x + e, y, G)[0], height(x, y + e, G)[0]
            nx, ny = -(hx - h)/e, -(hy - h)/e
            up = .5 + .5/np.sqrt(nx*nx + ny*ny + 1)                           # light of the sky: the smooth slope counts, so no ripples in the shade
            foot = d/pxr                                                   # metres across one point of the picture
            if not lee:                                                    # ripples across the wind, they fade where they get too small to see
                gz = max(abs(-(nx*s + ny*c)*d + (EYE - h))/(d*np.sqrt(nx*nx + ny*ny + 1)), .015)   # how flat we look at the sand: deep points of the picture
                turn = abs(np.cos(G[0])*c - np.sin(G[0])*s)*foot + abs(np.cos(G[0])*s + np.sin(G[0])*c)*foot/gz
                w = x*np.cos(G[0]) + y*np.sin(G[0]) + .9*noise1(x*.21, y*.21, 0.0, 61) + .22*noise1(x*.9, y*.9, 0.0, 62)
                lam = .42
                a = .24*sst(lam*.60, lam*.12, turn)*max(.25 + .9*noise1(x*.09, y*.09, 0.0, 63), 0.0)
                g = np.cos(w/lam*6.2832 + 1.3*noise1(x*.9, y*.9, 0.0, 65))
                nx += a*g*np.cos(G[0]); ny += a*g*np.sin(G[0])
                lam = 1.7
                g = np.cos(w*.93/lam*6.2832 + 2.6*noise1(x*.16, y*.16, 0.0, 64))
                a = .115*sst(lam*.60, lam*.12, turn)*max(.35 + .9*noise1(x*.035, y*.035, 0.0, 66), 0.0)
                nx += a*g*np.cos(G[0]); ny += a*g*np.sin(G[0])
            ln = np.sqrt(nx*nx + ny*ny + 1)
            nl = (nx*SUN[0] + ny*SUN[1] + SUN[2])/ln
            lit = sst(-.03, .20, nl)*.30 + max(nl, 0.0)*1.75                      # low sun: every ripple has a light and a dark side
            if lit > 0:                                                    # is a dune before the sun? soft edge
                sh, k = 1.0, 0
                st = 1.6
                l = 1.2
                while l < 150 and sh > 0:
                    dh = h + SUN[2]*l - height(x + SUN[0]*l, y + SUN[1]*l, G)[0]
                    sh = min(sh, .5 + dh/(l*.055))
                    l += st; st *= 1.16
                lit *= min(max(sh, 0.0), 1.0)
            grain = 1 + .05*noise1(x*.6, y*.6, 0.0, 71) + .035*noise1(x*4, y*4, 0.0, 72)*sst(.5, .05, foot)
            t = .5 + .5*noise1(x/60, y/60, 0.0, 73)
            f = np.exp(-d/G[4])
            for q in range(3):
                alb = ((.70, .485, .290)[q]*(1 - t) + (.76, .565, .370)[q]*t)*grain
                bounce = (.20, .125, .070)[q]*(1.15 - up)*2
                v = alb*(sunc[q]*lit*1.42 + skyc[q]*up*.66 + bounce*.9)
                v = v*f + hz[q]*(1.0 + .06*glow)*(1 - f)
                # fill the points between the last row and this one
                r0, r1 = max(top, 0.0), min(row, PH)
                a = int(r0)
                while a < r1:
                    cov = min(r1, a + 1) - max(r0, a)
                    out[i, a, q] += (v - sky[a, q])*cov                      # a point shared by two pieces of sand gets no sky
                    a += 1
            top = max(top, row)
            px = row


def exr(path, a):
    """linear picture (rows from the top, 3 colours) as a half float EXR without packing"""
    h, w, _ = a.shape
    a = np.clip(a, 0, 60).astype("<f2")

    def at(name, kind, data):
        return name.encode() + b"\0" + kind.encode() + b"\0" + struct.pack("<i", len(data)) + data
    ch = b"".join(c.encode() + b"\0" + struct.pack("<iB3xii", 1, 0, 1, 1) for c in "BGR") + b"\0"
    box = struct.pack("<4i", 0, 0, w - 1, h - 1)
    head = struct.pack("<ii", 20000630, 2) + at("channels", "chlist", ch) + at("compression", "compression", b"\0") + at("dataWindow", "box2i", box) + at("displayWindow", "box2i", box)
    head += at("lineOrder", "lineOrder", b"\0") + at("pixelAspectRatio", "float", struct.pack("<f", 1)) + at("screenWindowCenter", "v2f", struct.pack("<2f", 0, 0)) + at("screenWindowWidth", "float", struct.pack("<f", 1)) + b"\0"
    n = w * 6
    first = len(head) + 8 * h
    with open(path + ".tmp", "wb") as f:
        f.write(head)
        f.write((first + np.arange(h, dtype="<u8") * (n + 8)).tobytes())
        for y in range(h):
            f.write(struct.pack("<ii", y, n) + a[y, :, ::-1].T.tobytes())
    os.replace(path + ".tmp", path)


if __name__ == "__main__":
    import time
    from PIL import Image
    t0 = time.time()
    PH = int(round(PW * HIGH / WIDE))
    D = 16.0 * np.exp(np.linspace(0, np.log(5200 / 16.0), 2600 * FINE))

    def draw(G, sun, eye, PW=PW, PH=PH):
        out = np.zeros((PW * FINE, PH * FINE, 3))
        s_ = np.array(sun, float)
        column(PW * FINE, PH * FINE, D, s_ / np.linalg.norm(s_), out, eye, FOC, WIDE, HIGH, Z0, HOR, np.array(G, float))
        return out.reshape(PW, FINE, PH, FINE, 3).mean((1, 3)).transpose(1, 0, 2)[::-1]

    def show(a):
        return (np.clip((1 - np.exp(-a * .95)) ** (1 / 2.2), 0, 1) * 255).astype("u1")
    if "try" in sys.argv:                                                  # what the mouth of the den shows, several places side by side
        r = np.random.default_rng(int(opt.get("seed", 1)))
        T = []
        for i in range(12):
            G = (r.uniform(-1.15, -.45), r.uniform(46, 90), r.uniform(-3000, 3000), r.uniform(-3000, 3000), r.uniform(800, 1700))
            sun, eye = (-.86, r.uniform(-.15, .35), r.uniform(.30, .46)), r.uniform(8, 18)
            a = draw(G, sun, eye, 1100, int(1100 * HIGH / WIDE))
            h, w = a.shape[:2]
            T.append(show(a[int(h * .35):int(h * .90), int(w * .47):int(w * .86)]))
            print(i, "G", np.round(G, 2).tolist(), "sun", np.round(sun, 2).tolist(), "eye", round(eye, 1), flush=True)
        k = [np.concatenate(T[j:j + 3], 1) for j in range(0, 12, 3)]
        Image.fromarray(np.concatenate(k, 0)).save("/root/worlds/out/wallb/dunes_try.jpg", quality=90)
    else:
        G = [float(x) for x in opt.get("G", "-.57,58.4,-1708.69,835.99,1500").split(",")]
        a = draw(G, [float(x) for x in opt.get("sun", "-.86,.33,.32").split(",")], float(opt.get("eye", EYE)))
        exr(f"/root/worlds/cache/wallb/{opt.get('name', 'dunes')}.exr", a)
        Image.fromarray(show(a)).save(f"/root/worlds/out/wallb/{opt.get('name', 'dunes')}.jpg", quality=92, subsampling=0)
        print("dunes", a.shape, "mean", a.mean((0, 1)).round(2), flush=True)
    print(round(time.time() - t0), "s", flush=True)
