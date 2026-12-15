"""Original portrait stimuli. All timing is expressed in source frames at 60 fps."""
from functools import lru_cache
from pathlib import Path
import math
import cv2
import numpy as np

from typework import title, fade, name

cv2.ocl.setUseOpenCL(False)
cv2.setNumThreads(1)
SOURCE = Path(__file__).resolve().parent
FPS, LENGTH = 60, 1200
W, H = 1080, 1920
CENTER = (540,976)
YELLOW = ((540,598), (213,1165), (867,1165))
FIXATION = (890,982)
BALL_X = 245
R = 92


def cross(im, point, color, r, thickness):
    x,y=point
    cv2.line(im,(x-r,y),(x+r,y),color,thickness,cv2.LINE_AA)
    cv2.line(im,(x,y-r),(x,y+r),color,thickness,cv2.LINE_AA)


def blank():
    return np.zeros((H,W,3),np.uint8)


@lru_cache
def field():
    # Keep enough padding for the corners to rotate off screen.
    tile=np.zeros((1616,1616),np.uint8)
    for i in range(-9,10):
        for j in range(-9,10):
            if i or j:
                cross(tile,(808+80*i,808+80*j),255,17,7)
    y,x=np.mgrid[-540:540,-540:540].astype(np.float32)
    radius=np.hypot(x,y)
    window=np.clip((536-radius)/62,0,1)
    window*=window*(3-2*window)
    for a,b in YELLOW:
        # A hole in the moving layer prevents it from ever covering a target.
        d=np.hypot(x-a+CENTER[0],y-b+CENTER[1])
        window*=np.clip((d-28)/10,0,1)
    gain=np.arange(256,dtype=np.float32)[:,None]/255
    palette=np.rint(gain*np.array([[40,103,255]])).astype(np.uint8)
    return tile,window,palette


def vanish(index):
    t=index/FPS
    im=blank()
    tile,mask,blue=field()
    # Uniform turn for the entire fixation interval. Only the blue layer fades.
    visibility=1-fade(t,16.85,17.65)
    if visibility:
        rot=cv2.getRotationMatrix2D((808,808),-54*t,1)
        rot[:,2]-=268
        plane=cv2.warpAffine(tile,rot,(1080,1080),flags=cv2.INTER_LINEAR)
        plane=cv2.convertScaleAbs(cv2.multiply(plane,mask,dtype=cv2.CV_32F),alpha=visibility)
        box=im[CENTER[1]-540:CENTER[1]+540]
        for i in range(3):
            cv2.insertChannel(cv2.LUT(plane,blue[:,i].copy()),box,i)
    cross(im,CENTER,(255,255,255),15,6)
    for xy in YELLOW:
        cv2.circle(im,xy,14,(255,228,16),-1,cv2.LINE_AA)
    title(im,t,[
        (-.2,2.75,'Make all three','dots disappear.',91),
        (2.75,16.85,'Keep staring at','the white cross.',89),
        (16.85,20,'All three dots','stayed on screen.',86)
    ])
    name(im,t,'Motion-induced blindness')
    return im


@lru_cache
def board():
    im=blank()
    # The gray field is matched to the middle of the grating.
    cv2.rectangle(im,(44,452),(1036,1512),(136,136,136),-1)
    cv2.rectangle(im,(12,484),(1068,1480),(136,136,136),-1)
    for x in (44,1036):
        for y in (484,1480):
            cv2.circle(im,(x,y),32,(136,136,136),-1,cv2.LINE_AA)
    cross(im,FIXATION,(225,0,34),22,10)
    yy,xx=np.mgrid[-R-2:R+3,-R-2:R+3].astype(np.float32)
    mask=np.clip(R+.5-np.hypot(xx,yy),0,1)
    return im,mask,xx


def trajectory(index):
    # Eight identical descents, each with a constant horizontal coordinate.
    p=min(1,max(0,(index%150-6)/138))
    return BALL_X,round(562+840*p)


