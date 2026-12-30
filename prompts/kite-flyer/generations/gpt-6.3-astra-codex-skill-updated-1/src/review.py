from geo import *
import sys
r=np.load('work/rest.npz')
f,uv,flag=r['f'],r['uv'],r['flag']
tex=np.zeros((3072,2048,3),'uint8')
for key in ['Hands','Pigment']:
 t=np.array(Image.open('work/import_'+key+'.png').convert('RGB'))
 if key=='Hands':tex[2048:,:1024]=t
 else:tex[:2048]=t
def view(p,c,w,ny,nx,y=0,e=0,aa=2,name=None):
 return screen(name,(p,f,uv,flag),c,w,ny,nx,y,e,aa,tex)
def pose(ac):
 return np.load('work/'+ac+'.npy',mmap_mode='r')
def walk():
 W=pose('Walk')
 sheet('walk',[view(p,(0,0,380),414,526,273,y) for y in [0,90] for p in W[0:24:4]],6)
 sheet('game',[view(W[k],(0,0,381),390,768,390,y,e) for k,y,e in [(4,150,12),(8,180,8),(0,20,0)]],3)
def hands():
 H=pose('Hands')
 for l,s in [('L',1),('R',-1)]:
  sheet('hands'+l,[view(p,(168*s,-18,337),123,340,336,y) for y in (0,180) for p in H[::18]],4)
def turnaround():
 p=r['p']
 sheet('exported',[view(p,(0,0,385),457,778,457,y) for y in [0,90,-90,180,42,138]],3)
 sheet('close',[view(p,(0,0,84),139,482,470,y) for y in [0,90,38,180]],2)
 view(p,(0,0,383),455,1550,910,name='front')
 view(p,(0,0,383),250,1550,500,90,name='side')
if __name__=='__main__':
 for c in sys.argv[1:]:globals()[c]()
def exercise():
 E=pose('Exercise')
 sheet('stress',[view(E[i],(0,0,340),577,512,310,y) for i,y in [(1,45),(2,20),(3,0),(3,180),(4,30),(5,0),(6,0),(7,0)]],4)
 sheet('stress2',[view(E[i],(0,0,85),145,440,440,y) for i,y in [(5,0),(7,0),(7,50)]],3)
