from studio import *
from validate import g,bin
from PIL import Image
import io
view=g['bufferViews'][g['images'][0]['bufferView']]
im=Image.open(io.BytesIO(bin[view.get('byteOffset',0):][:view['byteLength']]))
tex=np.array(im)
t=dict(np.load('tests/sample.npz'))
names=['Courier | Costume','Courier | Expressions']
raster=ctypes.CDLL('./raster.so').raster
ptr=lambda a:ctypes.c_void_p(a.ctypes.data)
def shot(i,yaw=0,pitch=0,W=330,H=620,cen=(0,0,449),s=.675,res=2):
 out=np.full((H*res,W*res,3),220,np.uint8);depth=np.full(out.shape[:2],1.e8,'f')
 a,b=np.deg2rad([yaw,pitch]);R=A([[cos(a),sin(a),0],[-sin(a)*sin(b),cos(a)*sin(b),cos(b)],[-sin(a)*cos(b),cos(a)*cos(b),-sin(b)]])
 for n in names:
  v=t[n][i];idx=t[n+'-idx'];uv=t[n+'-uv']
  p=np.ascontiguousarray(((v-cen)@R.T*s+[W*.5,H*.5,0])*res,np.float32)
  raster(ptr(p),ptr(idx),ptr(uv),len(idx),ptr(tex),tex.shape[1],tex.shape[0],ptr(out),ptr(depth),W*res,H*res)
 return cv2.resize(out,(W,H),interpolation=cv2.INTER_AREA)
if __name__=='__main__':
 n=names[0];v=t[n];rest=t[n+'-rest']
 for s in [1,-1]:
  print('Heel to toe',s)
  foot=(rest[:,2]>750)&(rest[:,0]*s>0)
  flat=(rest[:,2]>865.8)&(rest[:,0]*s>0)&(rest[:,1]>-30)
  p=np.roll(v[:-1],0 if s==1 else 16,0)
  print('contact offsets (mm)',np.around(2.1*(866-p[:20,foot,2].max(1)),3))
  errors=p[4:13,flat,:]-p[4,flat,:]-np.arange(9)[:,None,None]*A([0,600/32,0])
  print('max slide across flat stance (mm)',np.abs(errors).max()*2.1)
 for a in [0,90,180]:
  z=[shot(i,a,0,244 if a!=90 else 300,510,(0,0,449),.56,2) for i in range(32)]
  for j in [0,16]:
   mat=np.vstack([np.hstack(z[k:k+4]) for k in [j,j+4,j+8,j+12]])
   Image.fromarray(mat).save('tests/seq_%s_%s.png'%(a,j))
 sheet('select',*[shot(i,a,0,381,790,(0,0,452),.87) for i,a in [(15,25),(0,39),(5,20),(8,24)]])
