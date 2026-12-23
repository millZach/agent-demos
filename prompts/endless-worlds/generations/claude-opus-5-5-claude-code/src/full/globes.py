"""The outside of each world's globe, as seen from the world before it. 1 = closed, 0 = clear."""
from base import *
def ball(name, seg=128):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=seg // 2, radius=R * 1.01); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); me.shade_smooth()
    return bpy.data.objects.new(name, me)
def shell(name, body, gloss=.04):
    """body(n) -> shader of the closed globe. It dissolves to clear glass that keeps a faint reflection."""
    def make(W):
        ob = ball(f'{name}_globe'); m = bpy.data.materials.new(ob.name)
        if not m.node_tree: m.use_nodes = True
        m.node_tree.nodes.clear(); n = NT(m.node_tree); v = n('ShaderNodeValue')
        fr = n('ShaderNodeMath', {0: n('ShaderNodeFresnel', {'IOR': 1.3}).outputs[0], 1: v}, operation='MULTIPLY')
        clear = n('ShaderNodeMixShader', {0: fr, 1: n('ShaderNodeBsdfTransparent'), 2: n('ShaderNodeBsdfGlossy', {'Roughness': gloss})})
        near = n('ShaderNodeMixShader', {0: v, 1: clear, 2: body(n)})
        back = n('ShaderNodeMixShader', {0: n('ShaderNodeNewGeometry').outputs['Backfacing'], 1: near, 2: n('ShaderNodeBsdfTransparent')})
        n('ShaderNodeOutputMaterial', {0: back}); ob.data.materials.append(m); return ob, v
    return make
def plain(color, rough=.2, metal=0.0): return lambda n: n('ShaderNodeBsdfPrincipled', {'Base Color': srgb(color), 'Roughness': rough, 'Metallic': metal, 'Coat Weight': .5})

def dial(k, body, glass, name, opening=1.6, geo=None, fade=None, tail=None, cells=0.0):
    """A globe seen face-on from world k-1's camera. body(n, c) and glass(n, c) return shaders; c holds face coordinates:
    x, y (face plane, 1 = rim), r (0 centre, 1 rim), a (angle 0..1, 0 = top, clockwise), depth, turn (beats), t (seconds). It clears from the middle outwards.
    geo(name, x, y, z) makes another mesh; fade=(lo, hi) keeps it closed longer; tail(n, c) shades faces in material slot 2; cells clears mesh cells ('rnd' attribute) one by one."""
    def make(W):
        z = path_of(k - 1)[-1]; z = z / np.linalg.norm(z); x = np.cross([0, 0, 1], z); x /= np.linalg.norm(x); y = np.cross(z, x)
        ob = geo(f'{name}_globe', x, y, z) if geo else ball(f'{name}_globe', 192); first = None
        for part in (body, tail):
            if part is None: continue
            m = bpy.data.materials.new(ob.name); m.cycles.emission_sampling = 'NONE'
            if not m.node_tree: m.use_nodes = True
            m.node_tree.nodes.clear(); n = NT(m.node_tree); M = lambda op, a, b=0.0, c=0.0, n=n: n('ShaderNodeMath', {0: a, 1: b, 2: c}, operation=op).outputs[0]
            raw, beats, secs = n('ShaderNodeValue'), n('ShaderNodeValue'), n('ShaderNodeValue'); first = first or raw
            W.tick.append(lambda fr, u, q=(raw, beats, secs), tip=part is tail: (setattr(q[0].outputs[0], 'default_value', getattr(W, 'flame', 1.0) if tip else first.outputs[0].default_value), setattr(q[1].outputs[0], 'default_value', fr['beats']), setattr(q[2].outputs[0], 'default_value', fr['t'])))
            v = n('ShaderNodeMapRange', {0: raw, 1: fade[0], 2: fade[1]}, interpolation_type='SMOOTHSTEP').outputs[0] if fade else raw.outputs[0]
            pos = n('ShaderNodeTexCoord').outputs['Object']; dot = lambda q, n=n, pos=pos: n('ShaderNodeVectorMath', {0: pos, 1: tuple(q / R)}, operation='DOT_PRODUCT').outputs['Value']
            c = dict(x=dot(x), y=dot(y), depth=dot(z), pos=pos, turn=beats.outputs[0], t=secs.outputs[0], M=M, v=v); c['r'] = M('SQRT', M('ADD', M('MULTIPLY', c['x'], c['x']), M('MULTIPLY', c['y'], c['y'])))
            c['a'] = M('FRACT', M('DIVIDE', M('ARCTAN2', c['x'], c['y']), TAU))
            if part is tail: sh = tail(n, c)
            else:
                nz = n('ShaderNodeTexNoise', {'Vector': pos, 'Scale': 5 / R, 'Detail': 5}).outputs[0]
                if cells: nz = n('ShaderNodeMix', {'Factor': cells, 2: nz, 3: n('ShaderNodeAttribute', attribute_name='rnd').outputs['Fac']}, data_type='FLOAT').outputs[0]
                op = M('SUBTRACT', M('MULTIPLY', v, 1 + opening), M('MULTIPLY', M('SUBTRACT', 1, c['r']), opening))
                op = M('ADD', op, M('MULTIPLY', M('SUBTRACT', nz, .5), M('MULTIPLY', M('MULTIPLY', v, M('SUBTRACT', 1, v)), 2.4)))
                op = n('ShaderNodeMapRange', {0: op, 1: 0.0, 2: 1.0}, interpolation_type='SMOOTHSTEP').outputs[0]
                melt = n('ShaderNodeValue'); melt.outputs[0].default_value = 0.0; W.v_melt = getattr(W, 'v_melt', []) + [melt]      # the glass itself is gone by the time the camera passes through it
                sh = n('ShaderNodeMixShader', {0: op, 1: n('ShaderNodeMixShader', {0: melt, 1: glass(n, c), 2: n('ShaderNodeBsdfTransparent')}), 2: body(n, c)})
                sh = n('ShaderNodeMixShader', {0: n('ShaderNodeNewGeometry').outputs['Backfacing'], 1: sh, 2: n('ShaderNodeBsdfTransparent')})
            n('ShaderNodeOutputMaterial', {0: sh}); ob.data.materials.append(m)
        return ob, first
    return make

