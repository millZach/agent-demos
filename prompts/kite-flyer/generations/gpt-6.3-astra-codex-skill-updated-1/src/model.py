from geo import *
from face import *
import sys
face()
if os.path.exists('hair.py'):
 from hair import hair
 hair()
if os.path.exists('body.py'):
 from body import body
 body()
if os.path.exists('outfit.py'):
 from outfit import outfit
 outfit()
if 'trim' in sys.argv:
 from trim import optimize
 optimize(parts)
save();d=flatten(parts)
if 'head' in sys.argv:
 sheet('heads',[screen(None,d,(0,0,63),110,530,550,y) for y in [0,46,90,180]],2)
 screen('face',d,(0,0,63),115,510,513,0)
if 'body' in sys.argv:
 sheet('turn',[screen(None,d,(0,0,386),445,783,445,y) for y in [0,90,180]],3)
if 'detail' in sys.argv:
 sheet('chest',[screen(None,d,(0,0,205),316,490,540,y) for y in [0,60,140,180]],2)
if 'bust' in sys.argv:
 sheet('bust',[screen(None,d,(0,0,92),167,600,630,y) for y in [0,56]],2)
if 'hip' in sys.argv:
 sheet('hip',[screen(None,d,(0,0,383),254,425,475,y) for y in [0,62,-60,180]],2)
if 'boot' in sys.argv:
 sheet('boot',[screen(None,d,(95,0,686),165,426,460,y,el) for y,el in [(0,4),(74,0),(40,36),(179,12)]],2)
if 'palm' in sys.argv:
 sheet('newpalm',[screen(None,d,(166,-9,312),145,488,355,y) for y in [0,62,180]],3)
