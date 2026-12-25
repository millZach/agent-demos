"""materials of the carousel world"""
from tl import *
VIO = (.50, .10, 1.0)
def wear(n, ob, scale, lo=.60, hi=.66):
    a = n("TexNoise", None, Vector=ob, Scale=scale, Detail=8, Roughness=.68).outputs[0]; return n.ramp(a, [(lo, 0.0), (hi, 1.0)])
def carved(name="carved paint"):
    """old varnished paint on carved wood: colour from the mesh, gold leaf and glass stones by the 4th value"""
    n = N(name); at = n("Attribute", dict(attribute_name="paint")); kd = at.outputs["Alpha"]; ob = n("TexCoord").outputs["Object"]
    gold = n.math("SUBTRACT", 1.0, n.math("MULTIPLY", n.math("ABSOLUTE", n.math("SUBTRACT", kd, 1.0)), 1.6), True); gemm = n.math("GREATER_THAN", kd, 1.6)
    chip = wear(n, ob, 5.5, .655, .672); grime = n("TexNoise", None, Vector=ob, Scale=2.2, Detail=6, Roughness=.7).outputs[0]; fine = n("TexNoise", None, Vector=ob, Scale=30, Detail=4).outputs[0]
    crack = n("TexVoronoi", dict(feature="DISTANCE_TO_EDGE"), Vector=ob, Scale=26).outputs[0]; crack = n.ramp(crack, [(.0, 0.0), (.035, 1.0)])
    c = n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), i0=1.0, i6=at.outputs["Color"], i7=n.ramp(grime, [(.3, (.50, .42, .36)), (.62, (1, 1, 1))])).outputs[2]
    c = n("Mix", dict(data_type="RGBA", blend_type="MULTIPLY"), i0=.35, i6=c, i7=n.ramp(crack, [(0, .1), (1, 1.0)])).outputs[2]
    c = n("Mix", dict(data_type="RGBA"), i0=n.math("MULTIPLY", chip, n.math("SUBTRACT", 1.0, gemm)), i6=c, i7=n.ramp(fine, [(.35, (.16, .085, .04)), (.65, (.34, .20, .10))])).outputs[2]
    met = n.math("MULTIPLY", gold, n.math("SUBTRACT", 1.0, chip)); ro = n.math("ADD", n.math("MULTIPLY", fine, .30), n.math("ADD", n.math("MULTIPLY", chip, .35), n.math("MULTIPLY", met, -.02))); ro = n.math("MULTIPLY", n.math("ADD", ro, .14), n.math("SUBTRACT", 1.0, n.math("MULTIPLY", gemm, .8)))
    b = n("Bump", None, Height=n.math("ADD", n.math("MULTIPLY", chip, -.6), n.math("ADD", n.math("MULTIPLY", crack, .25), n.math("MULTIPLY", fine, .25))), Strength=.35, Distance=.0006).outputs[0]
    return n.out(n("BsdfPrincipled", None, Base_Color=c, Metallic=met, Roughness=ro, Normal=b, Coat_Weight=n.math("SUBTRACT", .55, n.math("MULTIPLY", chip, .55)), Coat_Roughness=.12))