def ring(M, r, at, w): return M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', r, at)), w)          # 1 on a thin ring
def ray(M, a, count, w, off=0.0):                                                             # 1 on thin radial marks; w = half width, share of the gap
    return M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', M('FRACT', M('ADD', M('MULTIPLY', a, count), .5 + off)), .5)), w)
def band(M, r, lo, hi): return M('MULTIPLY', M('GREATER_THAN', r, lo), M('LESS_THAN', r, hi))

def enamel(n, c):
    """Fired cream enamel with gold-inlaid marks over an engine-turned sunburst, two blued hands that step on the beat."""
    M, r, a = c['M'], c['r'], c['a']
    wave = M('SINE', M('ADD', M('MULTIPLY', r, 210), M('MULTIPLY', M('SINE', M('MULTIPLY', a, TAU * 36)), 2.2)))      # guilloche
    inner = n('ShaderNodeMapRange', {0: r, 1: .60, 2: .57}).outputs[0]
    stain = n('ShaderNodeTexNoise', {'Vector': c['pos'], 'Scale': 3 / R, 'Detail': 9, 'Roughness': .65}).outputs[0]
    crack = n('ShaderNodeTexVoronoi', {'Vector': c['pos'], 'Scale': 10 / R}, feature='DISTANCE_TO_EDGE').outputs[0]
    crack = M('MULTIPLY', M('LESS_THAN', crack, .012), M('GREATER_THAN', stain, .53))
    mix = lambda f, p, q: n('ShaderNodeMix', {'Factor': f, 6: p, 7: q}, data_type='RGBA').outputs[2]
    base = mix(n('ShaderNodeMapRange', {0: stain, 1: .35, 2: .75}).outputs[0], srgb('efe6d0'), srgb('cdb98f'))
    base = mix(M('MULTIPLY', inner, .85), base, srgb('28476a')); base = mix(M('MULTIPLY', crack, .7), base, srgb('6b563a'))
    gold = M('MULTIPLY', ray(M, a, 12, .05), band(M, r, .66, .86)); gold = M('MAXIMUM', gold, M('MULTIPLY', ray(M, a, 60, .10), band(M, r, .885, .93)))
    for at, w in ((.60, .008), (.875, .004), (.94, .004), (.30, .005)): gold = M('MAXIMUM', gold, ring(M, r, at, w))
    def leaves(count, lo, hi, fat, off=0.0):      # slim engraved leaves, pointed at both ends, with a cut vein
        t = M('DIVIDE', M('SUBTRACT', r, lo), hi - lo); w = M('MULTIPLY', M('POWER', M('MAXIMUM', M('SINE', M('MULTIPLY', t, math.pi)), 0), .8), fat)
        q = M('ABSOLUTE', M('SUBTRACT', M('FRACT', M('ADD', M('MULTIPLY', a, count), .5 + off)), .5)); return M('MULTIPLY', M('MULTIPLY', M('LESS_THAN', q, w), M('GREATER_THAN', q, .018)), band(M, r, lo, hi))
    for lf in (leaves(24, .34, .55, .20), leaves(24, .42, .57, .11, .5), leaves(12, .10, .285, .24)): gold = M('MAXIMUM', gold, lf)
    for at in (.325, .105): gold = M('MAXIMUM', gold, ring(M, r, at, .003))
    step = M('FLOOR', c['turn']); ease = n('ShaderNodeMapRange', {0: M('FRACT', c['turn']), 1: 0.0, 2: .22}, interpolation_type='SMOOTHSTEP').outputs[0]; beat = M('ADD', step, ease)
    def hand(turns, length, width, eye):           # a slim tapered hand with a pierced ring near the tip and a short round tail
        t = M('MULTIPLY', M('SUBTRACT', a, turns), TAU); al, si = M('MULTIPLY', r, M('COSINE', t)), M('MULTIPLY', r, M('SINE', t)); ac = M('ABSOLUTE', si)
        blade = M('MULTIPLY', M('LESS_THAN', ac, M('MULTIPLY', M('SUBTRACT', 1.12, M('DIVIDE', al, length)), width)), band(M, al, 0.0, length))
        def disc(at, rad): q = M('SUBTRACT', al, at); return M('LESS_THAN', M('SQRT', M('ADD', M('MULTIPLY', q, q), M('MULTIPLY', si, si))), rad)
        full = M('MAXIMUM', M('MAXIMUM', blade, disc(length * .74, eye)), M('MAXIMUM', disc(-.13, eye * .8), M('MULTIPLY', M('LESS_THAN', ac, width * .8), band(M, al, -.13, 0.0))))
        return M('MULTIPLY', full, M('SUBTRACT', 1, disc(length * .74, eye * .62)))
    hands = M('MAXIMUM', hand(M('DIVIDE', beat, 60), .86, .010, .034), hand(M('ADD', .83, M('DIVIDE', beat, 720)), .54, .015, .044)); hands = M('MAXIMUM', hands, M('LESS_THAN', r, .042))
    hub = M('LESS_THAN', r, .022); hands = M('MULTIPLY', hands, M('SUBTRACT', 1, hub)); gold = M('MAXIMUM', gold, hub)
    gold = M('MULTIPLY', gold, M('SUBTRACT', 1, hands))
    base = mix(M('MULTIPLY', band(M, r, .565, .60), .55), base, srgb('1c2733'))      # shade where the inner dial is sunk
    h = M('ADD', M('MULTIPLY', M('MULTIPLY', wave, inner), .35), M('ADD', M('MULTIPLY', gold, 1.0), M('SUBTRACT', M('MULTIPLY', hands, 2.4), M('MULTIPLY', crack, .5))))
    bump = n('ShaderNodeBump', {'Height': h, 'Strength': .5, 'Distance': .25})
    en = n('ShaderNodeBsdfPrincipled', {'Base Color': base, 'Roughness': .22, 'Coat Weight': .8, 'Coat Roughness': .04, 'Subsurface Weight': .12, 'Subsurface Scale': 1.2, 'Normal': bump})
    au = n('ShaderNodeBsdfPrincipled', {'Base Color': srgb('c79a4b'), 'Metallic': 1.0, 'Roughness': .24, 'Normal': bump}); bl = n('ShaderNodeBsdfPrincipled', {'Base Color': srgb('23406f'), 'Metallic': 1.0, 'Roughness': .2, 'Normal': bump})
    return n('ShaderNodeMixShader', {0: hands, 1: n('ShaderNodeMixShader', {0: gold, 1: en, 2: au}), 2: bl})

