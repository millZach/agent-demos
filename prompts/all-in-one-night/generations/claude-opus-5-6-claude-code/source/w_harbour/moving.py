# ---- everything that moves, and the lamps. Runs inside build.py ----
LC = np.array([LH[0], LH[1], LHZ + 14.9]); T0 = T_ON[1]
def warm(o, v, t=T0): key(o, "energy", [(0, 0), (t, 0), (t + .10, .10 * v), (t + .30, .80 * v), (t + .55, v)]) if hasattr(o, "energy") else key(o, "default_value", [(0, 0), (t, 0), (t + .10, .10 * v), (t + .30, .80 * v), (t + .55, v)])
def linear(idb):
    a = idb.animation_data.action
    for la in a.layers:
        for sp in la.strips:
            for bag in sp.channelbags:
                for fc in bag.fcurves:
                    fc.extrapolation = "LINEAR"
                    for k_ in fc.keyframe_points: k_.interpolation = "LINEAR"
piv = bpy.data.objects.new("H beam turn", None); W.objects.link(piv); piv.location = LC * S
for t, a, e in ((0, 30, 0), (4.4, 118, 0), (5.2, 147, 0), (6.0, 210, 0), (6.55, 263, 0), (7.1, 306, 0), (8.2, 345, 0), (12, 372, 0), (56, 480, 0)): piv.rotation_euler = (0, 0, math.radians(a)); piv.keyframe_insert("rotation_euler", index=2, frame=t * 60)
tilt = bpy.data.objects.new("H beam tilt", None); W.objects.link(tilt); tilt.parent = piv
for t, a in ((0, 9), (5.3, 9), (5.95, 10), (6.55, -1), (7.2, -9), (56, -10)): tilt.rotation_euler = (0, math.radians(a), 0); tilt.keyframe_insert("rotation_euler", index=1, frame=t * 60)
# shaft: nested soft cones along +x
B = Geo()
for r0, r1 in ((.42, 5.4), (.26, 2.9)): x = np.linspace(.5, 60, 40); a_ = np.linspace(0, 2 * pi, 48, endpoint=False); r_ = r0 + (r1 - r0) * x / 60; B.grid("beam", np.stack([np.broadcast_to(x, (48, 40)), np.outer(np.cos(a_), r_), np.outer(np.sin(a_), r_)], -1), close=True)
for o in B.build(W, mt, "H shaft ").values(): o.parent = tilt; o.visible_shadow = False
warm(M["_beam"], .62)
sp = lamp("KEYLIGHT harbour beam", W, (0, 0, 0), 0, COL["harbour"], .006, "SPOT"); sp.parent = tilt; sp.rotation_euler = (0, -pi / 2 + math.radians(32), 0); sp.location = (3.9 * S, 0, -.4 * S); sp.data.spot_size = math.radians(94); sp.data.spot_blend = .8; warm(sp.data, 52)
pt = lamp("KEYLIGHT harbour", W, LC * S, 0, COL["harbour"], .012); warm(pt.data, 9.0)
# lens that turns
B = Geo(); z = np.linspace(-.92, .92, 60); rr = .50 + .18 * np.cos(z / .92 * pi / 2) + .035 * (np.abs((z * 7) % 1 - .5) * 2); B.lathe("lens", np.stack([rr, z], -1), 40); [B.beam("brass", (.66 * np.cos(q), .66 * np.sin(q), -.98), (.66 * np.cos(q), .66 * np.sin(q), .98), .05) for q in np.arange(6) * pi / 3]; [B.lathe("brass", [(.55, h_), (.70, h_), (.70, h_ + .07), (.55, h_ + .07)], 36) for h_ in (-1.0, .93)]
a_ = np.linspace(0, 2 * pi, 40); [B.tube("brass", np.stack([0 * a_ + .70, q * np.cos(a_), q * np.sin(a_)], -1), .02, 5) for q in (.45, .3, .15)]
for o in B.build(W, mt, "H optic ").values(): o.parent = piv
warm(M["_lens"], 8); warm(M["_halo"], 3.0); B = Geo(); B.blob("halo", (0, 0, 0), (3.4, 3.4, 3.4), (.5, .5, .5), 24); B.build(W, mt, "H ")["halo"].parent = piv; B = Geo(); B.blob("bulb", (0, 0, 0), (.10, .10, .24), (.02, .010, .003), 8); B.build(W, mt, "H filament ")["bulb"].parent = piv
# weak warm places, lit all night
lamp("H yard lamp", W, np.array([-6.2, 2.0, float(land(-6.2, 2.0)) + 3.2]) * S, .22, WARM, .003); lamp("H church lamp", W, np.array([CH[0] + 1.75, CH[1] - 5.2, zc + 2.9]) * S, .55, WARM, .004); L2 = Geo()
for x, y, h_ in ((-6.2, 2.0, 3.2), (CH[0] + 1.75, CH[1] - 5.2, 3.0)): z = float(land(x, y)); L2.beam("wood", (x + .5, y + .1, z - .3), (x + .5, y + .1, z + h_ + .35), .12, TIMB); L2.beam("iron", (x + .5, y + .1, z + h_ + .28), (x, y, z + h_ + .28), .04); L2.lathe; L2.blob("bulb", (x, y, z + h_ + .08), .10, (1, .60, .26), 8); L2.blob("iron", (x, y, z + h_ + .22), (.24, .24, .07), (.1, .1, .1), 9); L2.blob("snow", (x, y, z + h_ + .27), (.2, .2, .10), (.9, .9, .9), 8)
# lamp over the shed door and the deck lamp of the big boat
c_ = np.array([-6.9, -12.60, FL + 2.3]); L2.tube("iron", [c_ + [0, .55, .35], c_ + [0, .2, .5], c_ + [0, 0, .32]], .03, 6); L2.lathe; L2.blob("iron", c_ + [0, 0, .22], (.27, .27, .09), (.1, .1, .1), 9); L2.blob("snow", c_ + [0, 0, .28], (.22, .22, .10), (.9, .9, .9), 7); L2.blob("bulb", c_ + [0, 0, .06], .09, (1, .60, .26), 8); lamp("H shed lamp", W, (c_ - [0, .1, .12]) * S, .30, WARM, .003)
hb = next(b_ for b_ in BOATS if b_[0] == "hero"); q_ = Rz(np.radians(hb[3])) @ np.array([-.9, -1.0, 3.35]) + np.array([hb[1], hb[2], WL]); lamp("H sea glow", W, np.array([-1.5, -20.5, WL - 3.4]) * S, .95, (.55, 1.0, .72), .05)
# the lantern on the pier head swings
lp = np.array([-.66, -23.15, PZ]); L2.beam("wood", lp, lp + [0, 0, 3.0], .13, TIMB); L2.beam("wood", lp + [0, 0, 2.9], lp + [.85, -.1, 2.9], .08, TIMB); L2.blob("snow", lp + [0, 0, 3.0], (.1, .1, .14), (.9, .9, .9), 7); L2.slab(lp + [.05, -.09, 2.94], (.8, -.1, 0), (0, .09, 0), .10, .05); wreath(L2, lp + [0, -.08, 2.2], 0, .25); L2.build(W, mt, "H street ")
hk = bpy.data.objects.new("H lantern hook", None); W.objects.link(hk); hk.location = (lp + [.72, -.09, 2.86]) * S; B = Geo(); B.tube("iron", [(0, 0, 0), (0, 0, -.28)], .012, 4); B.lathe("iron", [(.02, -.26), (.10, -.31), (.17, -.40), (.18, -.43), (.12, -.43)], 14); B.lathe("iron", [(.0, -.86), (.17, -.86), (.17, -.80), (.12, -.78), (0, -.78)], 14); [B.beam("iron", (.13 * np.cos(q), .13 * np.sin(q), -.43), (.13 * np.cos(q), .13 * np.sin(q), -.80), .02) for q in np.arange(4) * pi / 2 + .4]; B.lathe("lampglass", [(.105, -.44), (.125, -.6), (.105, -.79)], 16); B.blob("bulb", (0, 0, -.63), (.045, .045, .10), (1, .58, .22), 8)
for o in B.build(W, mt, "H lantern ").values(): o.parent = hk
l = lamp("H pier lantern", W, np.array([0, -.0, -.63]) * S, .34, WARM, .002); l.parent = hk
for t in wt(46): hk.rotation_euler = (.13 * math.sin(t * 2.35) + .03 * math.sin(t * 1.1), .16 * math.sin(t * 2.35 + .7) * (1 + .3 * math.sin(t * .4)), 0); hk.keyframe_insert("rotation_euler", frame=t * 60)
# gull: shifts its weight, turns its head and body
gp = np.array([1.75, -23.45, PZ + .95]); B = Geo(); gull(B, (0, 0, 0), 0); ge = bpy.data.objects.new("H gull", None); W.objects.link(ge); ge.location = gp * S; [setattr(o, "parent", ge) for o in B.build(W, mt, "H gull ").values()]
for t, a, r_ in ((0, 200, 0), (3.6, 200, 0), (4.4, 212, .06), (5.6, 206, -.03), (6.3, 236, .05), (7.4, 232, 0), (8.6, 250, -.05), (10.5, 246, 0), (13, 220, .03), (46, 230, 0)): ge.rotation_euler = (r_, r_ * .6, math.radians(a)); ge.keyframe_insert("rotation_euler", frame=t * 60)
B = Geo(); gull(B, np.array([-7.0, -15.55, PZ + .95]), 2.6); gull(B, (4.6, 1.95 - 7.3, FL + .2 + 4.8 + 2.55 + .55), 4.4); B.build(W, mt, "H gulls ")
# ---- geometry nodes that run on the frame ----
def nodes(name, o):
    g = bpy.data.node_groups.new(name, "GeometryNodeTree"); g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry"); g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry"); m = o.modifiers.new(name, "NODES"); m.node_group = g; q = g.nodes.new; L = g.links.new
    def mt_(op, a, b=0.0, c=0.0):
        n_ = q("ShaderNodeMath"); n_.operation = op
        for i_, v_ in enumerate((a, b, c)):
            if isinstance(v_, bpy.types.NodeSocket): L(v_, n_.inputs[i_])
            else: n_.inputs[i_].default_value = v_
        return n_.outputs[0]
    def at(nm): a = q("GeometryNodeInputNamedAttribute"); a.data_type = "FLOAT"; a.inputs["Name"].default_value = nm; return a.outputs["Attribute"]
    return g, q, L, mt_, at, q("NodeGroupInput").outputs[0], q("NodeGroupOutput").inputs[0], q("GeometryNodeInputSceneTime").outputs["Seconds"]
