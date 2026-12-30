from kit import *
from view import *
import head
head.head()
if 'hair' in sys.argv or 'all' in sys.argv:
 import hair
 hair.hair()
if 'all' in sys.argv or 'body' in sys.argv:
 import outfit
 outfit.makebody()
tri,tex=make()
def shot(name,*a,**kw):return render(tri,tex,name,*a,**kw)
def portrait(a=0):return shot(None,a,c=(0,0,70),sz=(114,122),zoom=5,ss=3)
sheet('portrait',[portrait(a) for a in [0,39,90,180]],2)
shot('bust',0,c=(0,0,94),sz=(177,167),zoom=4.48,ss=3)
if 'all' in sys.argv or 'body' in sys.argv:
 for a in [0,90,180,-90,38]:shot('turn'+str(a),a,c=(0,0,380),sz=(500,780),zoom=2)
 sheet('turn',[shot(None,a,c=(0,0,380),sz=(w,780),zoom=1) for a,w in [(0,470),(90,220),(180,470)]],3)
