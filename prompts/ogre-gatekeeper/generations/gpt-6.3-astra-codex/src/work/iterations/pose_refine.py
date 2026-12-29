exec(open('fit.py').read().split("edit('anatomy'")[0])
edit('rig',(''' sole=grounded(s,p,pitch,toeangle)''',''' # Include the toe hinge in the displacement so the forefoot rolls in place.
 anchor=world([121*s,-105 if pitch>0 else 48,697.5])
 mid=loc('Toes'+ids(s))
 adj=mid+R(toeangle)@(anchor-mid)
 moved=p+R(pitch)@(adj-p)
 pos[1]=p[1]+dy+(anchor[1]-moved[1])*t
 sole=grounded(s,p,pitch,toeangle)'''))
