"""Sky at blue hour after rain: deep blue above, pale warm strip at the end of the avenues, torn clouds with light from below."""
import math

import bpy

from city.nodes import G, S


SKY_T = 0.0                      # the clouds stand still for the eight seconds (8 mm a second on their layer: nobody sees it, and every job must have the same sky)


def build(sc, t, gain=1.8):
    w = bpy.data.worlds.new("SKY")
    sc.world = w
    w.use_nodes = True
    g = G(w.node_tree)
    v = S(g, g.n("ShaderNodeTexCoord").outputs["Generated"])
    z = v.z.max(0.0)
    # where the sun went down: behind the end of the right avenue
    a = math.radians(24)
    toward = (v.x * math.sin(a) + v.y * math.cos(a)).ss(-.2, 1.0)
    cold = g.ramp(z, [(0, (.085, .092, .118)), (.05, (.078, .094, .135)), (.16, (.050, .076, .130)), (.38, (.027, .048, .098)), (.7, (.014, .028, .066)), (1, (.010, .021, .054))])
    warm = g.ramp(z, [(0, (.215, .132, .090)), (.035, (.180, .124, .098)), (.09, (.125, .112, .118)), (.18, (.062, .084, .130)), (.4, (.029, .050, .100)), (1, (.010, .021, .054))])
    c = g.mix(cold, warm, toward)
    # both avenues end in a strip of light: the city's own glow in the wet air, low down
    for deg, k in ((14, 1.0), (-15, .75)):
        a = math.radians(deg)
        w_ = (v.x * math.sin(a) + v.y * math.cos(a)).ss(.90, 1.0) * (z / -.15).exp() * k
        c = c + g.rgb((.170, .084, .046)) * w_
    # clouds on a flat layer above, so that they get smaller towards the horizon
    h = z + .11
    q = g.vec(v.x / h, v.y / h, 0.0) + (SKY_T * .0016, 0.0, 0.0)
    wr = g.noise(q, 1.1, 3, .5, color=True)
    q2 = q * (1.0, 1.55, 1.0) + (wr - (.5, .5, .5)) * .75
    d = g.noise(q2, .62, 9, .60)
    d2 = g.noise(q2 + (.07, .14, 0.0), .62, 6, .60)                            # the same cloud, a step towards the light
    cov = g.noise(q, .23, 3, .5)
    den = (d + (cov - .5) * .9).ss(.43, .60)
    edge = ((d - d2) * 5.0 + .5).sat()
    low = z.map(0, .35, 1.0, .25)
    lit = g.mix((.052, .058, .082), g.mix((.125, .102, .100), (.300, .165, .110), (toward * low).map(0, 1, .12, 1.0)), edge)
    core = g.mix(lit, (.024, .030, .048), den.ss(.45, 1.0) * .75)
    c = g.mix(c, core, den * z.ss(.015, .10) * .95)
    b = g.n("ShaderNodeBackground")
    g.put(b.inputs[0], c)
    g.put(b.inputs[1], g.mix(gain * 2.3, gain, g.camera.max(S(g, g.path.outputs["Is Glossy Ray"]))))     # the camera exposes for the signs; the sky still fills the shadows
    o = g.n("ShaderNodeOutputWorld")
    g.links.new(b.outputs[0], o.inputs[0])
    w.cycles.sampling_method = "MANUAL"
    w.cycles.sample_map_resolution = 512
