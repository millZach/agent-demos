"""Laundry Day, revised grey cut. Run python -B mix_rough2.py beside rough.wav.

Use the accepted PCM master for the rest of the picture. Insert cues are
in local seconds u. All action cues use the unshifted movement clock t.
The old score rests after a short low note at 14.0. Let it ring out once
under the shutter. Pick up the next phrase at t=17 without moving its beat.
"""
from pathlib import Path
import subprocess
import wave
import numpy as np
from edit import RATE, sample, read, fs, gain, db, meter, tone, scale, env, fades
import mix_rough as prev

ROOT=Path(__file__).resolve().parent
AT=14.2
D=3.8
CUT=sample(AT)
EXTRA=sample(D)
N=sample(60)+EXTRA
CLICK=47.
# Measured in movement seconds. The cuff brakes against the wet leg at
# 45 + 2/60. The toe then moves fastest at 47.25 and again at 47.75.
SLIDE=44.13
PEEL=44.49
FLOP=45+2/60
CREEP=45.80
DESCENT=45.84
TOUCH=46.70
TUG=47.145
SWINGS=(47.25,47.75)

def clip(name):
    return read(ROOT/(name+'.wav') if '/' in name else name)


def section(out,at,name,a,b,level,pan=0.,speed=1.,band=None,
            edges=(.012,.06),ride=(),reverse=False):
    """Local stem, timed by its head. Levels are hottest stereo 10 ms."""
    x=fs(clip(name),a,b)
    if reverse:
        x=x[::-1].copy()
    if speed!=1:
        x=scale(x,speed)
    if band:
        x=tone(fades(x,.001,.002),*band)
    if ride:
        x=env(x,ride)
    fades(x,*edges)
    x*=[min(1,1-pan),min(1,1+pan)]
    x=gain(x,level-db(meter(x,.010).max()))
    i=sample(at)
    assert i>=0 and i+len(x)<=len(out),name
    out[i:i+len(x)]+=x
    return (i+abs(x).argmax()//2)/RATE


def original(k):
    """Isolate an existing print stem with its actual gain and pan."""
    row=next(r for r in prev.rows('cues.csv') if r['file'].startswith(f'b/b{k:02d}_'))
    path=row['file']
    lev=next(float(r['suggested_clip_gain_db']) for r in prev.rows('levels.csv') if r['file']==path)
    start=float(row['start_second'])
    x=read(ROOT/path)
    pan=prev.PAN.get(k,0)
    x*=[min(1,1-pan),min(1,1+pan)]
    if k in prev.RIDES:
        prev.ride(x,start,prev.RIDES[k])
    if k==71:
        # The earlier mix closes the effects bus before the single beech bite.
        gate=np.ones((sample(.146),2))
        fades(gate,0,.146)
        j=sample(46.88)-len(gate)-sample(start)
        x[j:]*=gate[:len(x)-j]
    return sample(start),gain(x,lev+prev.TRIM.get(k,0)+prev.BUS)


def indoors(score):
    # Rebuild before peak limiting. Subtracting the running feet from the
    # limited print would leave a faint second set of footfalls at night.
    base,_=prev.effects()
    base+=score
    for k in (26,27,31,32,33):
        i,x=original(k)
        base[i:i+len(x)]-=x
    prev.protect(base)
    return base


def evening(old,score):
    # 650 ms overlap into the existing gust, ending ahead of the split.
    x=np.zeros((EXTRA+sample(.65),2))
    # The low pluck and brake started in daylight. Continue their tails on
    # the first side of the splice and remove them from the night side.
    tail=score[CUT:CUT+sample(.47)].copy()
    start,brake=original(21)
    end=brake[CUT-start:]
    tail[:len(end)]+=end
    before=old[CUT:CUT+len(tail)].copy()
    i,split=original(22)
    before[i-CUT:]-=split[:len(before)-(i-CUT)]
    x[:len(tail)]=fades(before-tail,0,.45)+tail
    after=old[CUT:CUT+sample(.65)].copy()
    after[:len(tail)]-=tail
    x[EXTRA:]=fades(after,.12,0)
    # Shorten the adult and child's last steps on the balcony, right of
    # camera. Behind the closed attic door, the village shutters answer.
    section(x,.015,'b/b01_air',4.06,8.38,-25.8,edges=(.18,.56),
            ride=[(0,1),(1.35,-6),(1.86,-7),(2.65,-3),(3.52,0),(4,-3)])
    section(x,.045,'b/b26_run',.42,1.50,-18.7,.32,1.01,(75,3750),(.04,.14),
            [(0,0),(.5,-1.3),(.88,-3.2)])
    section(x,.263,'b/b27_skip',.015,1.102,-22.3,.22,1.07,(72,2550),(.009,.12),
            [(0,0),(.85,-2)])
    section(x,.881,'b/b88_hinge',.015,.34,-30,.29,.84,(155,2650),(.06,.095))
    section(x,1.201,'b/b33_door',.005,.337,-18.5,.31,.89,(95,3500),(.016,.10))
    section(x,1.346,'d3_owl',.25,1.90,-28.5,.06,.90,(210,2400),(.055,.25))
    section(x,1.936,'b/b31_shutter',.011,.46,-20.7,-.23,.89,(170,4150),(.016,.13))
    section(x,2.556,'b/b32_shutterfar',.005,.44,-25.4,.25,.91,(160,3050),(.014,.12))
    # The lull ends with drops on the roof. Leave the peg itself clear.
    section(x,.50,'b/b05_wool',.035,.56,-33,-.12,.86,(170,3560),(.08,.17))
    section(x,2.29,'b/b29_slate',.99,2.53,-24.7,.22,1.04,(420,6900),(.085,.15))
    section(x,2.56,'b/b25_rainfirst',.025,.69,-26.4,.26,.81,(300,5300),(.035,.11))
    section(x,2.31,'b/b13_gust',.79,2.81,-18.4,-.12,1.,(64,6900),(.38,.40),
            [(0,-8),(.45,-4),(1.26,0),(1.63,1),(1.94,-5)])
    section(x,2.895,'b/b24_flutter',1.24,2.11,-27.1,-.12,.91,(230,4700),(.10,.17))
    return x


def hang(y):
    # Keep the Heron's bearing and the pin itself. Replace the old brush,
    # early jaws and release with the new tip, peel, creep and descent.
    for k in (70,71,73):
        i,x=original(k)
        y[i:i+len(x)]-=x
    # The wrist still bears the load while the wet leg begins to run.
    i,arm=original(69)
    extra=arm.copy()
    prev.ride(extra,i/RATE,[(44,0),(44.27,1.8),(44.88,1.8),(45.45,0)])
    y[i:i+len(arm)]+=extra-arm
    section(y,SLIDE,'d3_rubber',.345,1.537,-23.8,-.1,1.45,(120,4050),(.045,.13),
            [(0,-3),(.45,0),(.62,-2),(.79,-4)])
    section(y,SLIDE+.12,'b/b70_cuff',.055,.62,-32,-.12,.98,(370,3600),(.12,.22))
    section(y,PEEL,'d3_peel',1.018,1.717,-34.4,-.1,1.12,(205,3450),(.046,.10))
    section(y,PEEL+.06,'b/b71_peel',.07,.335,-29.8,-.14,.57,(145,4250),(.05,.11))
    # Two layers on the same frame. High, wet yarn against the dull rubber.
    peak=section(y,FLOP-.425,'d3_peel_r',.50,1.155,-21.7,-.075,.90,(125,3360),(.06,.125))
    section(y,FLOP-.049,'a/a06_landing',.242,.462,-26.7,-.09,.87,(176,2280),(.014,.09))
    print('Soft cuff peak t %.5f, difference %+.2f frames'%(peak,(peak-FLOP)*60))
    assert abs(peak-FLOP)<1/60
    # Accelerate the short descent above a continuous, quieter friction.
    # End the scrape just before the wood closes. Do not double that snap.
    section(y,FLOP+.10,'b/b05_wool',.19,.49,-33.8,-.12,.80,(145,3150),(.06,.16))
    section(y,CREEP,'d3_creep',.169,1.188,-25.3,-.18,1.035,(145,5620),(.06,.085),
            [(0,-5),(.60,-3),(.87,1)])
    section(y,CREEP+.32,'b/b15_haul',.02,.589,-31.8,-.18,.858,(200,3600),(.11,.085))
    section(y,DESCENT-.015,'b/b65_extend',.395,1.295,-25.5,.12,1.18,(110,2830),(.042,.088),
            [(0,-4),(.31,1),(.57,0),(.73,-4)])
    section(y,TOUCH-.346,'b/b73_jaws',.011,.564,-28,.05,1.095,(145,3250),(.028,.076))
    # Let the spring finish sounding on its own, then tension passes to wool.
    section(y,TUG,'b/b71_peel',.209,.357,-24.6,-.13,.93,(175,3220),(.009,.055))
    section(y,TUG+.008,'b/b52_rope',.67,.92,-32.6,-.13,1.03,(135,2450),(.013,.16))
    section(y,SWINGS[0]-.10,'b/b05_wool',.132,.405,-27.4,-.12,.88,(142,3700),(.06,.10))
    section(y,SWINGS[1]-.035,'b/b24_flutter',.61,.97,-33,-.085,.91,(196,2860),(.085,.13))


def morning(y,score):
    # On the turn to daylight, old rain dies before runoff from the eaves.
    # One bird comes through between the two phrases of Pockets.
    # Let the accompaniment open out after the contact, returning to the
    # established balance before the steps on the other side of the door.
    i,j=sample(47.15),sample(51.65)
    phrase=score[i:j].copy()
    prev.ride(phrase,47.15,[(47.15,0),(47.7,2.81),(50.7,2.81),(51.65,0)])
    y[i:j]+=phrase-score[i:j]
    section(y,47.24,'b/b28_rain',21.2,23.86,-29.1,.07,1.,(170,6800),(.25,.54),
            [(0,-4),(.28,0),(1.32,-4.5),(2.18,-12)])
    section(y,50.724,'d3_bird_r',.044,1.137,-26.3,.24,.92,(900,7400),(.042,.155))
    section(y,51.08,'d3_bird',.173,1.425,-38,.16,1.,(1680,6750),(.21,.44))


def make():
    old=read(ROOT/'rough.wav')
    assert old.shape==(60*RATE,2)
    dawn=old.copy()
    hang(dawn)
    score,_=prev.locked_music()
    morning(dawn,score)
    y=np.concatenate((dawn[:CUT],np.zeros((EXTRA,2)),dawn[CUT:]))
    del dawn
    empty=indoors(score)
    i,j=sample(15.1),sample(17.15)
    assert np.array_equal(np.rint(empty[i:i+960]*32768),old[i:i+960]*32768)
    assert np.array_equal(np.rint(empty[j-960:j]*32768),old[j-960:j]*32768)
    y[EXTRA+i:EXTRA+j]=empty[i:j]
    del empty
    insert=evening(old,score)
    del score
    y[CUT:CUT+len(insert)]=insert
    # Stay in the same storm across the splice. A few roof drops precede
    # the broad wash on the gun. Leave air around the breaking wood.
    section(y,17.18,'b/b28_rain',7.3,9.96,-27.6,.10,1.,(210,7700),(.35,.32),
            [(0,-5),(.77,-2),(1.31,0),(1.62,-3),(1.91,0),(2.5,-3)])
    assert len(y)==N==3062400 and np.isfinite(y).all()
    print('Peak %.3f dBFS'%db(abs(y).max()))
    assert db(abs(y).max())< -1.5
    pcm=np.rint(y*32768).astype('<i2')
    # Film time differs from movement by exactly 182400 samples after dusk.
    for a,b in [(0,14.2),(17.15,44.),(46.88,47.135),(52.5,60)]:
        i,j=sample(a),sample(b)
        d=0 if a==0 else EXTRA
        assert np.array_equal(pcm[i+d:j+d],old[i:j]*32768),(a,b)
    print('Old PCM exact through 14.20, across the catch and through the beech click.')
    print('T tear 24.55, catch 26.25, click 50.80, sample %d.'%(sample(CLICK)+EXTRA))
    path=ROOT/'rough2.wav'
    with wave.open(str(path),'wb') as f:
        f.setparams((2,2,RATE,0,'NONE','not compressed'))
        f.writeframes(pcm.tobytes())
    assert np.array_equal(read(path)*32768,pcm)
    cmd=['ffmpeg','-hide_banner','-nostats','-threads','1','-filter_threads','1','-i',str(path),
         '-af','ebur128=peak=true:framelog=verbose','-f','null','-']
    stats=subprocess.run(cmd,capture_output=True,check=True).stderr.decode(errors='replace').split('Summary:')[-1]
    loud=float(stats.split('I:')[-1].split()[0])
    true=float(stats.split('Peak:')[-1].split()[0])
    print('%.3f s, %d Hz stereo, %.1f LUFS, %.1f dBTP'%(N/RATE,RATE,loud,true))
    assert abs(loud+18.1)<.3 and true < -1.5

if __name__=='__main__':
    make()
