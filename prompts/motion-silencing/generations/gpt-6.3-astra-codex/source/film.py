"""Motion Silencing. Run with Python and FFmpeg to encode the 20 s portrait film."""
from pathlib import Path
import sys
import cv2
import numpy as np

from cues import cue
from encode import encode
from illusion import motion
from optics import draw_field

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 1080, 1920
CENTER = (540, 976)
SCALE = 54


def draw(t):
    frame = np.zeros((HEIGHT, WIDTH, 3),dtype=np.uint8)
    angle, outline = motion(t)
    draw_field(frame, t, angle, SCALE, CENTER, outline)
    cue(frame,t,(540,320),92)
    return frame


if __name__=='__main__':
    if '--check' in sys.argv:
        panels = []
        for t in [.7,5,8.1,10.2,14.3,18.9]:
            frame = draw(t)
            panels.append(cv2.resize(frame,(315,560),interpolation=cv2.INTER_AREA))
        sheet = np.vstack([np.hstack(panels[:3]),np.hstack(panels[3:])])
        (ROOT/'checks').mkdir(exist_ok=True)
        cv2.imwrite(str(ROOT/'checks'/'timing.png'),sheet[:,:,::-1])
        cv2.imwrite(str(ROOT/'checks'/'detail.png'),draw(8.4)[490:1462,54:1026,::-1])
    else:
        encode(draw, WIDTH, HEIGHT, ROOT/'export'/'final.mp4',
               None if '--silent' in sys.argv else ROOT/'source'/'narration.wav')