# flag on a pole beside the red house
fx, fy = -9.3, -.2; fz_ = float(land(fx, fy)); B = Geo(); B.tube("trim", [(fx, fy, fz_ - .3), (fx, fy, fz_ + 8.2)], [.07, .04], 9, (.6, .6, .57)); B.blob("brass", (fx, fy, fz_ + 8.28), .1, (.5, .4, .1), 7); B.rope("rope", (fx + .06, fy - .05, fz_ + 8.0), (fx + .08, fy - .06, fz_ + 1.2), .01, .0, 6); B.build(W, mt, "H pole "); u, v = np.meshgrid(np.linspace(0, 1, 61), np.linspace(0, 1, 31), indexing="ij"); cx, cy = np.abs(u - .36), np.abs(v - .5); col = np.where((np.minimum(cx * 2.2, cy * 1.35) < .075)[..., None], (.05, .08, .22), np.where((np.minimum(cx * 2.2, cy * 1.35) < .15)[..., None], (.62, .62, .60), (.42, .03, .03))); B = Geo(); B.grid("cloth", np.stack([u * 2.2, 0 * u, -v * 1.35], -1), col.reshape(-1, 3)); f = list(B.build(W, mt, "H flag ").values())[0]; f.location = np.array([fx + .05, fy, fz_ + 7.95]) * S
g, q, L, m_, at, gi, go, sec = nodes("flag", f); ps = q("GeometryNodeInputPosition").outputs[0]; sx = q("ShaderNodeSeparateXYZ"); L(ps, sx.inputs[0]); x = m_("DIVIDE", sx.outputs[0], S); z = m_("DIVIDE", sx.outputs[2], S); w1 = m_("SINE", m_("ADD", m_("SUBTRACT", m_("MULTIPLY", x, 3.6), m_("MULTIPLY", sec, 5.2)), m_("MULTIPLY", z, .9))); w2 = m_("SINE", m_("SUBTRACT", m_("MULTIPLY", x, 6.1), m_("MULTIPLY", sec, 7.7))); a_ = m_("MULTIPLY", m_("MULTIPLY", x, .13), m_("ADD", w1, m_("MULTIPLY", w2, .35))); sag = m_("MULTIPLY", m_("MULTIPLY", x, x), m_("ADD", -.13, m_("MULTIPLY", m_("SINE", m_("MULTIPLY", sec, .8)), .04))); cb = q("ShaderNodeCombineXYZ"); L(m_("MULTIPLY", m_("MULTIPLY", x, x), -.02 * S), cb.inputs[0]); L(m_("MULTIPLY", a_, S), cb.inputs[1]); L(m_("MULTIPLY", sag, S), cb.inputs[2]); sp_ = q("GeometryNodeSetPosition"); L(gi, sp_.inputs["Geometry"]); L(cb.outputs[0], sp_.inputs["Offset"]); L(sp_.outputs[0], go)
# snow: every flake falls through its own column and is born and dies at size zero
r = np.random.default_rng(8); n = 5200; a_ = r.uniform(0, 2 * pi, n); rr = 30.6 * np.sqrt(r.random(n)); X_, Y_ = rr * np.cos(a_), rr * np.sin(a_); top_ = np.sqrt(np.maximum(30.9 ** 2 - rr ** 2, 0)); bot_ = np.maximum(np.maximum(land(X_, Y_), WL), -top_); hh = top_ - bot_; ok = hh > 3; X_, Y_, top_, hh = X_[ok], Y_[ok], top_[ok], hh[ok]; n = len(X_)
me = bpy.data.meshes.new("H snowfall"); me.vertices.add(n); me.vertices.foreach_set("co", np.stack([X_, Y_, 0 * X_], -1).astype(np.float32).ravel()); vel = r.uniform(1.0, 1.9, n)
for nm, d in dict(top=top_, hh=hh, ph=r.random(n) * hh, vel=vel, sw=r.uniform(0, 6.28, n), fr=r.uniform(.5, 1.3, n), siz=(1 + .25 * (Y_ < -6)) * np.where((Y_ < -11) & (r.random(n) < .10), 1.35, 1) * r.uniform(.026, .062, n) * r.choice([1, 1, 1.35], n)).items(): me.attributes.new(nm, "FLOAT", "POINT").data.foreach_set("value", d.astype(np.float32))
fl = bpy.data.objects.new("H snowfall", me); W.objects.link(fl); fc = bpy.data.collections.new("H flake kinds"); fc.use_fake_user = True
for i in range(3): B = Geo(); B.blob("flake", (0, 0, 0), (1 / S, .9 / S, .72 / S), (.9, .9, .9), 7, .75, 2.6, i); o = list(B.build(fc, mt, f"flake{i} ").values())[0]; 
g, q, L, m_, at, gi, go, sec = nodes("snowfall", fl); fall = m_("MODULO", m_("ADD", at("ph"), m_("MULTIPLY", sec, at("vel"))), at("hh")); hh_ = at("hh"); ps = q("ShaderNodeSeparateXYZ"); L(q("GeometryNodeInputPosition").outputs[0], ps.inputs[0]); th = m_("ADD", m_("MULTIPLY", sec, at("fr")), at("sw")); cb = q("ShaderNodeCombineXYZ"); L(m_("MULTIPLY", m_("ADD", ps.outputs[0], m_("MULTIPLY", m_("SINE", th), .38)), S), cb.inputs[0]); L(m_("MULTIPLY", m_("ADD", ps.outputs[1], m_("MULTIPLY", m_("COSINE", m_("MULTIPLY", th, .83)), .34)), S), cb.inputs[1]); L(m_("MULTIPLY", m_("SUBTRACT", at("top"), fall), S), cb.inputs[2])
sp_ = q("GeometryNodeSetPosition"); L(gi, sp_.inputs["Geometry"]); L(cb.outputs[0], sp_.inputs["Position"]); mv = q("GeometryNodeMeshToPoints"); L(sp_.outputs[0], mv.inputs[0]); io = q("GeometryNodeInstanceOnPoints"); L(mv.outputs[0], io.inputs["Points"]); ci = q("GeometryNodeCollectionInfo"); ci.inputs["Collection"].default_value = fc; ci.inputs["Separate Children"].default_value = True; ci.inputs["Reset Children"].default_value = True; L(ci.outputs[0], io.inputs["Instance"]); io.inputs["Pick Instance"].default_value = True
fade = m_("MULTIPLY", m_("MINIMUM", m_("MULTIPLY", fall, .8), 1.0), m_("MINIMUM", m_("MULTIPLY", m_("SUBTRACT", hh_, fall), 2.2), 1.0)); L(m_("MULTIPLY", m_("MULTIPLY", fade, at("siz")), S), io.inputs["Scale"]); er = q("ShaderNodeCombineXYZ"); L(m_("MULTIPLY", th, 1.7), er.inputs[0]); L(m_("MULTIPLY", th, 1.1), er.inputs[1]); L(at("sw"), er.inputs[2]); eu = q("FunctionNodeEulerToRotation"); L(er.outputs[0], eu.inputs[0]); L(eu.outputs[0], io.inputs["Rotation"]); L(io.outputs[0], go); me.materials.append(mt["flake"])
# smoke from the chimneys
B = Geo(); sm_ = [p_ for p_, k_ in parts.smokes]
for i, p_ in enumerate(sm_):
    if i in (4, 7): continue
    L_ = 7.5 + 2.5 * r.random(); t = np.linspace(0, 1, 34); P = np.array(p_) + np.stack([3.4 * t ** 1.7 + .45 * np.sin(t * 6 + i) * t, .6 * np.sin(t * 4 + i * 2) * t, L_ * t], -1); R_ = .22 + 1.5 * t ** .9; ok = np.linalg.norm(P, axis=1) + R_ < 30.8; P, R_, t = P[ok], R_[ok], t[ok]
    if len(P) < 6: continue
    V, F = polytube(P, R_, 20, False); al = np.repeat(np.clip(t * 14, 0, 1) * (1 - t / t[-1]) ** 1.15, 20); B.add("smoke", V, F, np.stack([al] * 3, -1), .5)
