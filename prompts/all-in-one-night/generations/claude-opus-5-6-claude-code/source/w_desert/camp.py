"""tent, rugs, props, palms, water, fire, sparks, blown sand"""
import sys; sys.path.insert(0, "/root/work/christmas/w_desert"); from sky import *
W = "/root/work/christmas/w_desert/"; R_ = np.random.default_rng(77); LIB = {}
def prop(name, c, loc, h=None, L=None, rot=0.0, tilt=(0, 0), pick=None, sink=0.0, src=None, only=None):
    """bring a scanned prop, joined under one empty; h = height or L = longest side in globe metres"""
    if name not in LIB:
        old = set(bpy.data.objects)
        try: bpy.ops.import_scene.gltf(filepath=src or f"{W}props/{name}/{name}.gltf")
        except Exception as x: print("== MISSING", name); [bpy.data.objects.remove(o) for o in set(bpy.data.objects)-old]; return None
        new = [o for o in bpy.data.objects if o not in old]; bpy.context.view_layer.update(); LIB[name] = [(o.data, o.matrix_world.copy()) for o in new if o.type == "MESH"]
        for o in new: bpy.data.objects.remove(o)
    ms = LIB[name] if only is None else LIB[name][only:only+1]; P = np.concatenate([np.array([(M @ Vector(b))[:] for b in ((0, 0, 0),)]) for _, M in ms][:0] + [np.array([v.co[:] for v in me.vertices]) @ np.array(M)[:3, :3].T + np.array(M)[:3, 3] for me, M in ms]); lo, hi = P.min(0), P.max(0); f = (h/(hi-lo)[2]) if h else L/(hi-lo).max(); e = bpy.data.objects.new("at " + name, None); c.objects.link(e); mid = np.array([(lo+hi)[0]/2, (lo+hi)[1]/2, lo[2]])
    for me, M in ms: d = bpy.data.objects.new(name, me); c.objects.link(d); d.parent = e; d.matrix_basis = Matrix.Translation(-Vector(mid)) @ M
    e.scale = (f,)*3; e.rotation_euler = (tilt[0], tilt[1], rot); z = loc[2] if len(loc) > 2 else zat(*loc[:2]); e.location = (loc[0], loc[1], z - sink); return e
