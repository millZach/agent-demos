"""Short gaze cues, kept still during fixation."""
from functools import lru_cache
from io import BytesIO
from pathlib import Path

import cv2
from fontTools.ttLib import TTFont
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from illusion import fade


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


def cue(frame,t,anchor,px):
    for start, end, lines, ratio in [
        (-.15,2.26,('Can you freeze','these colors?'),1.05),
        (2.26,7.41,('Stare at the','white cross.'),1),
        (7.41,12.57,('Follow the','circled dot.'),1),
        (12.57,16.92,('Back to the','white cross.'),1),
        (16.92,20,('The colors never','stopped changing.'),.86),
    ]:
        if not start <= t < end:
            continue
        opacity = fade(t,start,start+.15) * (1-fade(t,end-.12,end))
        mask = lettering(lines,round(px*ratio))
        height,width = mask.shape[:2]
        left,top = anchor[0]-width//2,anchor[1]-height//2
        region = frame[top:top+height,left:left+width]
        cv2.max(region,cv2.convertScaleAbs(mask,alpha=opacity),dst=region)
