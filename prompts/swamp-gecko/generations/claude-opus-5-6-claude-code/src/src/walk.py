"""One stride, 24 frames at 30 fps, walking on the spot. Feet travel straight back at a constant speed while planted."""
FRAMES = 24; DUTY = .64
GAIT = {('H', 'L'): .0, ('F', 'L'): .34, ('H', 'R'): .5, ('F', 'R'): .84}          # touchdown times, share of the stride
REACH = {'F': .070, 'H': .070}                                                    # half of the planted travel, metres
LIFT = {'F': .040, 'H': .034}; SHIFT = {'F': -.004, 'H': .006}
SPEED = 2 * REACH['F'] / (DUTY * FRAMES / 30)                                     # ground speed the feet match, m/s
def make_walk(rig, LEGS):
    P = rig.pose.bones; act = bpy.data.actions.new('Walk'); rig.animation_data_create(); rig.animation_data.action = act
    rad = math.radians; tau = 2 * math.pi; c = lambda t, ph=0, k=1: math.cos(tau * k * (t - ph)); ss = lambda x: max(0, min(1, x)) ** 2 * (3 - 2 * max(0, min(1, x)))
    REST = {b.name: b.matrix_local.copy() for b in rig.data.bones}
    def world_rot(n, rx=0, ry=0, rz=0):
        """rotation given about the character's own x (pitch), y (roll), z (yaw) axes, turned into the bone's local axes"""
        R = REST[n].to_3x3(); return (R.inverted() @ Euler((rad(rx), rad(ry), rad(rz)), 'XYZ').to_matrix() @ R).to_euler('XYZ')
    def world_loc(n, v): return REST[n].to_3x3().inverted() @ Vector(v)
    def body(n, t, rot=(0, 0, 0), loc=None, scale=None):
        f = t * FRAMES; P[n].rotation_euler = world_rot(n, *rot); P[n].keyframe_insert('rotation_euler', frame=f)
        if loc is not None: P[n].location = world_loc(n, loc); P[n].keyframe_insert('location', frame=f)
        if scale is not None: P[n].scale = scale; P[n].keyframe_insert('scale', frame=f)
    for i in range(0, FRAMES + 1, 2):
        t = i / FRAMES; bob = c(t, .10, 2); LHm, LFm = .32, .66                    # mid stance of the left hind and left front leg
        hy, cy = -8.5 * c(t, 0), -8.0 * c(t, .34)                                  # hips and chest turn against each other: the lizard S
        body('hips', t, (1.5 * bob, 7.0 * c(t, LHm + .04), hy), (.015 * c(t, LHm + .06), 0, -.0068 * bob + .003))
        body('spine', t, (0, -1.5 * c(t, LHm), (cy - hy) * .45)); body('chest', t, (-1.4 * c(t, .02, 2), 3.0 * c(t, LFm) - 5.0 * c(t, LHm), (cy - hy) * .55))
        body('neck', t, (1.6 * c(t, .16, 2), 0, -cy * .45)); body('head', t, (3.4 * c(t, .22, 2) - 1.0, 5.5 * c(t, LFm + .10), -cy * .40), (0, 0, .002 * c(t, .2, 2)))
        body('belly', t, (3.0 * c(t, .30, 2), 5.0 * c(t, LHm + .20), 0), (.005 * c(t, LHm + .22), 0, .0050 * c(t, .28, 2)), (1 + .02 * c(t, .28, 2), 1 - .035 * c(t, .28, 2), 1 + .02 * c(t, .28, 2)))
        for k in range(7):                                                         # a fat tail: heavy at the root, a lazy wave to the tip
            a = (3.5, 5.0, 6.5, 7.5, 9.0, 11.0, 13.0)[k]; lag = .10 + .085 * k
            body(f'tail_{k+1}', t, ((.9 + .35 * k) * c(t, .22 + .05 * k, 2) + (2.0 if k == 0 else 0), 0, -hy * .55 * (k == 0) + a * c(t, lag)))
        jaw = 6.2 + 1.8 * c(t, .30, 2); body('jaw', t, (jaw, 0, 1.2 * c(t, .1)))
        # the tongue lolls over the lower lip on his left and flops with each step
        fl = c(t, .42, 2); body('tongue_1', t, (-3.5, 0, 6), (.017, -.052, .0135)); body('tongue_2', t, (2.5 + 1.5 * fl, 0, 4), (.004, -.030, .0025)); body('tongue_3', t, (25 + 7 * fl, 0, 4 + 3 * c(t, .2)), (0, -.030, .002))
        for x, m in (('L', 1), ('R', -1)):
            body(f'eye.{x}', t, (-1.2 * c(t, .22, 2), 0, cy * -.10)); P[f'lid_up.{x}'].rotation_euler = (rad(2.5 + 3.0 * c(t, .18, 2)), 0, 0); P[f'lid_lo.{x}'].rotation_euler = (rad(1.5 * c(t, .18, 2)), 0, 0)
            for n in ('lid_up', 'lid_lo'): P[f'{n}.{x}'].keyframe_insert('rotation_euler', frame=i)
            td = GAIT[('F', x)]; body(f'shoulder.{x}', t, (0, 0, m * -4.0 * c(t, td)), (0, 0, .004 * c(t, td - .16)))
    # feet: every frame, because planting has to be exact
    for k, x, a, b, cn, toe, par in LEGS:
        m = 1 if x == 'L' else -1; n = f'ctrl_{cn}.{x}'; tn = f'{toe}.{x}'; R0 = REST[n]; ank = R0.translation; piv = REST[tn].translation.copy()      # the knuckle: heel rolls up round it while the toes stay flat
        prev = None
        for i in range(FRAMES + 1):
            u = (i / FRAMES - GAIT[(k, x)]) % 1.0; L = REACH[k]; heel = 0; tip = 0; z = 0; out = 0; yaw = 0
            if u < DUTY:
                y = -L + 2 * L * u / DUTY; q = u / DUTY; heel = 34 * ss((q - .70) / .30) ** 1.3; tip = -heel - 12 * (1 - ss(q / .10))          # toes slap down, then peel
            else:
                q = (u - DUTY) / (1 - DUTY); v0 = 2 * L / DUTY * (1 - DUTY)               # Hermite: leaves and lands at ground speed
                h00, h10, h01, h11 = 2*q**3 - 3*q*q + 1, q**3 - 2*q*q + q, -2*q**3 + 3*q*q, q**3 - q*q; y = h00 * L + h10 * v0 + h01 * -L + h11 * v0
                z = LIFT[k] * math.sin(math.pi * q ** .85) ** 1.15; heel = 34 * (1 - ss(q / .55)) - 9 * math.sin(math.pi * q) * ss((q - .4) / .4); tip = -34 * (1 - ss(q / .65)) + 16 * math.sin(math.pi * q) - 12 * ss((q - .6) / .4)
                out = .016 * math.sin(math.pi * q); yaw = 9 * math.sin(math.pi * q)
            Rp = Matrix.Rotation(rad(heel), 3, 'X'); Ry = Matrix.Rotation(rad(yaw * m), 3, 'Z')
            pos = piv + Ry @ Rp @ (ank - piv) + Vector((out * m, y + SHIFT[k], z)); M = Matrix.Translation(pos) @ (Ry @ Rp @ R0.to_3x3()).to_4x4()
            L_ = R0.inverted() @ M; P[n].location = L_.translation; ql = L_.to_quaternion()
            if prev and prev.dot(ql) < 0: ql.negate()
            prev = ql.copy(); P[n].rotation_quaternion = ql; P[n].keyframe_insert('location', frame=i); P[n].keyframe_insert('rotation_quaternion', frame=i)
            P[tn].rotation_euler = world_rot(tn, tip, 0, 0); P[tn].keyframe_insert('rotation_euler', frame=i)
    cb = act.layers[0].strips[0].channelbags[0]
    for fc in cb.fcurves:
        bone = fc.data_path.split('"')[1]; dense = bone.startswith(('ctrl_', 'fingers', 'toes')); ks = fc.keyframe_points
        ks[-1].co.y = ks[0].co.y
        for kp in ks: kp.interpolation = 'LINEAR' if dense else 'BEZIER'; kp.handle_left_type = kp.handle_right_type = 'AUTO'
        fc.modifiers.new('CYCLES'); fc.update()
    act.use_frame_range = True; act.frame_start, act.frame_end = 0, FRAMES; act.use_cyclic = True
    print('WALK speed %.3f m/s, %d frames, %d curves' % (SPEED, FRAMES, len(cb.fcurves)))