def crystal(n, c, tint=(1, 1, 1, 1), gloss=.02, strength=1.0):
    """Clear glass that keeps its reflection until the camera is nearly through."""
    M = c['M']; fr = M('MULTIPLY', n('ShaderNodeFresnel', {'IOR': 1.45}).outputs[0], M('MULTIPLY', n('ShaderNodeMapRange', {0: c['v'], 1: 0.0, 2: .12}).outputs[0], strength))
    return n('ShaderNodeMixShader', {0: fr, 1: n('ShaderNodeBsdfTransparent', {0: tint}), 2: n('ShaderNodeBsdfGlossy', {'Roughness': gloss})})

def oil(n, c):
    """Amber watch oil, lit from behind like a real drop: light gathers in a honey crescent low down, deep brown above, mirror-wet with a faint film."""
    M = c['M']; S = lambda x, lo, hi, p=0.0, q=1.0: n('ShaderNodeMapRange', {0: x, 1: lo, 2: hi, 3: p, 4: q}, interpolation_type='SMOOTHSTEP').outputs[0]
    mix = lambda f, p, q: n('ShaderNodeMix', {'Factor': f, 6: p, 7: q}, data_type='RGBA').outputs[2]
    sw = n('ShaderNodeTexNoise', {'Vector': c['pos'], 'Scale': 1.6 / R, 'Detail': 4, 'Distortion': 2.2}).outputs[0]
    low = M('ADD', c['y'], M('ADD', M('MULTIPLY', c['x'], .25), M('MULTIPLY', M('SUBTRACT', sw, .5), .35)))        # -1 bottom, 1 top, bent a little by swirls
    glow = M('MULTIPLY', S(low, .25, -.75), S(c['r'], 1.0, .86, .35, 1.0)); rim = S(c['r'], .80, .98)
    heart = M('MULTIPLY', S(low, -.35, -.80), S(c['r'], .97, .80))
    col = mix(M('MAXIMUM', glow, M('MULTIPLY', rim, .45)), srgb('2a1306'), srgb('a8601c')); col = mix(heart, col, srgb('cf8428'))
    return n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .03, 'IOR': 1.48, 'Coat Weight': 1.0, 'Coat Roughness': .01, 'Normal': n('ShaderNodeBump', {'Height': sw, 'Strength': .06, 'Distance': 2.0}),
             'Emission Color': col, 'Emission Strength': M('ADD', .12, M('ADD', M('MULTIPLY', glow, .40), M('MULTIPLY', heart, .22))),
             'Thin Film Thickness': n('ShaderNodeMapRange', {0: sw, 1: .3, 2: .7, 3: 180.0, 4: 520.0}).outputs[0], 'Thin Film IOR': 1.34})