for o in B.build(W, mt, "H ").values(): o.visible_shadow = False
k = M["_smoke"]
for t in (0, 60): k.default_value = (-.42 * t, 0, -1.25 * t); k.keyframe_insert("default_value", frame=t * 60)
M["_mist"].default_value = (0, 0, 0)
for t in (0, 60): M["_mist"].default_value = (.10 * t, 0, 0); M["_mist"].keyframe_insert("default_value", frame=t * 60)
key(M["_w"], "default_value", [(0, 0), (60, 60 * .5 / 1.7)]); key(M["_dust"], "default_value", [(0, 0), (60, 60 * .25 / .33)])
for t in (0, 60): M["_cloud"].default_value = (.16 * t, 0, 0); M["_cloud"].keyframe_insert("default_value", frame=t * 60)
key(M["_aur"], "default_value", [(0, 0), (60, 60)])
for nm in ("H smoke", "H mist", "H water", "H sky", "H beam"): linear(bpy.data.materials[nm].node_tree)
# thin mist in three sheets between the rows and over the far ice
B = Geo()
for y, z0, z1, x0, x1 in ((24, WL, WL + 9, -8, 26), (15.5, WL, WL + 6, 8, 27), (12.8, WL + 6, WL + 15, -26, 6)): x = np.linspace(x0, x1, 40); v = np.linspace(0, 1, 12); X_, V_ = np.meshgrid(x, v, indexing="ij"); Y_ = y - .008 * X_ ** 2; Z_ = z0 + (z1 - z0) * V_; l_ = np.sqrt(X_ ** 2 + Y_ ** 2 + Z_ ** 2); f_ = np.minimum(1, 30.5 / l_); ex = np.minimum(1, np.minimum(X_ - x0, x1 - X_) / 5); B.grid("mist", np.stack([X_ * f_, Y_ * f_, Z_ * f_], -1), np.stack([np.where(ex > .02, V_ * 1.0, 0) * 1.0] * 3, -1).reshape(-1, 3))
for o in B.build(W, mt, "H ").values(): o.visible_shadow = False; o.visible_diffuse = False
# cod in two slow rings under the ice; body and tail swing
for g_, (cx, cy, cz, rad_, n_, sp_, a00) in enumerate(((1.5, -19.3, WL - 4.2, 4.3, 15, .10, 3.1), (-13.5, -14.6, WL - 3.6, 3.4, 10, -.11, 1.0))):
    fe = bpy.data.objects.new(f"H fish {g_}", None); W.objects.link(fe); fe.location = np.array([cx, cy, cz]) * S; B = Geo(); bt, fp = [], []
    for i in range(n_):
        a = r.uniform(0, 3.6); q = rad_ + r.normal(0, .55); z = r.normal(0, .75); L_ = r.uniform(.95, 1.55); m0 = sum(len(x) for x in B.b.get("fish", dict(V=[]))["V"])
        with B.push(Rz(a if sp_ > 0 else a + pi), (q * np.cos(a), q * np.sin(a), z)):
            t = np.linspace(0, 1, 15); w_ = L_ * .115 * np.sin(np.clip(t * 1.10 + .05, 0, 1) * pi) ** .75 + .012; P = np.stack([0 * t, L_ * (.5 - t), 0 * t], -1); V, F = polytube(P, w_, 12); V[:, 0] *= .62; cb = (.30, .27, .15); B.add("fish", V, F, cb)
            for tri_ in ([(0, -.44, 0), (0, -.66, .13), (0, -.60, 0)], [(0, -.44, 0), (0, -.60, 0), (0, -.66, -.13)], [(0, .16, .10), (0, .02, .18), (0, -.02, .10)], [(0, -.06, .10), (0, -.16, .165), (0, -.20, .075)], [(0, -.24, .07), (0, -.33, .115), (0, -.36, .04)], [(0, -.08, -.10), (0, -.20, -.15), (0, -.22, -.07)]): B.add("fish", np.array(tri_) * L_, [[0, 1, 2]], (.24, .22, .13), None, False)
        W_ = sum(len(x) for x in B.b["fish"]["V"]) - m0; Vl = np.concatenate(B.b["fish"]["V"])[m0:]; d_ = np.array([-np.sin(a), np.cos(a)]) * (1 if sp_ > 0 else -1); al = (Vl[:, 0] - q * np.cos(a)) * d_[0] + (Vl[:, 1] - q * np.sin(a)) * d_[1]; bt.append(np.clip(.5 - al / L_, 0, 1.2)); fp.append(np.full(W_, r.uniform(0, 6.3)))
    f = B.build(W, mt, f"H cod {g_} ")["fish"]; f.parent = fe
    for nm, d in (("bt", np.concatenate(bt)), ("fp", np.concatenate(fp))): f.data.attributes.new(nm, "FLOAT", "POINT").data.foreach_set("value", d.astype(np.float32))
    g, q, L, m_, at, gi, go, sec = nodes(f"cod {g_}", f); ps = q("GeometryNodeInputPosition").outputs[0]; nv = q("ShaderNodeVectorMath"); nv.operation = "MULTIPLY"; L(ps, nv.inputs[0]); nv.inputs[1].default_value = (1, 1, 0); nn_ = q("ShaderNodeVectorMath"); nn_.operation = "NORMALIZE"; L(nv.outputs[0], nn_.inputs[0]); b_ = at("bt"); am = m_("MULTIPLY", m_("MULTIPLY", m_("ADD", .12, m_("MULTIPLY", b_, b_)), .13 * S), m_("SINE", m_("ADD", at("fp"), m_("SUBTRACT", m_("MULTIPLY", sec, 6.5), m_("MULTIPLY", b_, 4.5))))); sc_ = q("ShaderNodeVectorMath"); sc_.operation = "SCALE"; L(nn_.outputs[0], sc_.inputs[0]); L(am, sc_.inputs["Scale"]); so = q("GeometryNodeSetPosition"); L(gi, so.inputs["Geometry"]); L(sc_.outputs[0], so.inputs["Offset"]); L(so.outputs[0], go)
    for t in (0, 60): fe.rotation_euler = (0, 0, a00 + sp_ * t); fe.keyframe_insert("rotation_euler", index=2, frame=t * 60)
    linear(fe)
