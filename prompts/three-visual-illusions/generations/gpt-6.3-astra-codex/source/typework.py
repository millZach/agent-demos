"""Short gaze cues, kept still during fixation."""
from functools import lru_cache
from io import BytesIO
from pathlib import Path

import cv2
from fontTools.ttLib import TTFont
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def fade(t, start, end):
    u = max(0.0, min(1.0, (t-start)/(end-start)))
    return u*u*(3-2*u)


@lru_cache
def face(size, weight):
    font = TTFont(Path(__file__).with_name('dm-sans-latin-wght-normal.woff2'))
    font.flavor = None
    stream = BytesIO()
    font.save(stream)
    stream.seek(0)
    result = ImageFont.truetype(stream,size)
    result.set_variation_by_axes([weight])
    return result


@lru_cache
def lettering(lines, px):
    size = px*3
    fonts = [face(size,645),face(size,795)]
    boxes = [font.getbbox(line) for font,line in zip(fonts,lines)]
    width = max(b[2]-b[0] for b in boxes)+24
    baselines = [size, size+round(1.03*size)]
    image = Image.new('RGB',(width,round(2.5*size)))
    brush = ImageDraw.Draw(image)
    for line, font, box, y, tint in zip(lines,fonts,boxes,baselines,[(241,243,248),(255,255,255)]):
        brush.text(((width-box[2]-box[0])//2, y),line,fill=tint,font=font,anchor='ls')
    cropped = image.crop(image.getbbox())
    return cv2.resize(np.array(cropped),None,fx=1/3,fy=1/3,interpolation=cv2.INTER_AREA)


def title(frame,t,script,y=308):
    for start, end, a, b, size in script:
        if start <= t < end:
            alpha = fade(t,start,start+.14)*(1-fade(t,end-.12,end))
            mask = lettering((a,b),size)
            h,w = mask.shape[:2]
            assert w<=932,(a,b,w)
            x=frame.shape[1]//2-w//2
            target=frame[y-h//2:y-h//2+h,x:x+w]
            cv2.max(target,cv2.convertScaleAbs(mask,alpha=alpha),dst=target)
            break


@lru_cache
def credit_mask(text, size):
    font=face(3*size,560)
    img=Image.new('L',(3000,360))
    ImageDraw.Draw(img).text((1500,180),text,font=font,anchor='mm',fill=255)
    return cv2.resize(np.array(img.crop(img.getbbox())),None,fx=1/3,fy=1/3,interpolation=cv2.INTER_AREA)


def name(frame,t,label,y=1565):
    alpha=fade(t,17,17.35)*(1-fade(t,19.75,20))
    if alpha:
        mask=credit_mask(label,45)
        h,w=mask.shape
        row=y-h//2
        x=frame.shape[1]//2-w//2
        frame[row:row+h,x:x+w]=cv2.convertScaleAbs(mask,alpha=.76*alpha)[:,:,None]