def amber(n, c):
    """The same oil once light gets through: clear, with an amber rim."""
    col = n('ShaderNodeMix', {'Factor': c['M']('MULTIPLY', n('ShaderNodeMapRange', {0: c['r'], 1: .55, 2: 1.0}, interpolation_type='SMOOTHSTEP').outputs[0], n('ShaderNodeMapRange', {0: c['v'], 1: 0.0, 2: .25}).outputs[0]), 6: (1, 1, 1, 1), 7: srgb('b5722a')}, data_type='RGBA').outputs[2]
    return crystal(n, c, tint=col)

# ---------------------------------------------------------------- small node helpers for the surfaces below
def smooth(n, x, lo, hi, p=0.0, q=1.0): return n('ShaderNodeMapRange', {0: x, 1: lo, 2: hi, 3: p, 4: q}, interpolation_type='SMOOTHSTEP').outputs[0]
def mixc(n, f, p, q, how='MIX'): return n('ShaderNodeMix', {'Factor': f, 6: srgb(p) if isinstance(p, str) else p, 7: srgb(q) if isinstance(q, str) else q}, data_type='RGBA', blend_type=how).outputs[2]
def noise(n, c, scale, detail=5.0, rough=.55, warp=0.0, vec=None): return n('ShaderNodeTexNoise', {'Vector': c['pos'] if vec is None else vec, 'Scale': scale if vec is not None else scale / R, 'Detail': detail, 'Roughness': rough, 'Distortion': warp}).outputs[0]
def ramp(n, f, stops):
    q = n('ShaderNodeValToRGB', {0: f}); e = q.color_ramp.elements
    while len(e) < len(stops): e.new(.5)
    for el, (p, col) in zip(e, stops): el.position = p; el.color = srgb(col)
    return q.outputs[0]
def conformal(n, c): return c['M']('LOGARITHM', c['M']('DIVIDE', c['M']('MAXIMUM', c['r'], 1e-4), c['M']('ADD', 1, c['depth'])), math.e)      # log of the angle from the middle: spirals stay true on the ball

def nacre(n, c):
    """Pearl: layered cream nacre with a soft rose and green orient, a glow from inside and faint growth rings."""
    M = c['M']; lum = noise(n, c, 1.3, 4, .5, 1.2); fine = noise(n, c, 26, 4, .6)
    col = mixc(n, smooth(n, lum, .36, .64), 'e9dccb', 'dbc0b6'); col = mixc(n, M('MULTIPLY', smooth(n, c['r'], .50, 1.0), .7), col, 'b9c6bb')
    rings = M('SINE', M('ADD', M('MULTIPLY', c['r'], 95), M('MULTIPLY', lum, 22)))
    bump = n('ShaderNodeBump', {'Height': M('ADD', M('MULTIPLY', rings, .10), M('MULTIPLY', fine, .5)), 'Strength': .05, 'Distance': 1.0})
    return n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .24, 'Subsurface Weight': .45, 'Subsurface Radius': (1.0, .72, .55), 'Subsurface Scale': 5.0, 'Coat Weight': 1.0, 'Coat Roughness': .06, 'Coat IOR': 1.6, 'Normal': bump,
             'Thin Film Thickness': n('ShaderNodeMapRange', {0: M('ADD', lum, M('MULTIPLY', c['r'], .6)), 1: .3, 2: 1.2, 3: 260.0, 4: 470.0}).outputs[0], 'Thin Film IOR': 1.42})

