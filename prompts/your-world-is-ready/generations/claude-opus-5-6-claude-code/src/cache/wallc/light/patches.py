"""what I change in the live files: {file: [(old text, new text), ...]}; every old text must be there exactly once"""
H = "/root/worlds/cache/wallc/light"
NEW = {"people/finer.py": H + "/finer.py", "people/joined.py": H + "/joined.py"}
CHANGES = {
    "city/hang.py": [
        # the numbers of all moving signs worked out before, off the card: every tenth picture held the card 15 s for them
        ("def play(t):\n", """_disk = {}


def signs_state(L):
    \"\"\"short sum of everything the numbers come from: the files of `signs` and _numbers() here\"\"\"
    import glob, hashlib, inspect
    h = hashlib.md5(inspect.getsource(_numbers).encode())
    for f in sorted(glob.glob(os.path.dirname(L.__file__) + "/*.py")):
        h.update(open(f, "rb").read())
    return h.hexdigest()[:12]


def _ready(k):
    \"\"\"are the numbers for picture k on the disk (made by cache/wallc/light/signtable.py), from exactly these files?  Otherwise they are worked out here as ever\"\"\"
    import glob, pickle
    if "state" not in _disk:
        _disk["state"], _disk["at"] = signs_state(MOVING[0][0]), {}
        for f in sorted(glob.glob(f"/root/worlds/cache/wallc/light/signs/{_disk['state']}/*.pkl")):
            for name, (base, P) in pickle.load(open(f, "rb")).items():
                for q, d in P.items():
                    _disk["at"][name, q] = base, d
        print(f"signs: {len(_disk['at'])} rows of numbers ready on the disk, state {_disk['state']}", flush=True)
    A = _disk["at"]
    if any((name, k) not in A for L, name, m, now in MOVING):
        return False
    row = []
    for L, name, m, now in MOVING:
        base, (whole, d) = A[name, k]
        new = d if whole else {**base, **d}
        row.append({b: v for b, v in new.items() if v != now.get(b)} if new.keys() == now.keys() else None)
    _table[k] = row
    return True


def play(t):
"""),
        ("    if k not in _table:\n        a = _asked", "    if k not in _table and not _ready(k):\n        a = _asked"),
    ],
    "signs/surface.py": [
        # a job that begins before 37.4 s was built without the words under the Earth: play() then found other nodes, the sign stood still up to 40.5 and the words jumped in at 0.0
        ("    if w and a > 0:\n", "    if w:                                                                       # also at strength 0, so that every second has the same nodes\n"),
    ],
    "people/moving.py": [
        ("    t = real(t)\n    ts = np.arange(-3, 8.26, .25)\n", "    t = real(t)\n    finer.ON[0] = q == \"move\" or (q == \"still\" and move.WIDE[0] > 0)\n    ts = np.arange(-3, 8.26, .25)\n"),
        ("from people import crowd, person, stuff\n", "from people import crowd, finer, joined, person, stuff\n"),
        # the table that moves the hair is the same for every double
        ("""            P, W = A[n + "P"], A[n + "W"]
            a, m = P.shape[:2]
            q = np.concatenate([P.reshape(-1, 3), np.ones((a * m, 1), "f4")], 1)
            s.B = (W.reshape(a * m, -1)[:, :, None] * q[:, None]).reshape(a * m, -1).astype("f4")          # points = B @ bones
""", """            if "B" + n not in A:
                P, W = A[n + "P"], A[n + "W"]
                a, m = P.shape[:2]
                q = np.concatenate([P.reshape(-1, 3), np.ones((a * m, 1), "f4")], 1)
                A["B" + n] = (W.reshape(a * m, -1)[:, :, None] * q[:, None]).reshape(a * m, -1).astype("f4")          # points = B @ bones
            s.B = A["B" + n]
"""),
        ("""        lod = 0 if d < d0 else 1 if d < d1 else 2
        x, y, z, h = crowd.place(p, t)
""", """        lod = finer.level(A, d if eye is not None else finer.nearest(T)) if finer.ON[0] else 0 if d < d0 else 1 if d < d1 else 2
        x, y, z, h = crowd.place(p, t)
"""),
        ("    L, n = [], [0, 0, 0]\n", "    L, n = [], [0, 0, 0]\n    if finer.ON[0]:\n        joined.begin()\n"),
        ("    add(L)\n    print(f\"people in motion: {len(L)}, full {n[0]}, middle {n[1]}, small {n[2]}, {sum(len(o.ob.data.vertices) for o in L) / 1e6:.1f} million points\", flush=True)\n",
         "    if finer.ON[0]:\n        joined.end()\n    add(L)\n    print(f\"people in motion: {len(L)}, full {n[0]}, middle {n[1]}, small {n[2]}\", flush=True)\n"),
        ("        n[lod] += 1\n", "        n[0 if lod == 0 else 2 if lod == 2 else 1] += 1\n"),
        ("""def add(L):
    def all_(t_):
        t_ = real(t_)
""", """def add(L):
    calls = [0]
    nets, own = joined.build(L)

    def all_(t_):
        calls[0] += 1
        if calls[0] == 2:                                                 # the place is built: colours, faces and resting hair lie in the scene now
            for o in L:
                finer.trim(o.A)
        t_ = real(t_)
        for k in nets:
            k.write(t_, _pool)
"""),
        ("""        for k in range(0, len(L), 48):                                    # some at a time, so that the memory stays small
            for o, r in zip(L[k:k + 48], _pool.map(lambda o: o.at(t_), L[k:k + 48])):
""", """        for k in range(0, len(own), 48):                                  # some at a time, so that the memory stays small
            for o, r in zip(own[k:k + 48], _pool.map(lambda o: o.at(t_), own[k:k + 48])):
"""),
    ],
    "people/hair.py": [
        ("_c = {}\n", "_c = {}\nTAKE = [None]                                                    # people/joined.py: takes the strands instead of having an object made for every head\n"),
        ("    hc = bpy.data.hair_curves.new(f\"H_{A['id']}\")\n", "    if TAKE[0]:\n        return TAKE[0](X, np.broadcast_to(r if r.ndim == 2 else r[:, None], (n, m)), c)\n    hc = bpy.data.hair_curves.new(f\"H_{A['id']}\")\n"),
    ],
    "city/cab.py": [
        ("""    key = (kind, tuple(col), brake, lamps, num)
    if key in _m:
        return _m[key]
    new = "ym" in CAR.get(kind, {})
""", """    new = "ym" in CAR.get(kind, {})
    key = (kind, "any" if new else brake, lamps, num)                        # the lacquer has the colour of the object (cars.car): one net and one material for all cars of a kind
    if key in _m:
        return _m[key]
    for k, m in _m.items():                                                  # the same lacquer with another number: only the two pictures with the lettering are others (building the nodes again took half a second each time)
        if new and len(k) == 4 and k[:3] == key[:3]:
            m = _m[key] = m.copy()
            m.cycles.emission_sampling = "NONE"
            for n in m.node_tree.nodes:
                if n.type == "TEX_IMAGE":
                    for e in ("_a", "_col"):
                        if bpy.path.basename(n.image.filepath) == f"{kind}{k[3]}{e}.png":
                            space = n.image.colorspace_settings.name
                            n.image = bpy.data.images.load(f"{C['cars']['DIR']}/{kind}{num}{e}.png", check_existing=True)
                            n.image.colorspace_settings.name = space
            return m
"""),
        ("    base = g.mixc(part, (*col, 1), own)\n", "    base = g.mixc(part, g.n(\"ObjectInfo\").outputs[\"Color\"], own)\n"),
    ],
    "people/cars.py": [
        ("    key = (tuple(col), brake, num)\n", "    key = (*((\"any\",) if kind in (\"taxi\", \"sedan\", \"suv\") else (tuple(col), brake)), num)      # those three have the colour from root.color\n"),
        ("        me.normals_split_custom_set_from_vertices(d[\"N\"].tolist()) if near else None\n", "        me.attributes.new(\"custom_normal\", \"FLOAT_VECTOR\", \"POINT\").data.foreach_set(\"vector\", np.asarray(d[\"N\"], \"f4\").ravel())\n"),
        ("""    root = bpy.data.objects.new(f"car_{kind}", c["body"][key])
""", """    root = bpy.data.objects.new(f"car_{kind}", c["body"][key])
    root.color = (*col, 1)
"""),
    ],
    "city/rooms.py": [
        ("""            k = {**q["k"], "hairs": False, "near": False}
""", """            k = {**q["k"], "hairs": False, "near": False}
            if finer.ON[0]:                                                # as fine as the picture can show from where the camera passes, and no finer
                k["lod"] = finer.level(q["A"], finer.nearest(q["at"]))
"""),
        ("        from people import moving\n        seen, L = {}, []\n", "        from people import finer, joined, moving\n        seen, L = {}, []\n        if finer.ON[0]:\n            joined.begin()\n"),
        ("            at(moving.real(t), 0)                                          # looked up once, before the threads ask\n        move.call(all_)\n",
         "            at(moving.real(t), 0)                                          # looked up once, before the threads ask\n        if finer.ON[0]:\n            joined.end()\n        move.call(all_)\n"),
    ],
    "common/move.py": [
        # Blender without a window does not listen to "new keys are LINEAR": all keys were soft ones, so the first and the last pictures of every job had a wrong blur (cars up to 18 mm off between two pictures)
        ("            for c in (\"location\", \"rotation_quaternion\", \"scale\"):\n                ob.keyframe_insert(c, frame=n)\n",
         "            for c in (\"location\", \"rotation_quaternion\", \"scale\"):\n                ob.keyframe_insert(c, frame=n)\n        _straight(ob)\n"),
        ("            ob.location = q\n            ob.keyframe_insert(\"location\", frame=n)\n",
         "            ob.location = q\n            ob.keyframe_insert(\"location\", frame=n)\n        _straight(ob)\n"),
        ("def _curves(ob):\n", """def _straight(ob):
    '''every way between two keys straight and even (1 = LINEAR); the wish in the settings is not heard by Blender in the background'''
    for c in _curves(ob):
        c.keyframe_points.foreach_set("interpolation", [1] * len(c.keyframe_points))
        c.update()


def _curves(ob):
"""),
        ("""def says():
""", """_turn = [1]


def nudge(sc):
    \"\"\"kept data (run.py keep): Cycles only looks again at what has changed. Something that stops moving keeps the blur of the picture before and turns white or hollow.
    So everything that ever moves is shifted by a hundredth of a millimetre, the other way in every picture, counted by pictures drawn (a thousandth would be lost in rounding 40 m from the middle)\"\"\"
    _turn[0] = -_turn[0]
    for ob in {o.name: o for o in [q[0] for q in OBJ + LOC + PTS] + MORE}.values():
        ob.delta_location[2] = 1e-5 * _turn[0]


def says():
"""),
        ("OBJ, PTS, NUM, CALL, STILL, LOC = [], [], [], [], [], []\n", "OBJ, PTS, NUM, CALL, STILL, LOC = [], [], [], [], [], []\nWIDE = [0]                                    # width of the pictures in points, set by film/run.py before it builds a place; 0 = nobody has said it\nMORE = []                                     # objects that a move.call() writes: people/joined.py puts its nets here (for nudge)\n"),
        ("    for k in (OBJ, PTS, NUM, CALL, STILL, LOC):\n", "    for k in (OBJ, PTS, NUM, CALL, STILL, LOC, MORE):\n"),
    ],
    "film/run.py": [
        # the same for the camera: its own blur was 47 % too long in every picture
        ("            ob.data.dof.keyframe_insert(\"focus_distance\", frame=k)\n    return ob\n",
         "            ob.data.dof.keyframe_insert(\"focus_distance\", frame=k)\n    move._straight(ob)                                                     # Blender in the background does not hear the wish LINEAR above\n    move._straight(ob.data)\n    return ob\n"),
        ("""    if "same" in o:
        return same(""", """    move.WIDE[0] = size[0]
    if "same" in o:
        return same("""),
        ("""                    move.step(t, blur, film.FPS)
                    s2 = time.time()
""", """                    move.step(t, blur, film.FPS)
                    if "keep" in o:
                        move.nudge(sc)
                    s2 = time.time()
"""),
        ("""            move.step(m / film.FPS, blur, film.FPS)
            camera_keys(sc, mod, name, m, got, False)
""", """            move.step(m / film.FPS, blur, film.FPS)
            if "keep" in sys.argv:
                move.nudge(sc)
            camera_keys(sc, mod, name, m, got, False)
"""),
    ],
}
