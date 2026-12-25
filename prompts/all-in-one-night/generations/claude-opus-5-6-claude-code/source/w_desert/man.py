"""somebody sits by the fire, seen from behind, and looks up when the sparks rise. sizes in real metres, face +y, scaled by S"""
from camp import *
def ell(name, c, ctr, r, mat, seg=28, rings=18): o = ball(name, 1, c, mat, seg, rings); V = np.array([v.co[:] for v in o.data.vertices])*r + ctr; o.data.vertices.foreach_set("co", V.astype(np.float32).ravel()); return o
def man(c, at, rot):
    root = bpy.data.objects.new("sitting man", None); c.objects.link(root); root.location = (*at, zat(*at)+.0015); root.rotation_euler = (0, 0, rot); root.scale = (S,)*3; parts = []; wool = cloth("cloak wool", None, (.30, .17, .085), 60, .10); scarf = N("scarf"); uv = scarf("TexCoord").outputs["UV"]
    ck = scarf("TexChecker", None, Vector=scarf("Mapping", None, Vector=uv, Scale=(46, 30, 1)), Scale=1, Color1=(.62, .55, .45), Color2=(.30, .045, .035)); no = scarf("TexNoise", None, Vector=scarf("TexCoord").outputs["Object"], Scale=30, Detail=5).outputs[0]; scarf.out(scarf("BsdfPrincipled", None, Base_Color=ck.outputs[0], Roughness=.9, Normal=scarf("Bump", None, Height=no, Strength=.4, Distance=.01).outputs[0], **{"Sheen_Weight": .4})); skin = pbr("skin", (.30, .155, .085), .55); black = pbr("agal", (.012, .010, .010), .8)
    # body under the cloth, so nothing is hollow
    limb = lambda p, q, r0, r1, m, nm: parts.append(tube(nm, np.array(p)*(1-np.linspace(0, 1, 12)[:, None]) + np.array(q)*np.linspace(0, 1, 12)[:, None], np.linspace(r0, r1, 12)*np.sin(np.clip(np.linspace(.12, 3.02, 12), 0, np.pi))**.25, c, m, 14))
    tw = cloth("trousers", None, (.30, .24, .17), 60, .1); parts += [ell("hips", c, (0, -.03, .13), (.19, .15, .13), tw), ell("chest", c, (0, -.055, .38), (.155, .105, .22), tw)]
    for x in (-1, 1): limb((x*.10, .02, .12), (x*.33, .25, .105), .088, .062, tw, "thigh"); limb((x*.33, .25, .10), (-x*.02, .33 + .03*x, .055), .060, .042, tw, "shin"); limb((x*.19, -.045, .52), (x*.265, .05, .29), .055, .045, wool, "arm"); limb((x*.265, .05, .29), (x*.12, .235, .205), .044, .030, wool, "forearm"); parts.append(ell("hand", c, (x*.095, .262, .198), (.030, .045, .020), skin)); parts.append(ell("foot", c, (-x*.06, .355 + .03*x, .04), (.055, .10, .035), skin))
    head = [ell("head", c, (0, -.030, .755), (.074, .094, .112), skin), ell("nose", c, (0, .066, .752), (.014, .018, .022), skin, 12, 8)]; limb((0, -.055, .56), (0, -.040, .70), .060, .052, skin, "neck")
    prof = lambda z, tab: [np.interp(z, [t[0] for t in tab][::-1], [t[k] for t in tab][::-1]) for k in (1, 2, 3)]
    CT = [(.600, .085, .062, -.050), (.575, .150, .085, -.050), (.535, .222, .118, -.050), (.44, .262, .150, -.045), (.29, .318, .185, -.035), (.14, .345, .225, -.025), (.0, .395, .265, -.02)]
    def cloak(u, v):
        ph = np.radians(118 + 304*u); z = .600*(1-v)**1.0; a, b, y0 = prof(z, CT); low = ss(.10, 1, v); f = 1 + low*(.050*np.sin(ph*9 + 1.5*np.sin(ph*2)) + .028*np.sin(ph*17 + 3*v)) + .02*np.sin(v*9 + ph*2)*low; return a*np.cos(ph)*f, y0 + b*np.sin(ph)*f, z + .004 + .010*low*np.sin(ph*9)*(1-v)
    ck_ = sheet("cloak", cloak, 220, 70, c, wool, .012); ST = [(.900, .004, .004, -.035), (.892, .040, .046, -.035), (.862, .072, .088, -.035), (.80, .090, .112, -.036), (.74, .094, .114, -.040), (.68, .092, .104, -.052), (.625, .118, .108, -.058), (.585, .165, .120, -.060), (.545, .215, .142, -.062), (.49, .225, .160, -.062), (.43, .205, .166, -.060)]
    def shawl(u, v):
        ph = np.radians(148 + 244*u); z = .900 - .47*v - .05*v*np.cos(np.radians(488*u-244))*0; a, b, y0 = prof(z, ST); low = ss(.35, .9, v); f = 1.0 + low*(.055*np.sin(ph*8 + 2) + .03*np.sin(ph*15+4*v)); top = ss(.0, .16, v); ph2 = ph if True else ph; q = (1-top); return a*np.cos(ph2)*f, y0 + b*np.sin(ph2)*f, z + .012*low*np.sin(ph*4)
    def cap(u, v): ph = 2*np.pi*u; z = .902 - .095*v; a, b, y0 = prof(z, ST); return a*1.012*np.cos(ph), y0 + b*1.012*np.sin(ph), z
    sh = sheet("scarf", shawl, 150, 80, c, scarf.m, .008); cp = sheet("scarf cap", cap, 90, 30, c, scarf.m, .006); t = np.linspace(0, 2*np.pi, 60); ag = [tube("agal", np.stack([.0935*np.cos(t), -.036 + .1155*np.sin(t), .828 + dz + .010*np.sin(t)], 1), .0085, c, black, 8) for dz in (0, .015)]
    def bend(P, deg):
        w = ss(.585, .72, P[:, 2]); a = np.radians(deg)*w; y, z = P[:, 1] + .045, P[:, 2] - .655; Q = P.copy(); Q[:, 1] = -.045 + y*np.cos(a) - z*np.sin(a); Q[:, 2] = .655 + y*np.sin(a) + z*np.cos(a); return Q
    for o in parts + head + [ck_, sh, cp] + ag:
        P = np.empty(len(o.data.vertices)*3, np.float32); o.data.vertices.foreach_get("co", P); P = P.reshape(-1, 3); isn = o in head + [sh, cp] + ag; o.parent = root
        if isn or o is ck_:
            B0 = bend(P, -9) if isn else P; o.data.vertices.foreach_set("co", B0.astype(np.float32).ravel()); o.shape_key_add(name="Basis")
            if isn:
                for nm, dg, ks in (("up1", 8, [(0, 0), (13.15, 0), (13.55, 1), (13.95, .0), (57, 0)]), ("up2", 27, [(0, 0), (13.35, 0), (13.98, 1.0), (14.7, .92), (16.2, 1.0), (57, .95)])): k = o.shape_key_add(name=nm); k.data.foreach_set("co", bend(P, dg).astype(np.float32).ravel()); key(k, "value", ks)
            w = np.exp(-((P[:, 2]-.45)/.16)**2); B = B0.copy(); B[:, 0] *= 1 + .022*w; B[:, 1] = -.05 + (B[:, 1]+.05)*(1 + .05*w); B[:, 2] += .006*ss(.3, .6, P[:, 2]); k = o.shape_key_add(name="breath"); k.data.foreach_set("co", B.astype(np.float32).ravel())
            for j in range(34): key(k, "value", [(j*1.75 + .3, float(j % 2))])
    return root