def flame_heat(n, c, rise=2.1):
    M = c['M']; up = M('SUBTRACT', c['y'], M('MULTIPLY', c['t'], rise)); vec = n('ShaderNodeCombineXYZ', {0: M('MULTIPLY', c['x'], 2.1), 1: M('MULTIPLY', up, .85), 2: M('MULTIPLY', c['t'], .5)}).outputs[0]
    return noise(n, c, 1.5, 6, .58, 1.1, vec=vec)
FIRE = [(0.0, '2a0b03'), (.22, '8c2a08'), (.45, 'dc6a17'), (.68, 'f6ad45'), (.88, 'ffe0a0'), (1.0, 'fff3d6')]
def fire_power(M, heat): return M('ADD', .5, M('MULTIPLY', M('POWER', M('MAXIMUM', heat, 0.0), 1.6), 5.0))
def lit_only(n, col, strength):      # seen by the camera and in reflections, but it does not light the room: the lantern has its own light
    lp = n('ShaderNodeLightPath'); return n('ShaderNodeEmission', {0: col, 1: n('ShaderNodeMath', {0: strength, 1: n('ShaderNodeMath', {0: 1.0, 1: lp.outputs['Is Diffuse Ray']}, operation='SUBTRACT')}, operation='MULTIPLY')})
def rim_heat(M, q): return M('ADD', .44, M('MULTIPLY', M('SUBTRACT', q, .5), .55))
def fire(n, c):
    """Oil flame: white-gold low in the middle, orange tongues streaming up, dark sooty edges, a breath of blue at the wick."""
    M = c['M']; q = flame_heat(n, c); yy = M('ADD', c['y'], .30); core = M('SUBTRACT', 1.12, M('SQRT', M('ADD', M('MULTIPLY', M('MULTIPLY', c['x'], c['x']), 1.35), M('MULTIPLY', M('MULTIPLY', yy, yy), .55))))
    heat = M('ADD', core, M('MULTIPLY', M('SUBTRACT', q, .5), 1.5)); rim = smooth(n, c['r'], .70, .985); heat = M('ADD', M('MULTIPLY', M('MAXIMUM', heat, .24), M('SUBTRACT', 1, rim)), M('MULTIPLY', rim, rim_heat(M, q))); col = ramp(n, heat, FIRE)
    blue = M('MULTIPLY', smooth(n, c['y'], -.62, -.95), smooth(n, c['r'], 1.0, .7, .3, 1.0)); col = mixc(n, M('MULTIPLY', blue, .55), col, '3a5f9a')
    return lit_only(n, col, fire_power(M, heat))
def plume(n, c):
    """The flame's tip and its soft halo, on a card around the ball."""
    M = c['M']; q = flame_heat(n, c, 2.6); lift = M('MAXIMUM', M('ADD', c['y'], .25), 0.0); reach = M('ADD', M('MULTIPLY', smooth(n, q, .26, .82), M('ADD', .12, M('MULTIPLY', M('POWER', lift, 1.4), .62))), .03)
    narrow = M('MULTIPLY', M('MULTIPLY', M('ABSOLUTE', c['x']), lift), .34); edge = M('SUBTRACT', M('ADD', 1.0, reach), M('ADD', c['r'], narrow)); a = smooth(n, edge, 0.0, .24)
    out = smooth(n, c['r'], 1.0, 1.30); heat = M('ADD', M('MULTIPLY', rim_heat(M, q), M('SUBTRACT', 1, M('MULTIPLY', out, .45))), M('MULTIPLY', M('MULTIPLY', a, M('MAXIMUM', edge, 0.0)), .9)); wisp = M('MULTIPLY', M('POWER', M('SUBTRACT', 1, smooth(n, c['r'], .98, M('ADD', 1.08, M('MULTIPLY', q, .34)))), 1.4), .96)
    glow = M('MULTIPLY', M('POWER', smooth(n, c['r'], 1.78, .95), 2.2), .26); alpha = M('MULTIPLY', M('MULTIPLY', M('MAXIMUM', M('MAXIMUM', a, wisp), glow), c['v']), M('GREATER_THAN', c['r'], 1.004))      # nothing inside the next world's sky: there the card would show as a thin bright line
    return n('ShaderNodeMixShader', {0: alpha, 1: n('ShaderNodeBsdfTransparent'), 2: lit_only(n, ramp(n, heat, FIRE), fire_power(M, heat))})
