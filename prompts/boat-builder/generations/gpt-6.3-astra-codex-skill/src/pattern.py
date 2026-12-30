from model import *
import skein
import importlib.util
def skeleton():
    bone('Root',(0,604,784),(0,604,743))
    bone('Pelvis',(0,602,361),(0,602,292),'Root')
    bone('Spine',(0,602,292),(0,606,216),'Pelvis')
    bone('Chest',(0,606,216),(0,608,135),'Spine')
    bone('Neck',(0,608,135),(0,604,86),'Chest')
    bone('Head',(0,604,86),(0,604,25),'Neck')
    for s in 'LR':
        sg=orient(s)
        def chain(parent,labels,coords):
            for name,P,Q in zip(labels,coords,coords[1:]):
                bone(name+'.'+s, a(P)*[sg,1,1],a(Q)*[sg,1,1],parent);parent=name+'.'+s
        chain('Chest',['Clavicle','UpperArm','Forearm','Hand'],[(13,607,146),(66,610,162),(104,611,250),(162,585,355),(179,575,399)])
        chain('Pelvis',['Thigh','Shin','Foot','Toe'],[(43,602,359),(57,592,548),(76,615,730),(88,557,768),(94,519,770)])
        bone('Apron.'+s,(sg*43,602,359),(sg*55,547,517),'Thigh.'+s)
        bone('Hem.'+s,(sg*43,602,359),(sg*55,650,517),'Pelvis')
        bone('Mallet' if sg<0 else 'Chisels',(sg*57,573,298),(sg*74,565,393),'Pelvis')
skeleton()
skein.style()
for mod in ['shirt','apron','toolbelt','boots']:
    if importlib.util.find_spec(mod):__import__(mod).build()
dump()
