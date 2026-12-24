"""The stars far behind everything, from the first look past the hull until the clouds have closed. A layer of its own, always the lowest one. They are endlessly far away: they turn with the camera and never shrink."""
from world import *
import numpy as np, path, stage
PLACE = "sky"; SPP = 64; EXPOSURE = 0.; KEEP = True
def build(st, **kw):
    rng = np.random.default_rng(11); n = 26000; d = rng.standard_normal((n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]; m = np.minimum(rng.pareto(1.05, n) * .012 + .012, 3.2)      # brightness as in a real sky: a few bright ones, many at the limit
    keep = d[:, 1] > -.2; d, m = d[keep], m[keep]; n = len(d); T = np.clip(rng.normal(0, 1, n), -1.6, 1.6)[:, None]; col = np.where(T > 0, 1 + T * np.array([[.10, -.02, -.16]]), 1 - T * np.array([[-.12, -.04, .10]]))
    px = 36 / 35 / st.size[0]; r = px * (.50 + .30 * np.clip(m, 0, 3) ** .5); gain = m[:, None] * col * 1.15                 # radius in pixels, so that a star never falls between two of them
    pc = bpy.data.pointclouds.new("stars"); pc.resize(n); pc.attributes["position"].data.foreach_set("vector", d.astype(np.float32).ravel()); (pc.attributes.get("radius") or pc.attributes.new("radius", "FLOAT", "POINT")).data.foreach_set("value", r.astype(np.float32)); pc.attributes.new("col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.c_[gain, np.ones(n)].astype(np.float32).ravel())
    m_, g = material("stars"); a = g.add("ShaderNodeAttribute", attribute_name="col"); g.out(g.shader("ShaderNodeEmission", Color=a.outputs["Color"], Strength=st.value(g.t, lambda t: stage.smooth(t, 27., 28.) * (1 - stage.smooth(t, 40., 43.))))); m_.cycles.emission_sampling = "NONE"; pc.materials.append(m_); st.scene.collection.objects.link(bpy.data.objects.new("stars", pc))
    c = st.cam; c.animation_data_clear(); c.data.animation_data_clear(); c.location = (0, 0, 0); c.data.clip_start, c.data.clip_end = .01, 10.; c.data.lens = 35.; c.data.dof.use_dof = False; last = None
    for f in st.grid:
        q = stage.camera_matrix("star", f / st.fps).to_quaternion()
        if last and q.dot(last) < 0: q.negate()
        last = q; c.rotation_quaternion = q; c.keyframe_insert("rotation_quaternion", frame=f); c.data.lens = path.lens(f / st.fps); c.data.keyframe_insert("lens", frame=f)