def flame_geo(name, x, y, z):
    ob = ball(name, 192); me = ob.data; V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); F = [list(p.vertices) for p in me.polygons]
    q = [a * x * R * 1.8 + b * y * R * 1.8 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; nv = len(V); me2 = bpy.data.meshes.new(name); me2.from_pydata(np.r_[V, q].tolist(), [], F + [[nv, nv + 1, nv + 2, nv + 3]])
    mi = np.zeros(len(F) + 1, np.int32); mi[-1] = 1; me2.polygons.foreach_set('material_index', mi); me2.shade_smooth(); return bpy.data.objects.new(name, me2)
def heat_haze(n, c): return crystal(n, c, tint=mixc(n, M_(c, 'MULTIPLY', smooth(n, c['r'], .35, 1.0), smooth(n, c['v'], 0.0, .5)), (1, 1, 1, 1), 'ffb35a'), strength=.4)
def M_(c, op, a, b): return c['M'](op, a, b)

def zellige(n, c):
    """A glazed dome tile: one sixteen-fold star rosette made of nested star polygons, bone strapwork between hand-cut colors."""
    M = c['M']
    rho = M('DIVIDE', M('ARCCOSINE', M('MINIMUM', M('MAXIMUM', M('DIVIDE', c['depth'], 1.01), -1), 1)), math.pi / 2); N = 16; t = M('MULTIPLY', M('ABSOLUTE', M('SUBTRACT', M('FRACT', M('ADD', M('MULTIPLY', c['a'], N), .5)), .5)), TAU / N)
    strap, idx = None, None
    for R0, k, m in [(R0, k, m) for R0, k, ms in ((1.42, 6, 2), (1.00, 6, 3), (.62, 6, 2), (.36, 6, 3), (.17, 5, 1)) for m in range(ms)]:
        be = math.pi * k / N - TAU * m / N; d0 = R0 * math.cos(math.pi * k / N); e = M('SUBTRACT', M('MULTIPLY', rho, M('COSINE', M('SUBTRACT', t, be))), d0); w = .0085 * (.45 + R0)
        ln = smooth(n, M('ABSOLUTE', e), w, w * .62); st = M('GREATER_THAN', e, 0.0); strap = ln if strap is None else M('MAXIMUM', strap, ln); idx = st if idx is None else M('ADD', idx, st)
    q = n('ShaderNodeValToRGB', {0: M('DIVIDE', M('ADD', M('MODULO', idx, 9.0), .5), 9.0)}); q.color_ramp.interpolation = 'CONSTANT'; e = q.color_ramp.elements; pal = ['c08a3a', '1d3a6e', 'd9ccae', '2e7a80', '8d4426', '16284f', '3f8d8a', 'd2c3a2', '1d3a6e']
    while len(e) < 9: e.new(.5)
    for i, el in enumerate(e): el.position = i / 9; el.color = srgb(pal[i])
    pool = noise(n, c, 3.2, 5, .6); spots = noise(n, c, 22, 3); col = mixc(n, smooth(n, pool, .35, .72, 0, .45), q.outputs[0], '10182c'); col = mixc(n, smooth(n, spots, .62, .74, 0, .35), col, 'cabf9f')
    crack = n('ShaderNodeTexVoronoi', {'Vector': c['pos'], 'Scale': 16 / R}, feature='DISTANCE_TO_EDGE').outputs[0]; crack = M('MULTIPLY', M('LESS_THAN', crack, .010), M('GREATER_THAN', pool, .47)); col = mixc(n, M('MULTIPLY', crack, .5), col, '2b2118')
    col = mixc(n, strap, col, mixc(n, smooth(n, spots, .4, .7), 'dccfae', 'b79c6a')); h = M('ADD', M('MULTIPLY', strap, 1.0), M('SUBTRACT', M('MULTIPLY', pool, .5), M('MULTIPLY', crack, .3)))
    bump = n('ShaderNodeBump', {'Height': h, 'Strength': .45, 'Distance': .30}); return n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': M('ADD', .16, M('MULTIPLY', strap, .22)), 'Coat Weight': M('SUBTRACT', 1.0, M('MULTIPLY', strap, .7)), 'Coat Roughness': .03, 'Normal': bump})

def florets(n, c):
    """A flower's heart: florets on two crossing families of 21 and 34 spirals, green and shut in the middle, open and dusted with pollen at the edge."""
    M = c['M']; th = M('MULTIPLY', c['a'], TAU); L = conformal(n, c); u = M('DIVIDE', M('ADD', M('MULTIPLY', th, 21), M('MULTIPLY', L, 34)), TAU); w = M('DIVIDE', M('SUBTRACT', M('MULTIPLY', th, 34), M('MULTIPLY', L, 21)), TAU)
    fu, fw = M('SUBTRACT', M('FRACT', u), .5), M('SUBTRACT', M('FRACT', w), .5); d = M('SQRT', M('ADD', M('MULTIPLY', fu, fu), M('MULTIPLY', fw, fw))); ang = M('ARCTAN2', fw, fu); openn = smooth(n, c['r'], .30, .72); soft = noise(n, c, 2.2, 5, .6); dust = noise(n, c, 60, 3, .7)
    star = M('ADD', d, M('MULTIPLY', M('COSINE', M('MULTIPLY', ang, 5)), M('MULTIPLY', openn, .055))); cup = smooth(n, star, .62, .38); throat = M('MULTIPLY', smooth(n, d, .17, .06), openn); tip = M('MULTIPLY', M('MULTIPLY', smooth(n, M('ABSOLUTE', M('SUBTRACT', d, .20)), .07, .02), openn), M('GREATER_THAN', M('COSINE', M('MULTIPLY', ang, 5)), .1))
    body = mixc(n, openn, mixc(n, soft, '6f7d2e', 'a39a3c'), mixc(n, soft, 'e0a42e', 'c8741c')); col = mixc(n, cup, '4a3312', body); col = mixc(n, M('MULTIPLY', throat, .85), col, '3a1c0c'); pol = M('MAXIMUM', tip, M('MULTIPLY', smooth(n, dust, .56, .68), M('MULTIPLY', cup, .7)))
    col = mixc(n, pol, col, 'f0c75a'); h = M('ADD', M('SUBTRACT', cup, M('MULTIPLY', throat, .8)), M('ADD', M('MULTIPLY', tip, .5), M('MULTIPLY', dust, .12))); bump = n('ShaderNodeBump', {'Height': h, 'Strength': .9, 'Distance': 1.3})
    return n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': .62, 'Subsurface Weight': .25, 'Subsurface Radius': (1.0, .6, .25), 'Subsurface Scale': 1.2, 'Normal': bump})

def eye_geo(name, x, y, z, sub=5, fine=7):
    """A compound eye: thousands of raised hexagonal lenses (the cells round the points of a fine icosphere), only on the side that shows."""
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0); bm.verts.ensure_lookup_table(); P = np.array([q.co[:] for q in bm.verts]); T = np.array([[q.index for q in f.verts] for f in bm.faces]); bm.free()
    T = T[(P[T].mean(1) @ z) > -.35]; ij = [(i, j) for i in range(fine + 1) for j in range(fine + 1 - i)]; B = np.array([[i, j, fine - i - j] for i, j in ij]) / fine; at = {q: k for k, q in enumerate(ij)}
    tri = [[at[i, j], at[i + 1, j], at[i, j + 1]] for i in range(fine) for j in range(fine - i)] + [[at[i + 1, j], at[i + 1, j + 1], at[i, j + 1]] for i in range(fine) for j in range(fine - 1 - i)]
    C = P[T]; V = np.einsum('bk,tkc->tbc', B, C); V /= np.linalg.norm(V, axis=-1, keepdims=True); D = np.linalg.norm(V[:, :, None] - C[:, None], axis=-1); o = np.sort(D, -1); near = D.argmin(-1); pitch = np.median(np.linalg.norm(C[:, 0] - C[:, 1], axis=-1))
    edge = np.clip((o[..., 1] - o[..., 0]) / pitch, 0, 1); lens = np.sqrt(np.clip(1 - (o[..., 0] / (pitch * .60)) ** 2, 0, 1)); cell = np.take_along_axis(T, near, 1)
    rnd = np.random.default_rng(7).random(len(P))[cell]; V = V * (R * (1.0 + .0075 * lens))[..., None]; nb = len(B); F = (np.array(tri)[None] + np.arange(len(T))[:, None, None] * nb).reshape(-1, 3)
    cr = np.einsum('ij,ij->i', np.cross(V.reshape(-1, 3)[F[:, 1]] - V.reshape(-1, 3)[F[:, 0]], V.reshape(-1, 3)[F[:, 2]] - V.reshape(-1, 3)[F[:, 0]]), V.reshape(-1, 3)[F[:, 0]]); F[cr < 0] = F[cr < 0][:, ::-1]
    me = bpy.data.meshes.new(name); me.from_pydata(V.reshape(-1, 3), [], F); me.shade_smooth()
    for an, q in (('edge', edge), ('rnd', rnd)): me.attributes.new(an, 'FLOAT', 'POINT').data.foreach_set('value', q.ravel().astype(np.float32))
    return bpy.data.objects.new(name, me)
