"""Small, antialiased, emissive spheres in screen space. No GPU required."""
from functools import lru_cache
import colorsys
import cv2
import numpy as np

from illusion import RADIUS, hues, positions

cv2.ocl.setUseOpenCL(False)
cv2.setNumThreads(1)


@lru_cache(maxsize=2)
def atlas(radius):
    # All 100 starting hues and all frames fall on the same 1.2 degree grid.
    pad = int(np.ceil(2.08 * radius))
    y, x = np.mgrid[-pad:pad+1, -pad:pad+1].astype(np.float32) / radius
    r = np.hypot(x, y)
    z = np.sqrt(np.maximum(0, 1-r*r))
    alpha = np.clip(0.5 + (1-r)*radius, 0, 1)
    key = np.clip(-.40*x - .58*y + .71*z, 0, 1)
    # Colored bounce near the base, a soft upper key, and a small reflected light.
    diffuse = .69 + .23*z + .15*key
    bounce = np.exp(-((r-.82)/.14)**2) * np.maximum(.32*x+.9*y,0)
    soft = np.exp(-((x+.28)**2/.19 + (y+.43)**2/.12))
    glint = np.exp(-((x+.31)**2/.024 + (y+.45)**2/.011))
    white = .14*soft + .47*glint + .16*bounce + .032*r**6
    halo = .13*np.exp(-np.maximum(r-1,0)*3.9) * np.clip((2-r)*2.5,0,1)
    sprites = []
    for i in range(300):
        rgb = np.array(colorsys.hsv_to_rgb((i*1.2+.8)/360,.87,1),np.float32)
        # A small lift keeps saturated blue visible against the black field.
        rgb = rgb**.85
        base = np.clip(diffuse[...,None]*rgb,0,1)
        body = base + white[...,None]*(1-base)
        pixels = alpha[...,None]*body + ((1-alpha)*halo)[...,None]*rgb
        sprites.append(np.clip(pixels*255+.5,0,255).astype(np.uint8))
    return pad, sprites


def stamp(frame, sprite, x, y, pad):
    left, top = int(x)-pad, int(y)-pad
    move = np.array([[1.,0.,x-int(x)],[0.,1.,y-int(y)]],np.float32)
    n = 2*pad+1
    part = frame[top:top+n,left:left+n]
    shifted = cv2.warpAffine(sprite,move,(n,n),flags=cv2.INTER_LINEAR)
    cv2.max(part,shifted,dst=part)


def draw_field(frame, t, angle, scale, center, outline):
    radius = RADIUS*scale
    pad, sprites = atlas(radius)
    xy = positions(angle,scale,center)
    ids = np.rint((hues(t)-.8)/1.2).astype(int) % 300
    for (x,y), index in zip(xy,ids):
        stamp(frame,sprites[index],x,y,pad)
    if outline > 0:
        color = (round(255*outline),)*3
        cv2.circle(frame,tuple(np.rint(16*xy[0]).astype(int)),round(16*radius*1.49),
                   color,max(2,round(radius*.17)),cv2.LINE_AA,shift=4)
    x,y = map(int,center)
    size, thickness = round(.236*scale), max(3,round(.085*scale))
    cv2.line(frame,(x-size,y),(x+size,y),(255,)*3,thickness,cv2.LINE_AA)
    cv2.line(frame,(x,y-size),(x,y+size),(255,)*3,thickness,cv2.LINE_AA)
    return xy
