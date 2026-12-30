import os,sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,os.path.abspath('mesh-wizard/hands'))
import hands,numpy as np
base=np.array([.788,.595,.483])
for key,fn in [('Hand',hands.paint),('Arm',hands.paint_arm)]:
    c,r=fn(skin=base,age=.72)
    hands._save(c,'tex/'+key+'.png')
    hands._save(r,'tex/'+key+'.r.png')