def facets(n, c):
    M = c['M']; e = n('ShaderNodeAttribute', attribute_name='edge').outputs['Fac']; rn = n('ShaderNodeAttribute', attribute_name='rnd').outputs['Fac']; big = noise(n, c, 1.1, 3, .5, .8)
    col = mixc(n, smooth(n, big, .35, .68), '1b120c', '3d2413'); col = mixc(n, M('MULTIPLY', rn, .30), col, '5a3a1c'); col = mixc(n, smooth(n, c['r'], .34, .12), col, '070504'); col = mixc(n, smooth(n, e, .16, .02), col, '0c0806')      # dark spot that follows the viewer, as in a real bee
    return n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': M('ADD', .20, M('MULTIPLY', rn, .10)), 'Specular IOR Level': .7, 'Coat Weight': .9, 'Coat Roughness': .07, 'Coat Tint': srgb('f0dcc0'), 'Thin Film Thickness': M('ADD', 210.0, M('MULTIPLY', big, 160.0)), 'Thin Film IOR': 1.25})

def canyon_planet(n, c):
    """World 1 from space: sandstone cut by one spiral canyon with its teal river, dry deltas, thin cloud and a pale rim of air."""
    M = c['M']; warp = noise(n, c, 2.4, 7, .6); w2 = noise(n, c, 8, 8, .62); L = conformal(n, c); ph = M('ADD', M('ADD', c['a'], M('MULTIPLY', L, 1.18)), M('ADD', M('MULTIPLY', M('SUBTRACT', warp, .5), 1.15), M('MULTIPLY', M('SUBTRACT', w2, .5), .22))); f = M('FRACT', ph); bank = M('ABSOLUTE', M('SUBTRACT', f, .5))
    wall = smooth(n, bank, .17, .06); river = smooth(n, M('ADD', bank, M('MULTIPLY', M('SUBTRACT', w2, .5), .06)), .042, .028); side = smooth(n, M('ABSOLUTE', M('SUBTRACT', noise(n, c, 5.5, 9, .66, .6), .5)), .022, .006); side = M('MULTIPLY', side, smooth(n, bank, .44, .12))
    strata = M('FRACT', M('ADD', M('MULTIPLY', bank, 17), M('MULTIPLY', w2, 1.6))); land = ramp(n, M('ADD', M('MULTIPLY', warp, .75), M('MULTIPLY', w2, .35)), [(.25, '6d4229'), (.42, 'a46d45'), (.55, 'c79a68'), (.68, 'dcbd8e'), (.85, 'b98357')])
    col = mixc(n, M('MULTIPLY', wall, .8), land, mixc(n, strata, '7c4327', 'b9784b')); green = M('MULTIPLY', smooth(n, bank, .12, .045), smooth(n, w2, .40, .58)); col = mixc(n, M('MULTIPLY', green, .75), col, '5c6a3a'); water = M('MAXIMUM', river, M('MULTIPLY', side, .8)); col = mixc(n, water, col, '1d7f84')
    cv = n('ShaderNodeVectorMath', {0: c['pos'], 1: n('ShaderNodeCombineXYZ', {0: M('MULTIPLY', c['t'], .05), 1: M('MULTIPLY', c['t'], .03), 2: 0.0}).outputs[0]}, operation='ADD').outputs[0]
    cl = noise(n, c, 3.0 / R, 9, .64, 1.5, vec=cv); cl = M('MULTIPLY', smooth(n, cl, .50, .68), .9); col = mixc(n, cl, col, 'f2eee6'); air = M('POWER', c['r'], 7.0); col = mixc(n, M('MULTIPLY', air, .6), col, 'a9c4cf')
    h = M('SUBTRACT', M('ADD', M('MULTIPLY', w2, .55), M('MULTIPLY', strata, M('MULTIPLY', wall, .22))), M('MULTIPLY', wall, .9)); h = M('MULTIPLY', h, M('SUBTRACT', 1, cl)); bump = n('ShaderNodeBump', {'Height': h, 'Strength': .75, 'Distance': .9})
    return n('ShaderNodeBsdfPrincipled', {'Base Color': col, 'Roughness': M('SUBTRACT', .85, M('MULTIPLY', M('MULTIPLY', water, M('SUBTRACT', 1, cl)), .6)), 'Specular IOR Level': .35, 'Normal': bump})
def air(n, c): return crystal(n, c, tint=mixc(n, M_(c, 'MULTIPLY', smooth(n, c['r'], .6, 1.0), smooth(n, c['v'], 0.0, .3)), (1, 1, 1, 1), 'b9d3dd'), strength=.35)

GLOBE = {0: dial(0, canyon_planet, air, 'planet'), 1: dial(1, enamel, crystal, 'clock'), 2: dial(2, oil, amber, 'oil'), 3: dial(3, nacre, crystal, 'pearl'),
         4: dial(4, fire, heat_haze, 'flame', geo=flame_geo, fade=(.012, .10), tail=plume), 5: dial(5, zellige, crystal, 'tile'), 6: dial(6, florets, crystal, 'flower'), 7: dial(7, facets, crystal, 'eye', geo=eye_geo, cells=.8)}