# weed sways
g, q, L, m_, at, gi, go, sec = nodes("weed", st["weed"]); ca = q("GeometryNodeInputNamedAttribute"); ca.data_type = "FLOAT_COLOR"; ca.inputs["Name"].default_value = "col"; sc_ = q("FunctionNodeSeparateColor"); L(ca.outputs["Attribute"], sc_.inputs[0]); al = sc_.outputs[3]; px = q("ShaderNodeSeparateXYZ"); L(q("GeometryNodeInputPosition").outputs[0], px.inputs[0]); ph_ = m_("ADD", m_("MULTIPLY", px.outputs[0], .55 / S), m_("MULTIPLY", px.outputs[2], .5 / S)); cb = q("ShaderNodeCombineXYZ"); L(m_("MULTIPLY", m_("MULTIPLY", al, .42 * S), m_("SINE", m_("SUBTRACT", ph_, m_("MULTIPLY", sec, 1.15)))), cb.inputs[0]); L(m_("MULTIPLY", m_("MULTIPLY", al, .22 * S), m_("SINE", m_("SUBTRACT", ph_, m_("MULTIPLY", sec, .8)))), cb.inputs[1]); so = q("GeometryNodeSetPosition"); L(gi, so.inputs["Geometry"]); L(cb.outputs[0], so.inputs["Offset"]); L(so.outputs[0], go)
# light from the windows and the moon falling through the open water
B = Geo(); amb = np.array((1.0, .50, .16)); moo = np.array((.20, .85, .72))
for x, y, c_, s_, r0, dx in ((8.4, -22.4, amb, .085, .9, -.8), (6.0, -23.4, amb, .06, .7, -.6), (12.2, -20.6, moo, .065, 1.1, -1.4), (1.6, -24.4, amb, .07, .8, .3), (-9.6, -23.6, moo, .075, 1.3, -1.6), (-13.6, -21.4, amb, .07, .8, .5), (-18.4, -18.0, amb, .07, .8, .6), (16.4, -17.6, moo, .055, 1.0, -1.2), (-4.6, -25.4, moo, .06, 1.1, -1.5)):
    t = np.linspace(0, 1, 12); L_ = 9.0; a_ = np.linspace(0, 2 * pi, 24, endpoint=False); rr_ = r0 * (1 + 1.7 * t); P = np.stack([x + dx * t + np.outer(np.cos(a_), rr_), y + 1.6 * t + np.outer(np.sin(a_), rr_ * .7), np.broadcast_to(WL - .1 - L_ * t, (24, 12))], -1); B.grid("shaft", P, tuple(c_), np.tile(s_ * (1 - t) ** 1.7 * sm(0, .22, t), 24), close=True)
