"""Collected one-off cue edits. Run from a fresh sound work directory.
Only the selected originals are needed, each in its round's .originals folder.
The first pass used a shorter fade routine before the fish edit.
"""
from pathlib import Path
import json, subprocess as sp, sys, wave, shutil
import numpy as np
from scipy.ndimage import maximum_filter1d, gaussian_filter1d
here=Path(__file__).resolve().parent
def ff(src,dst,*args,start=None):
    sp.run(['ffmpeg','-v','error','-n']+([] if start is None else ['-ss',str(start)])+['-i',str(src),*args,str(dst)],check=True)
def duration(p):
    with wave.open(str(p)) as w:return w.getnframes()/w.getframerate()
trims=dict(click_human_b=.271,lid_human=.755,pot_breaks_b=.26,click_moth=.17,lid_moth=.58,click_reef_b=.875,lid_reef=.376,tick_b=.27)
for name in 'music_a city_wide city_wide_b cab_by pigeons_up bike cart_b click_human_b lid_human mug_b pot_breaks_b moth_room_b keys_moth_b click_moth lid_moth caterpillar_b reef_room_b keys_reef click_reef_b lid_reef stretch_reef wall_b wall lids_hail_b lids_rain_b chip_hum_b space_b tick_b crystal pixel_hum_b sign_far_b'.split():
    src=Path('.originals')/(name+'.wav')
    dst=src.name
    d=duration(src)
    if name=='music_a':shutil.copyfile(src,dst)
    elif name=='city_wide_b':
        ff(src,'crowd1.wav','-filter_complex','[0:a]atrim=end=10.3[a];[0:a]atrim=start=5.5:end=8.9,asetpts=PTS-STARTPTS[b];[0:a]atrim=start=13.1,asetpts=PTS-STARTPTS[c];[a][b]acrossfade=d=0.3[x];[x][c]acrossfade=d=0.3,adelay=100:all=1,atrim=duration=16,afade=t=out:st=15.97:d=0.03')
        ff('crowd1.wav','crowd2.wav','-af','afade=t=out:st=15.9:d=0.04,apad=whole_dur=16')
        ff('crowd2.wav',dst,'-af','adelay=58:all=1','-t','16')
        for p in ['crowd1.wav','crowd2.wav']:Path(p).unlink()
    elif name in trims:ff(src,dst,'-af','adelay=100:all=1,apad=pad_dur=3','-t',str(d),start=trims[name])
    else:ff(src,dst,'-af',f'adelay=100:all=1,atrim=duration={d},afade=t=out:st={d-.012}:d=0.012','-ar','48000','-ac','2')
jobs,_,second,_=json.loads((here/'notes.json').read_text())
def export(folder,n,d,b):
    key=n+('_b' if b else '')
    args=[key,str(d)]+(['1.17'] if key=='fish_rush_b' else [])
    script='early_export.py' if folder=='round2' and n not in 'fish_rush cat_leaves horn_3 horn_2 lid_glass lid_bone lid_leather lid_tin lid_ice lid_clay lid_wood'.split() else 'export.py'
    sp.run([sys.executable,here/script,*args],cwd=folder,check=True)
    if b:Path(folder,key+'.wav').rename(Path(folder,n+'.wav'))
for n,d,_ in jobs:export('round2',n,d,n in second)
ff('round2/horn_1.wav','single.wav','-af','afade=t=out:st=0.44:d=0.1,volume=1.95dB')
Path('single.wav').replace('round2/horn_1.wav')
for n in ['crowd_close','shrimps','keys_word']:
    path='round2/'+n+'.wav'
    with wave.open(path) as w:x=np.frombuffer(w.readframes(w.getnframes()),'<i2').astype(float).reshape(-1,2)
    if n=='crowd_close':
        a=x[14*48000:];b=x[4*48000:6*48000];f=np.minimum(1,np.arange(len(a))/24000)[:,None];a[:]=a*(1-f)+b*f;a[-960:]*=np.linspace(1,0,960)[:,None]
    if n=='shrimps':
        env=maximum_filter1d(abs(x).max(1),481)
        x*=gaussian_filter1d(np.minimum(1,2900/np.maximum(1,env)),48)[:,None]
    if n=='keys_word':
        x[86400:88800]*=np.linspace(1,0,2400)[:,None];x[88800:]=0
    else:x*=32768*10**(-30/20)/np.sqrt(np.mean(x*x))
    with wave.open(path,'wb') as w:w.setparams((2,2,48000,0,'NONE','none'));w.writeframes(np.rint(x).astype('<i2').tobytes())
shutil.copyfile(here/'notes.json','round2/.originals/notes.json')
sp.run([sys.executable,here/'check.py'],cwd='round2',check=True)
for n,d in [('wing_folds',2),('shell_clap',1.2),('fish_bank',2)]:export('round3',n,d,n!='wing_folds')