def earthen(e, tint):
    """clay instead of glaze"""
    for o in e.children:
        for q in o.data.materials:
            if q.get("clay"): continue
            q["clay"] = 1; b = next((x for x in q.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None); l = b.inputs["Base Color"].links
            if l: x = q.node_tree.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs[0].default_value = 1; q.node_tree.links.new(l[0].from_socket, x.inputs[6]); x.inputs[7].default_value = (*tint, 1); q.node_tree.links.new(x.outputs[2], b.inputs["Base Color"])
    return e
def pic(name, A):
    h, w = A.shape[:2]; im = bpy.data.images.new(name, w, h); px = np.ones((h, w, 4), np.float32); px[..., :3] = np.clip(A, 0, 1); im.pixels.foreach_set(px.ravel()); im.pack(); return im
def rug_art(seed, w=768, h=512):
    """woven rug: borders, medallions, stepped diamonds. knots are 4 px"""
    r = np.random.default_rng(seed); pal = [np.array(q) for q in ((.42, .035, .028), (.055, .06, .16), (.72, .55, .34), (.52, .18, .045), (.06, .035, .03), (.16, .22, .15))]; r.shuffle(pal[1:4]); g = 4; a, b = h//g, w//g; y, x = np.mgrid[0:a, 0:b]; u = np.minimum(x, b-1-x); v = np.minimum(y, a-1-y); e = np.minimum(u, v); A = np.zeros((a, b, 3)); A[:] = pal[0]
    cx, cy = np.abs(x-(b-1)/2), np.abs(y-(a-1)/2)
    for k, (R0, c) in enumerate([(54, 1), (48, 2), (44, 3), (33, 1), (27, 2), (20, 0), (11, 2), (6, 4)]): A[(cx + cy*1.15 + 2*((np.floor(cy/3)) % 2)) < R0] = pal[c]
    f = ((x//3*7 + y//3*13) % 29 == 0) & (e > 24); A[f] = pal[2]; s_ = ((x+y) % 22 < 3) & (cx + cy*1.15 > 58); A[s_ & (e > 24)] = pal[3]
    for lo, hi, c in ((0, 2, 4), (2, 5, 2), (5, 7, 0), (7, 18, 1), (18, 20, 2), (20, 22, 4), (22, 24, 3)): A[(e >= lo) & (e < hi)] = pal[c]
    m = (e >= 8) & (e < 17); t = np.where(u < v, y, x) % 14; q = np.abs(t-7) + np.abs(e-12); A[m & (q < 5)] = pal[3]; A[m & (q < 3)] = pal[2]; A = A * r.uniform(.78, 1.12, (a, b, 1)) * (1 + .16*np.sin(y/2.3 + 4*np.sin(y/17)))[..., None]; return np.kron(A, np.ones((g, g, 1)))[:, :, :]
def stripe_art(seed, w=1024, h=256):
    """tent wall: dark goat hair with pale and red woven bands"""
    r = np.random.default_rng(seed); A = np.zeros((h, w, 3)); A[:] = (.030, .022, .018); y = np.arange(h); x = np.arange(w)
    for c0, wd, col in ((26, 10, (.50, .40, .27)), (44, 4, (.36, .035, .025)), (96, 16, (.52, .42, .29)), (118, 6, (.36, .035, .025)), (130, 4, (.52, .42, .29)), (196, 12, (.36, .035, .025)), (214, 5, (.52, .42, .29))):
        m = np.abs(y-c0) < wd; A[m] = col
        if wd > 9: z_ = np.abs(((x % 24)-12)) ; mm = (np.abs(y[:, None]-c0) < z_[None]*.7) & m[:, None]; A[mm] = (.04, .025, .02)
    return A * r.uniform(.75, 1.15, (h, w, 1)) * (1 + .12*np.sin(x*1.1))[None, :, None]
def cloth(name, im=None, col=None, sc=300, back=.25, uvrot=False):
    n = N(name); uv = n("TexCoord").outputs["UV"]; ob = n("TexCoord").outputs["Object"]
    if im: t = n("TexImage"); t.image = im; n.t.links.new(uv, t.inputs[0]); base_ = t.outputs[0]
    else: base_ = n.ramp(n("TexNoise", None, Vector=ob, Scale=26, Detail=6, Roughness=.7).outputs[0], [(.3, tuple(.6*q for q in col)), (.7, tuple(1.35*q for q in col))])
    we = n("TexWave", dict(bands_direction="X"), Vector=ob, Scale=sc, Distortion=1.5, Detail=2).outputs[0]; ws = n("TexWave", dict(bands_direction="Z"), Vector=ob, Scale=sc, Distortion=1.5, Detail=2).outputs[0]; no = n("TexNoise", None, Vector=ob, Scale=40, Detail=6, Roughness=.7).outputs[0]
    du = n("Mix", dict(data_type="RGBA"), i0=n.ramp(no, [(.52, 0.0), (.8, .45)])); n.t.links.new(base_, du.inputs[6]); du.inputs[7].default_value = (.36, .25, .15, 1); hgt = n.math("ADD", n.math("MULTIPLY", n.math("ADD", we, ws), .5), no); bu = n("Bump", None, Height=hgt, Strength=.55, Distance=.0012).outputs[0]
    p = n("BsdfPrincipled", None, Base_Color=du.outputs[2], Roughness=.93, Normal=bu, **{"Specular_IOR_Level": .15, "Sheen_Weight": .3}); tr = n("BsdfTranslucent", None, Color=du.outputs[2]); return n.out(n("MixShader", None, Fac=back, i1=p, i2=tr))
def sheet(name, F, nu, nv, c, mat, thick=.0012, uv=True):
    """surface from a function F(u, v) -> (x, y, z) arrays"""
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="xy"); P = np.stack(F(u, v), -1).reshape(-1, 3); i, j = np.meshgrid(np.arange(nv-1), np.arange(nu-1), indexing="ij"); p = i*nu+j; Q = np.stack([p, p+1, p+nu+1, p+nu], -1).reshape(-1, 4); o = quads(name, P, Q, c, mat)
    l = o.data.uv_layers.new(name="UVMap"); l.data.foreach_set("uv", np.stack([u.ravel()[Q.ravel()], v.ravel()[Q.ravel()]], 1).astype(np.float32).ravel())
    if thick: s_ = o.modifiers.new("t", "SOLIDIFY"); s_.thickness = thick; s_.offset = 0
    return o
GUST = [(0, .10), (11.5, .12), (12.55, .18), (12.85, 1.0), (13.3, .75), (13.7, .5), (14.3, .85), (15.0, .55), (15.7, .7), (16.6, .4), (18, .25), (56, .2)]
def gust(t): return float(np.interp(t, *zip(*GUST)))
def flutter(o, fields, amp, seed, rate=1.0):
    """wind in cloth or leaves: shape keys, each with its own rhythm. fields: list of (n,3) offsets"""
    n = len(o.data.vertices); B = np.empty(n*3, np.float32); o.data.vertices.foreach_get("co", B); o.shape_key_add(name="Basis"); r = np.random.default_rng(seed)
    for k, D in enumerate(fields):
        sk = o.shape_key_add(name=f"w{k}"); sk.slider_min = -3; sk.slider_max = 3; sk.data.foreach_set("co", (B + D.astype(np.float32).ravel())); f1, f2, p1, p2 = r.uniform(.7, 1.3), r.uniform(1.9, 3.1), r.uniform(0, 6.28), r.uniform(0, 6.28); T = np.concatenate([np.arange(10.8, 17.2, .05), np.arange(17.4, 57, .6)])
        for t in T: g = gust(t); sk.value = amp*(g*(.55*np.sin(6.283*f1*rate*t + p1) + .38*np.sin(6.283*f2*rate*t + p2)) + (.75*g if k == 0 else 0)); sk.keyframe_insert("value", frame=t*FPS)
def tent(c):
    an = np.radians(-26); ex = np.array([np.cos(an), np.sin(an)]); ey = np.array([-np.sin(an), np.cos(an)]); zg = zat(*TENT); LX, LY = .265, .150; g2 = lambda a, b: TENT + a*ex + b*ey       # ex along the tent, ey to its back
    poles = [(-.60, .0, .205), (.02, .02, .222), (.62, .0, .200)]; fp = [(-.86, -.98, .118), (-.30, -1.02, .150), (.32, -1.02, .148), (.88, -.96, .112)]; bp = [(-.88, 1.0, .060), (-.3, 1.03, .066), (.3, 1.03, .066), (.9, 1.0, .058)]
    def roof(u, v):
        a, b = 2*u-1, 2*v-1; pin = 1 - .055*np.cos(a*np.pi*1.5)**2*np.abs(b)**3; pa = 1 - .07*(1-b*b)*np.abs(a)**4; zf = np.interp(a, [p[0] for p in fp], [p[2] for p in fp]); zb = np.interp(a, [p[0] for p in bp], [p[2] for p in bp]); s = np.where(b < 0, -b, b); e = np.where(b < 0, zf, zb); rid = .178 - .040*np.abs(a)**3
        z = rid*(1-s) + e*s - .016*np.sin(np.pi*s)*(1-.3*np.abs(a)) - .014*np.clip(np.sin((a*.5+.5)*3*np.pi), 0, 1)*s**2
        for pa_, pb, h in poles: d = np.hypot((a-pa_)*LX, (b-pb)*LY); hh = h - np.interp(pa_, np.linspace(-1, 1, 50), .178-.040*np.abs(np.linspace(-1, 1, 50))**3); z = z + hh*np.exp(-d/.036)
        for q in fp + bp: d = np.hypot((a-q[0])*LX, (b-q[1])*LY); z = z + .010*np.exp(-(d/.022)**2)
        z = z + .0022*np.sin(a*31 + 3*b)*np.sin(b*5+1)*.6 + .0016*noise(a*LX, b*LY, 60, 300); A, B = a*LX*pa, b*LY*pin; return TENT[0]+A*ex[0]+B*ey[0], TENT[1]+A*ex[1]+B*ey[1], zg+z
    goat = cloth("goat hair", None, (.034, .025, .020), 420, .12); o = sheet("tent roof", roof, 220, 130, c, goat, .0016)
    # sewn strips on the roof: pale stitching lines as thin tubes
    for b in (.17, .335, .5, .665, .83):
        u = np.linspace(0.005, .995, 160); X = roof(u, u*0+b); tube("seam", np.stack(X, -1) + [0, 0, .0012], .0007, c, bpy.data.materials.get("seam") or pbr("seam", (.10, .075, .055), .95), 5)
    st = [pic(f"stripe{i}", stripe_art(i)) for i in range(2)]; wall = cloth("tent wall", st[0], None, 420, .28); inner = cloth("curtain", st[1], None, 420, .30)
    n = 220*130; P = np.empty(n*3, np.float32); o.data.vertices.foreach_get("co", P); P = P.reshape(-1, 3); v, u = np.divmod(np.arange(n), 220); a, b = 2*u/219-1, 2*v/129-1; pin_ = np.ones(n)
    for q in poles + fp + bp: pin_ *= 1-np.exp(-(((a-q[0])*LX)**2 + ((b-q[1])*LY)**2)/.030**2)
    A, B = a*LX, b*LY; nz = lambda f, s_: noise(A, B, f, s_); flutter(o, [np.stack([0*A+.15*k_, 0*A, k_], 1)*.0058*pin_[:, None]*1.0 for k_ in (np.sin(A*22+B*9)+.4*nz(30, 1), nz(17, 2)+.5*nz(34, 3), np.sin(A*41-B*20)*.7+.5*nz(40, 4))], 1.0, 5, 1.25)
    def hang(p0, p1, fold, col, seed, lift=0.0, name="wall", vis=1.0):
        def F(u, v):                                                                                    # from roof edge (v = 1) to the ground
            U = p0[0] + (p1[0]-p0[0])*u; V_ = p0[1] + (p1[1]-p0[1])*u; X = roof(U, V_); d = np.array([p1[0]-p0[0], (p1[1]-p0[1])*LY/LX]); d = d/np.linalg.norm(d); nn = d[0]*ey - d[1]*ex; w = (1-v)**.7; f = fold*w*(np.sin(u*np.linalg.norm([(p1[0]-p0[0])*2*LX, (p1[1]-p0[1])*2*LY])*150 + 2*np.sin(u*9+seed)) + .4*np.sin(u*47+seed*2)); top = X[2]-.0015; g_ = zg - .004 + lift; out_ = .010*(1-v)
            return X[0] + nn[0]*(f+out_), X[1] + nn[1]*(f+out_), g_ + (top-g_)*v
        q = sheet(name, F, 150, 40, c, col, .0013); m = len(q.data.vertices); vv, uu = np.divmod(np.arange(m), 150); fr = np.sin(np.pi*vv/39)**.8; nn = np.array([.5, -.8, 0]); flutter(q, [nn[None]*(.0042*fr*np.sin(uu/149*12+k*2+vv/39*2))[:, None] for k in range(2)], 1.0, seed+9, 1.4); return q
    hang((.0, .985), (1.0, .985), .0035, wall, 1); hang((.012, .02), (.012, 1.0), .0030, wall, 2); hang((.988, 1.0), (.988, .02), .0030, wall, 3); hang((.64, .03), (.985, .012), .0034, wall, 4); hang((.60, .10), (.60, .95), .0036, inner, 5, .002, "curtain")
    wood = pbr("pole wood", (.17, .10, .055), .75); rope = pbr("rope", (.56, .45, .30), .95)
    for q in poles + [(p[0], p[1]*.97, p[2]) for p in fp]:
        x, y = g2(q[0]*LX, q[1]*LY); X = roof(np.array([(q[0]+1)/2]), np.array([np.clip((q[1]+1)/2, 0, 1)])); t = np.linspace(0, 1, 14)[:, None]; tube("pole", np.array([x, y, zg-.01])*(1-t) + np.array([X[0][0], X[1][0], X[2][0]+.002])*t + .0010*np.sin(t*9+x*50), np.linspace(.0036, .0028, 14), c, wood, 9)
    pegs = [(p, 1.55) for p in fp] + [(p, 1.42) for p in bp] + [((-1.0, -.35, .1), 0), ((-1.0, .4, .1), 0), ((1.0, -.35, .1), 0), ((1.0, .4, .1), 0)]
    for (a, b, h), k in pegs:
        X = np.array([q[0] for q in roof(np.array([(a+1)/2]), np.array([np.clip((b+1)/2, 0, 1)]))]); pg = g2(a*LX*(1.18 if k else 1.42), b*LY*(k if k else 1.0)); pz = np.array([pg[0], pg[1], zat(*pg)+.007]); t = np.linspace(0, 1, 26)[:, None]; tube("guy rope", X*(1-t) + pz*t - np.array([0, 0, .007])*np.sin(np.pi*t), .0015, c, rope, 7); d = pz-X; d[2] = 0; d /= np.linalg.norm(d)+1e-9
        tube("peg", np.stack([pz + d*.004*1 + [0, 0, .006], pz - d*.004 - [0, 0, .016]]) @ np.eye(3), [.0030, .0016], c, wood, 8); a_ = np.linspace(0, 12, 40); tube('rope knot', pz + np.stack([.0036*np.cos(a_), .0036*np.sin(a_), .0002*a_-.001], 1), .0009, c, rope, 5)
    return roof, g2, zg, LX, LY
def ground_sheet(name, ctr, ang, w, h, c, mat, lift=.0022, wav=.0012, zfix=None):
    ca, sa = np.cos(ang), np.sin(ang)
    def F(u, v): a, b = (u-.5)*w, (v-.5)*h; X = ctr[0]+a*ca-b*sa; Y = ctr[1]+a*sa+b*ca; Z = height(X, Y, False) if zfix is None else X*0+zfix; e = np.minimum(np.minimum(u, 1-u)*w, np.minimum(v, 1-v)*h); return X, Y, Z + lift + wav*(noise(X, Y, 48, 401)+.6*noise(X, Y, 90, 402)) + .0028*np.exp(-(e/.004)**2)*np.clip(noise(X, Y, 35, 403), 0, 1)
    o = sheet(name, F, 90, 60, c, mat, .0022); fr = []; yarn = bpy.data.materials.get("fringe") or pbr("fringe", (.55, .43, .28), .95)
    V = []; Q = []
    for s_ in (-1, 1):
        for k in np.linspace(-.49, .49, int(h/.0022)):
            a0 = s_*w*.5; b = k*h; l = R_.uniform(.007, .012); j = R_.normal(0, .0018); p0, p1 = (a0, b), (a0+s_*l, b+j); base_i = len(V)
            for (a, bb), hh in ((p0, lift+.001), (((p0[0]+p1[0])/2, b+j*.3), lift*.9), (p1, .0008)):
                for db in (-.0004, .0004): X = ctr[0]+a*ca-(bb+db)*sa; Y = ctr[1]+a*sa+(bb+db)*ca; V.append((X, Y, (zat(X, Y) if zfix is None else zfix)+hh))
            Q += [(base_i, base_i+1, base_i+3, base_i+2), (base_i+2, base_i+3, base_i+5, base_i+4)]
    quads(name + " fringe", V, Q, c, yarn, False); return o
def palms(c):
    bark = N("palm bark"); ob = bark("TexCoord").outputs["Object"]; no = bark("TexNoise", None, Vector=bark("Mapping", None, Vector=ob, Scale=(120, 120, 25)), Scale=1, Detail=6).outputs[0]; bark.out(bark("BsdfPrincipled", None, Base_Color=bark.ramp(no, [(.3, (.10, .07, .045)), (.7, (.42, .30, .20))]), Roughness=.95, Normal=bark("Bump", None, Height=no, Strength=.8, Distance=.002).outputs[0])); bark = bark.m
    lf = N("palm leaf"); t = lf("Attribute", dict(attribute_name="tone")).outputs["Fac"]; pc = lf.ramp(t, [(0, (.34, .25, .13)), (.25, (.24, .24, .10)), (.6, (.13, .21, .085)), (1, (.19, .30, .12))]); lf.out(lf("MixShader", None, Fac=.35, i1=lf("BsdfPrincipled", None, Base_Color=pc, Roughness=.36), i2=lf("BsdfTranslucent", None, Color=pc)))
    for ip, (x, y, H, lean, az_, nf, FL) in enumerate([(.455, -.115, .50, .115, np.radians(168), 34, .200), (.545, -.060, .37, .060, np.radians(120), 30, .165), (.620, -.150, .235, .070, np.radians(175), 24, .150), (.395, -.165, .062, .012, np.radians(200), 14, .095)]):
        z0 = zat(x, y); s_ = np.linspace(0, 1, 90); C = np.stack([x + np.cos(az_)*lean*s_**1.7, y + np.sin(az_)*lean*s_**1.7, z0 - .012 + (H+.012)*s_], 1); rad = (.0125 + .009*np.exp(-s_/.06) + .004*ss(.86, 1, s_))*(.75 + .25*min(1, H/.4))
        tr = tube(f"palm {ip}", C, rad, c, bark, 16)
        V, Q = [], []                                                                                  # stubs of old leaves, wound round the stem
        for k in range(int(H/.0032)):
            f = k/(H/.0032); i = min(int(f*89), 88); a = k*2.39996; d = np.array([np.cos(a), np.sin(a), 0]); q = np.array([-d[1], d[0], 0]); p = C[i] + d*rad[i]*.86; b = len(V); w_ = .0052*(rad[i]/.012); up = np.array([0, 0, 1.0]); o_ = .0035 + .002*R_.random() + .010*ss(.9, 1, f)
            V += [p-q*w_, p+q*w_, p+q*w_*.5+up*.009+d*o_, p-q*w_*.5+up*.009+d*o_, p+up*.004-q*w_*.7, p+up*.004+q*w_*.7]; Q += [(b, b+1, b+2, b+3), (b+3, b+2, b+5, b+4)]
        o1 = quads(f"palm stubs {ip}", V, Q, c, bark, False)
        V, Q, tn, wt = [], [], [], []; top = C[-1]
        for k in range(nf):
            a = k*2.39996 + R_.normal(0, .15); age = k/nf; el0 = np.radians(82 - 95*age + R_.normal(0, 5)); L = FL*R_.uniform(.85, 1.1)*(1 - .25*(1-age)**2); n = 34; t_ = np.linspace(0, 1, n); el = el0 - np.radians(58 + 28*age)*t_**1.35; d = np.stack([np.cos(el)*np.cos(a), np.cos(el)*np.sin(a), np.sin(el)], 1); P = top + np.concatenate([[[0, 0, 0]], np.cumsum(d[:-1], 0)])*L/n + d[0]*.004; sid = np.array([-np.sin(a), np.cos(a), 0]); tone = np.clip(1.05 - 1.1*age**2.2 + R_.normal(0, .06), 0, 1)
            for i in range(n-1): 
                b = len(V); r0, r1 = .0013*(1-t_[i])+.0003, .0013*(1-t_[i+1])+.0003; up = np.cross(d[i], sid); V += [P[i]-sid*r0, P[i]+sid*r0, P[i+1]+sid*r1, P[i+1]-sid*r1, P[i]+up*r0*1.2, P[i+1]+up*r1*1.2]; Q += [(b, b+1, b+2, b+3), (b, b+4, b+5, b+3), (b+4, b+1, b+2, b+5)]; tn += [tone*.7]*6; wt += [t_[i]**1.6]*6
            m = 46
            for i in range(m):
                f = .14 + .86*i/m; j = min(int(f*(n-1)), n-2); p = P[j] + (P[j+1]-P[j])*(f*(n-1)-j); up = np.cross(d[j], sid); ll = L*.27*np.sin(np.pi*(.16+.80*f))**.8*R_.uniform(.85, 1.1)
                for s2 in (-1, 1):
                    di = sid*s2*.80 + d[j]*.62 + up*(.20 + .16*R_.normal()); di /= np.linalg.norm(di); w_ = up*.4 + d[j]*.7; w_ = w_ - di*(w_@di); w_ /= np.linalg.norm(w_); b = len(V); g = np.array([0, 0, -1.0]); mid = p + di*ll*.55 + g*ll*.05; tip = p + di*ll*.96 + g*ll*(.20+.15*age); ww = .0016*(FL/.2)
                    V += [p-w_*ww*.5, p+w_*ww*.5, mid+w_*ww, mid-w_*ww, tip]; Q += [(b, b+1, b+2, b+3), (b+3, b+2, b+4, b+4)]; tt = tone*R_.uniform(.8, 1.1); tn += [tt]*5; wt += [f**1.6, f**1.6, f**1.6*1.1, f**1.6*1.1, f**1.6*1.3]
        V = np.array(V); Qq = [q[:3] if q[2] == q[3] else q for q in Q]; r3 = np.linalg.norm(V, axis=1); V *= np.where(r3 > .772, .772/np.maximum(r3, 1e-6), 1)[:, None]
        o = mesh(f"palm leaves {ip}", V, Qq, c, lf.m, False); o.data.attributes.new("tone", "FLOAT", "POINT").data.foreach_set("value", np.array(tn, np.float32)); wt = np.array(wt)[:, None]; ph = np.arctan2(V[:, 1]-top[1], V[:, 0]-top[0]); w1 = np.array([1.0, .25, -.25]); safe = ss(.775, .70, -(-np.linalg.norm(V, axis=1)))*1.0; safe = 1-ss(.72, .772, np.linalg.norm(V, axis=1)); sf = safe[:, None]
        flutter(o, [w1[None]*wt*.030*sf, np.stack([0*ph, np.sin(ph*2), np.cos(ph*3)], 1)*wt*.010*sf, np.stack([np.sin(ph*5), 0*ph, np.sin(ph*7)], 1)*wt*.007*sf], 1.0, 40+ip, .8 + .3*(H < .3))
        if ip < 2:                                                                                     # hanging bunches of dates
            V = []; dm = pbr("dates", (.12, .035, .012), .35)
            for q in range(3):
                a = az_ + 1.2 + q*1.9; e0 = top + np.array([np.cos(a), np.sin(a), -.6])*.020
                for _ in range(46): V.append(e0 + R_.normal(0, 1, 3)*[.0055, .0055, .012] + [0, 0, -.014])
            V = np.array(V); src = coll("date src"); 
            if not src.objects: ball("date", .0021, src, dm, 8, 6)
            hide(src); k_ = len(V); instancer(f"dates {ip}", V, np.tile(np.eye(3), (k_, 1, 1)), np.ones(k_), np.zeros(k_, int), src, c)
def hide(col):
    lc = bpy.context.view_layer.layer_collection.children.get(col.name)
    if lc: lc.exclude = True
def water(c):
    from land import LEVEL; z = LEVEL; n = N("water"); ob = n("TexCoord").outputs["Object"]; w4 = n("TexNoise", dict(noise_dimensions="4D"), Vector=ob, Scale=70, Detail=2); q = w4.inputs["W"]; q.default_value = 0; q.keyframe_insert("default_value", frame=0); q.default_value = 56*9/70; q.keyframe_insert("default_value", frame=3360)
    for f in action_curves(n.t):
        for k in f.keyframe_points: k.interpolation = "LINEAR"
    tl = np.radians(14.0); b = n("Bump", None, Height=w4.outputs[0], Strength=.10, Distance=.0008, Normal=n("VectorTransform", dict(vector_type="NORMAL", convert_from="OBJECT", convert_to="WORLD"), Vector=n("CombineXYZ", None, X=0.0, Y=-float(np.sin(tl)), Z=float(np.cos(tl))))).outputs[0]; vo = n("TexVoronoi", None, Vector=n("VectorMath", dict(operation="ADD"), i0=ob, i1=n("VectorMath", dict(operation="SCALE"), i0=w4.outputs[1], Scale=.0035).outputs[0]).outputs[0], Scale=95.0); rn = n("SeparateColor", None, Color=vo.outputs["Color"]).outputs[0]; star = n.math("MULTIPLY", n.ramp(vo.outputs["Distance"], [(.045, 1.0), (.13, 0.0)]), n.ramp(rn, [(.45, 0.0), (.75, .16), (1.0, 1.0)]))         # stars lying on the water, trembling with it
    m = n.out(n("AddShader", None, i0=n("AddShader", None, i0=n("Emission", None, Color=(.08, .27, .85), Strength=.030), i1=n("Emission", None, Color=(.62, .80, 1.0), Strength=n.math("MULTIPLY", star, 2.0))), i1=n("MixShader", None, Fac=.80, i1=n("BsdfDiffuse", None, Color=(.010, .040, .075)), i2=n("BsdfGlossy", None, Color=(.80, .90, 1.0), Roughness=.012, Normal=b)))); a = np.linspace(0, 2*np.pi, 90, endpoint=False); V = np.concatenate([[[WATER[0], WATER[1], z]], np.stack([WATER[0]+.156*np.cos(a), WATER[1]+.114*np.sin(a), 0*a+z], 1)]); r = np.linalg.norm(V, axis=1); V[:, :2] *= np.where(r > .78, .78/r, 1)[:, None]
    mesh("water", V, [(0, i+1, (i+1) % 90+1) for i in range(90)], c, m, False); rd = N("reed"); rd.out(rd("BsdfPrincipled", None, Base_Color=(.12, .13, .045), Roughness=.6)); V, Q = [], []
    for _ in range(420):
        a = R_.uniform(0, 6.28) if R_.random() < .4 else R_.normal(1.4, .45); s_ = R_.uniform(.93, 1.16); x, y = WATER[0]+.132*s_*np.cos(a), WATER[1]+.096*s_*np.sin(a)
        if x*x+y*y > .70**2: continue
        z0 = zat(x, y); h = R_.uniform(.012, .042); d = R_.normal(0, .35, 2) + [.25, 0]; b = len(V); w = np.array([np.cos(a*7), np.sin(a*7), 0])*.0009
        for t in (0, .5, 1): p = np.array([x+d[0]*h*t*t, y+d[1]*h*t*t, z0-.002+h*t]); V += [p-w*(1-.85*t), p+w*(1-.85*t)]
        Q += [(b, b+1, b+3, b+2), (b+2, b+3, b+5, b+4)]
    quads("reeds", V, Q, c, rd.m, False)