for o in B.build(W, mt, "H ").values(): o.visible_shadow = False
for t in (0, 60): M["_shaft"].default_value = (.35 * t, 0, 0); M["_shaft"].keyframe_insert("default_value", frame=t * 60)
linear(bpy.data.materials["H shaft"].node_tree)
# the fisherman walks home with his lantern
from person import people
zg = PZ + .075; T_A, T_B = 1.4, 11.3; man, track = people(W, mt, [(LANE, -20.1), (LANE, -12.95)], T_A, T_B, zg)
lh = bpy.data.objects.new("H hand lantern", None); W.objects.link(lh); B = Geo(); B.tube("iron", [(0, 0, .02), (0, 0, -.10)], .010, 5); B.lathe("iron", [(.015, -.10), (.055, -.13), (.085, -.17), (.088, -.19), (.05, -.19)], 14); B.lathe("iron", [(0, -.43), (.088, -.43), (.088, -.39), (.05, -.38), (0, -.38)], 14); [B.beam("iron", (.07 * np.cos(q), .07 * np.sin(q), -.19), (.07 * np.cos(q), .07 * np.sin(q), -.39), .012) for q in np.arange(4) * pi / 2]; B.lathe("lampglass", [(.052, -.19), (.062, -.28), (.052, -.385)], 14); B.blob("bulb", (0, 0, -.285), (.026, .026, .055), (1, .58, .22), 7)
for o in B.build(W, mt, "H hand lantern ").values(): o.parent = lh
l = lamp("H walking lantern", W, np.array([0, 0, -.285]) * S, .34, WARM, .0015); l.parent = lh
for t in np.arange(0, T_B + .3, 1 / 12): tt_ = float(np.clip(t, T_A, T_B)); w_ = float(sm(T_A, T_A + 1, t) * (1 - sm(T_B - 1, T_B + .2, t))); lh.location = track(tt_)[1] * S; lh.rotation_euler = (.10 * w_ * math.sin(t * 2 * pi / 1.30 + .8), .07 * w_ * math.sin(t * 2 * pi / 1.30 * 2), 0); lh.keyframe_insert("location", frame=t * 60); lh.keyframe_insert("rotation_euler", frame=t * 60)
# his breath: one soft cloud every 2.6 s
for i, tb in enumerate(np.arange(1.7, 11.5, 2.15)):
    B = Geo(); B.blob("breath", (0, 0, 0), (1, .9, .8), (.5, .5, .5), 14, .22, 1.6, i); o = B.build(W, mt, f"H breath {i} ")["breath"]; o.visible_shadow = False; h0 = track(float(tb))[2] + [.02, .20, -.03]
    for u_ in np.linspace(0, 1, 13): t = tb + 1.9 * u_; o.location = (h0 + [.55 * u_ ** 1.2, .42 * u_ ** .6, .42 * u_ ** 1.1]) * S; k_ = .05 + .30 * u_ ** .7; o.scale = (k_, k_, k_ * .9); o.color = (1, 1, 1, .80 * float(sm(0, .12, u_)) * (1 - u_) ** 1.4); [o.keyframe_insert(p_, frame=t * 60) for p_ in ("location", "scale", "color")]
# dome: whole upper ball, clear from outside
u = np.linspace(0, 2 * pi, 160, endpoint=False); v = np.linspace(0, pi, 90); D = np.stack([np.outer(np.cos(u), np.sin(v)), np.outer(np.sin(u), np.sin(v)), np.outer(np.ones(160), -np.cos(v))], -1) * 31.45; B = Geo(); q_ = math.acos(14.0 / 31.45); ring = lambda v: np.stack([np.outer(np.cos(u), np.sin(v)), np.outer(np.sin(u), np.sin(v)), np.outer(np.ones(160), -np.cos(v))], -1) * 31.45; B.grid("sky", ring(np.linspace(q_, pi, 80)), close=True); B.grid("sea", ring(np.linspace(.2, q_, 24)), close=True); o = list(B.build(W, mt, "H ").values())
say("moving", len(sm_), "smokes")
