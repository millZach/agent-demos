from studio import *
from portrait import *
addface()
if os.path.exists('hair.py'):
 from hair import *
 addhair()
if os.path.exists('clothes.py'):
 from clothes import *
 addclothes()
data=output(save='save' in sys.argv)
if 'face' in sys.argv:
 sheet('face',*[draw(data,a,0,540,500,(0,0,108),3.9,2) for a in [0,45,90]])
 sheet('top',*[draw(data,a,b,540,510,(0,0,108),3,2) for a,b in [(180,0),(-70,15),(0,90)]])
 sheet('blink',draw(data,0,0,600,500,(0,0,107),4,3,pose={'Blink.L':1,'Blink.R':1,'MouthOpen':1}))
if 'body' in sys.argv:
 sheet('body',*[draw(data,a,0,425,900,(0,0,450),1,2)for a in [0,90,180,-52]])
if 'head' in sys.argv:
 sheet('head',*[draw(data,a,b,514,583,(0,7,103),3.1,2) for a,b in [(0,0),(90,0),(180,0)]])
 sheet('h2',*[draw(data,a,b,500,650,(0,8,134),3,2)for a,b in [(-31,-5),(36,20),(0,82)]])
 sheet('plait',*[draw(data,a,b,320,645,(28,-28,209),3,2)for a,b in [(0,0),(48,0),(90,0)]])
if 'coat' in sys.argv:
 sheet('coat',*[draw(data,a,0,534,507,(0,0,262),1.79,2)for a in [0,90,180]])
 sheet('chest',*[draw(data,a,b,545,630,(0,0,223),3,2)for a,b in [(0,0),(48,12),(-139,-13)]])
if 'hands' in sys.argv:
 sheet('hands',*[draw(data,a,0,392,500,(150,-15,420),4.4,2) for a in [0,55,90,180]])
if 'legs' in sys.argv:
 sheet('legs',*[draw(data,a,0,361,715,(0,0,550),1.61,2)for a in [0,58,90,180]])
if 'boots' in sys.argv:
 sheet('boots',*[draw(data,a,b,398,520,(81,-15,807),3.4,2)for a,b in [(0,0),(50,20),(90,0),(180,0)]])
if 'bag' in sys.argv:
 sheet('bag',*[draw(data,a,b,423,610,(0,0,298),1.97,2)for a,b in [(0,0),(-47,0),(-98,5),(180,0)]])
 sheet('strap',*[draw(data,a,b,488,565,(0,0,218),2.72,2)for a,b in [(51,20),(106,4),(-146,-18)]])
if 'debug' in sys.argv:
 sel=[g for g in data[1]if g[:2]in ['06','07','08','09','15']]
 sheet('seam',*[draw(data,a,b,480,540,(0,0,201),3.4,2,choose=sel)for a,b in [(-48,-37),(0,70),(169,-25)]])
if 'bob' in sys.argv:
 for k in range(2):
  sheet('bob'+str(k),*[draw(data,a,0,442,433,(0,6,110),2.82,2)for a in np.arange(-65,150,27)[4*k:4*k+4]])
