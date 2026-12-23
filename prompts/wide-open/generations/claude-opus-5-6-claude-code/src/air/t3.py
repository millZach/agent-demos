import sys, time
sys.path[:0] = ["/root/work/wideopen/src", "/root/work/wideopen", "/root/work/wideopen/air"]
import bpy, look, eyes, stand, blue, clock
look.empty(); S=stand.build(3.6); look.setup((960,540),40); cam=look.camera()
def inf(o,**k):
    a=dict(flow=(0,1,0),size=.012,motif=.42,relief=1.0,hold=0,most=1,where="world",reach=1.0); a.update(k)
    for s in o.material_slots: blue.infect_material(s.material,**a)
inf(S["floor"],size=.014); inf(S["posts"][0],flow=(0,0,1),size=.014,motif=.3); inf(S["mats"][0],size=.008,motif=.22); inf(S["cloth"][0],flow=(0,0,1),size=.006,motif=.16); inf(S["hands"],size=.0032,motif=.05); inf(S["roof"],flow=(0,.8,-.6),size=.03,motif=.8)
for t in [float(x) for x in look.args()]:
    b=clock.beats(t); fl=.10*(t-7)+0
    for g in blue.keyed():
        for k,v in dict(time=t,amount=1,rich=clock.smooth(9,14,t)*.6+clock.smooth(14,28,t)*.4,flow=fl,beat=b,pulse=clock.pulse(t)).items():
            if k in g.nodes: g.nodes[k].outputs[0].default_value=v
    look.aim(cam,eyes.eye(t)); look.shoot(f"look/air/b{t:05.2f}.jpg")
