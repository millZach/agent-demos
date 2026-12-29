# Dedicated end-of-build beauty and pose checks
from pathlib import Path
import sys
sys.argv[sys.argv.index('--')+1:]=['glb','sheet','face','steps','hero']
exec((Path(__file__).resolve().parent/'render.py').read_text())
snap('toes',-21,8,w=780,h=460,extent=1.81,focus=(0,-.12,.245),samples=18)
snap('kit',-9,-1,w=850,h=640,extent=1.86,focus=(0,-.2,1.216),samples=18)
snap('rear',159,8,frame=9,w=655,h=720,extent=3.04,samples=18)
