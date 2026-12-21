"""Mux the local UHD film, encode a compact HD edition and extract publication stills."""
from pathlib import Path
import subprocess
def ff(*args):
    subprocess.run(['ffmpeg','-loglevel','error','-y',*args],check=True)
sound=['-map','0:v','-map','1:a','-c:a','aac','-ar','48000','-b:a','256k','-metadata','title=Hanagasumi','-movflags','+faststart']
ff('-i','picture.mp4','-i','current.wav','-c:v','copy',*sound,'Hanagasumi-4K.mp4')
ff('-i','picture.mp4','-i','current.wav','-vf','scale=1920:1080:flags=lanczos,format=yuv420p','-c:v','libx264','-preset','fast','-threads','8','-crf','16','-maxrate','13800k','-bufsize','16500k',*sound,'final.mp4')
Path('stills').mkdir(exist_ok=True)
for when,name in [(.34,'thumbnail'),(6.2,'stills/harbor'),(8.88,'stills/crossing'),(15.46,'stills/pagoda'),(16.83,'stills/terraces')]:
    ff('-ss',str(when),'-i','final.mp4','-frames:v','1','-q:v','2',name+'.jpg')
