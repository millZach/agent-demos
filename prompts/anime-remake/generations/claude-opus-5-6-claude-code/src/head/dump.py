import sys,os; sys.path.insert(0,'/root/work/anime/src')
import mh,numpy as np,glob
o={}
for f in glob.glob(mh.ROOT+'/targets/expression/units/caucasian/*.gz'):
    n='expression/units/caucasian/'+os.path.basename(f).replace('.target.gz','');i,d=mh.target(n)
    P,s=mh.points(mh.HERO,1.76); m=i<13380
    o['i_'+n.split('/')[-1]]=i[m]; o['d_'+n.split('/')[-1]]=mh._z_up(d[m])*.1*s
np.savez_compressed('/root/work/anime/tmp/head/tg.npz',**o); print(len(o))
