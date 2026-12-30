# Check the isolated pixels of the point pose in the existing side crop
from analysis_glb import *
from PIL import Image
from scipy import ndimage
im=np.asarray(Image.open('checks/h41_r0.png'));a0=im[:,:,3]>100
labs,n=ndimage.label(a0);print('labels',n)
bounds=ndimage.find_objects(labs);print(bounds[:2])
sk=bones('Hands',40)
def worldbone(label):
    ix=names.index(label);return (sk[ix]@np.linalg.inv(B[ix]))[:3,3][[0,2,1]]/[.00224,-.00224,-.00224]+[0,604,784]
wr=worldbone('Hand.R');kn=worldbone('Middle1.R')
print('wrist',wr,'middle1',kn)
for i,q in enumerate(g['meshes'][0]['primitives']):
    m=getmesh(0,i);P=pose(m,sk)
    if i==4:
        x=P[(P[:,0]<0),:][:,0].min()
        print('hand edge x',x)
    if i==1:
        for bone in ('Mallet','Pelvis','Apron.R'):
            q=P[(m[1][:,0]==names.index(bone))&(P[:,2]<415)&(P[:,2]>310)]
            print('min x',bone,q[q[:,0].argmin()])