def curveball(index):
    t=index/FPS
    plate,mask,xx=board()
    im=plate.copy()
    x,y=trajectory(index)
    guide=fade(t,15,15.36)
    if guide>0:
        shade=round(136+119*guide)
        cv2.line(im,(x,464),(x,1500),(shade,)*3,4,cv2.LINE_AA)
    # A traveling sinusoid produces two light/dark cycles across the disk.
    wave=np.cos(math.tau*(xx/R+4.4*t))
    color=np.clip(136+119*mask*wave,0,255).round().astype(np.uint8)
    bounds=im[y-R-2:y+R+3,x-R-2:x+R+3]
    np.copyto(bounds,color[:,:,None],where=mask[:,:,None]>0)
    if guide>0:
        cv2.circle(im,(x,y),9,(255,255,255),-1,cv2.LINE_AA)
        cv2.circle(im,(x,y),10,(25,25,25),2,cv2.LINE_AA)
    title(im,t,[
        (-.2,2.38,'Can you bend','the ball’s path?',94),
        (2.38,4.88,'Follow the ball','with your eyes.',89),
        (4.88,9.88,'Now stare at','the red cross.',95),
        (9.88,12.38,'Look back','at the ball.',95),
        (12.38,14.88,'Back to the','red cross.',96),
        (14.88,20,'It fell straight','every time.',96)
    ])
    name(im,t,'Curveball illusion',1590)
    return im


# Consecutive portraits cut without a blank frame or any interpolation. The two
# streams are offset so a face is never shown on both sides at the same time.
PANEL_W, PANEL_H = 396, 494
PANEL_X = (33,651)
EYE_Y = 976
PANEL_Y = EYE_Y-201


@lru_cache(maxsize=1)
def portraits():
    import json
    info=json.loads((SOURCE/'portraits.json').read_text())
    panels=[]
    sheets={}
    for item in info['people']:
        image=item['file']
        if image not in sheets:
            data=cv2.imread(str(SOURCE/image))
            assert data is not None,image
            sheets[image]=cv2.cvtColor(data,cv2.COLOR_BGR2RGB)
        sheet=sheets[image]
        # The two eyes define a similarity transform. No feature is morphed.
        left,right=np.array(item['eyes'],dtype=float)
        delta=right-left
        mid=(left+right)*.5
        theta=math.degrees(math.atan2(delta[1],delta[0]))
        m=cv2.getRotationMatrix2D(tuple(mid),theta,info['pupil_distance']/np.linalg.norm(delta))
        m[:,2]+=np.array([PANEL_W/2,EYE_Y-PANEL_Y])-mid
        for pupil,sign in ((left,-1),(right,1)):
            coord=m@np.r_[pupil,1]
            expected=[(PANEL_W+sign*info['pupil_distance'])/2,EYE_Y-PANEL_Y]
            assert np.allclose(coord,expected)
        patch=cv2.warpAffine(sheet,m,(PANEL_W,PANEL_H),flags=cv2.INTER_CUBIC)
        # Soften only the corners of the photographic window.
        y,x=np.mgrid[:PANEL_H,:PANEL_W]
        dx=np.maximum(0,np.abs(x-(PANEL_W-1)/2)-(PANEL_W/2-27))
        dy=np.maximum(0,np.abs(y-(PANEL_H-1)/2)-(PANEL_H/2-27))
        opacity=np.clip(27.5-np.hypot(dx,dy),0,1)
        panels.append((patch*opacity[:,:,None]).round().astype(np.uint8))
    return panels,info['sequence']


def face_pair(index):
    _,sequence=portraits()
    # 32 pairs, each held for 24 frames. The final pair stays for the reveal.
    return sequence[min(31,max(0,(index-240)//24))]


def faces(index):
    t=index/FPS
    im=blank()
    panels,_=portraits()
    for x,which in zip(PANEL_X,face_pair(index)):
        im[PANEL_Y:PANEL_Y+PANEL_H,x:x+PANEL_W]=panels[which]
    cross(im,CENTER,(255,255,255),18,6)
    title(im,t,[
        (-.2,2.68,'Which faces','look distorted?',96),
        (2.68,12.88,'Keep looking at','the white cross.',89),
        (12.88,16.78,'Now look at','the faces.',94),
        (16.78,20,'Pause anywhere.','No warping.',91)
    ])
    name(im,t,'Flashed face distortion effect')
    return im
