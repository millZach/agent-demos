"""Original score cut only from the saved, isolated Sound instrument performances.
Times and note names refer to concert pitch. No oscillator, synthetic reverb or loop.
"""
from edit import *
import csv

M=ROOT/'music'
M.mkdir(exist_ok=True)
# Source, measured pitch in Hz, in/out, attack, natural band limit, mic balance
sources={
 'pan':('m_pan_r',292.9,.004,3.97,.005,5900,-.06),
 'steel':('m_touch_r',196.1,.0,4.53,.004,5000,.08),
 'short':('m_pluck',218.6,.218,.989,.002,6100,-.17),
 'soft':('m_pluck',218.1,1.94,2.74,.006,5400,-.14),
 'bow':('a10_string',295.35,.058,3.57,.057,6600,.14),
 'alto':('m_viola',220.8,.188,3.95,.049,5300,-.10),
 'bass':('m_cello',146.7,.177,5.97,.102,4000,-.18),
 'silk':('m_mute',743.6,.164,3.48,.107,5400,.20),
 's1':('m_spicc',294,.292,1.12,.009,6500,.14),
 's2':('m_spicc',294.5,1.18,2.05,.016,5700,.13),
 's3':('m_spicc',294.3,2.172,3.0,.012,6100,.14),
 's4':('m_spicc',295,3.115,4.042,.009,5500,.12),
}
clips={ins:fs(read(f),a,b) for ins,(f,hz,a,b,*_) in sources.items()}
notes=['D4','E4','B3','F#4']
def freq(note):
    offset={'D':-7,'E':-5,'B':2,'F#':-3,'A':0,'G':-2}[note[:-1]]
    return 440*2**((offset+12*(int(note[-1])-4))/12)
def voice(ins,note,d,attack=None,release=None,trim=0):
    f,hz,a,b,at,hi,pan=sources[ins]
    ratio=freq(note)/hz
    v=clips[ins][sample(trim):][:sample((d+.02)*ratio)]
    # Tone before transposition, preserving the actual finger or bow.
    v=scale(tone(fades(v.copy(),.001,.009),57,min(hi,18900/ratio)),ratio)
    v=v[:sample(d)]
    if attack is None:attack=at
    if release is None:
        if ins in ('bow','alto','silk','bass'):release=min(.83,d*.40)
        else:release=min(.38,d*.29)
    v=fades(v,attack,release)
    if ins in ('bow','alto','silk','bass') or ins.startswith('s'):
        # Soften the close mic's nasal edge, keep bow grain and a longer release.
        v=tone(v,70,2950 if ins.startswith('s') else 3230)
        v=env(v,[(0,-1.2),(d*.32,0),(d*.79,-.4),(d,-1.6)])
        v=fades(v,.002,.002)
    v*=np.array([1-pan,1+pan])
    return gain(v,-19-db(meter(v,.035).max()))

log=[]
versions=['01_pockets','02_skylight','03_hopscotch']
def score(idx):
    version=versions[idx]
    z=np.zeros((sample(60),2))
    lead=[]
    def play(t,ins,note,d,lev,**kwargs):
        v=voice(ins,note,d,**kwargs)
        add(z,v,t,lev)
        return v
    def motif(start,group,time,inst,durations,levels):
        for j,(dt,ins,d,lev,note) in enumerate(zip(time,inst,durations,levels,notes)):
            t=start+dt
            kw={'trim':(.071,.106,.048,.082)[j]} if ins in ('bow','alto') else {}
            if start==47 and j==0:kw.update(attack=.302,trim=.08)
            if start==17 and j==3:kw.update(release=.003,attack=.071,trim=.15)
            v=play(t,ins,note,d,lev,**kw)
            if start==2:lead.append(v.copy())
            log.append([version,group,note,ins,f'{t:.3f}',sample(t)])
    normal=[0,.375,.75,1.5]
    long=[0,.75,1.5,3]
    # Each version has a different player, touch, low line, breathing and articulation.
    if idx==0:
        motif(2,'opening',normal,['pan','pan','steel','pan'],[.70,.79,1.12,1.51],[0,-2,-1,-.5])
        play(2.739,'short','D3',.67,-9)
        play(3.455,'alto','A3',1.65,-14,attack=.26,release=.55)
        play(3.865,'soft','A3',.50,-9)
        play(4.628,'short','D3',.44,-8)
        play(5,'bass','D3',2.63,-9,attack=.28,release=.64)
        play(5.756,'soft','A3',.49,-7)
        play(6.512,'short','B3',.46,-7)
        play(7.245,'soft','A3',.61,-8)
        motif(8,'reply',long,['s1','s3','alto','bow'],[.68,.69,1.46,1.15],[-4,-5,-4,-5])
        play(7.82,'alto','A3',1.69,-14,attack=.24,release=.47)
        play(8.02,'short','D3',.65,-8)
        play(9.49,'short','G3',.59,-7)
        play(10.64,'soft','A3',.56,-10)
        play(10.75,'bass','D3',1.22,-10,attack=.22)
        play(14,'short','D3',.64,-11)
        play(17,'bass','D3',3.75,-9,attack=.34,release=.003)
        play(17.75,'pan','B3',1.26,-6)
        play(18.51,'alto','A3',2.24,-9,attack=.22,release=.003)
        play(47.15,'bass','D3',3.05,-10,attack=.27)
        play(48.40,'alto','A3',1.86,-12,attack=.21)
        play(49.64,'pan','A3',1.12,-10)
        play(48.49,'soft','A3',.57,-7)
        play(49.26,'short','D3',.53,-8)
        play(50.39,'soft','A3',.60,-9)
        play(51.51,'short','B3',.6,-11)
        play(52.25,'pan','A3',1.18,-9)
        play(53,'short','D3',.76,-9)
        play(54.45,'alto','A3',1.33,-13,attack=.18)
        play(54.58,'pan','F#4',1.15,-10)
        end=['s2','s4','alto','bow']
    elif idx==1:
        motif(2,'opening',normal,['steel','steel','steel','steel'],[.80,.72,1.12,1.58],[-.8,-2.7,-1,-2])
        play(2.05,'bass','D3',3.02,-12,attack=.51)
        play(3.49,'silk','F#5',1.71,-15,attack=.32,release=.62)
        play(5,'bass','D3',3.17,-11,attack=.29,trim=.29)
        play(5.39,'steel','A3',1.36,-8)
        play(7.62,'pan','A3',1.26,-10)
        play(5.51,'alto','A3',2.3,-10,attack=.45,release=.51)
        play(6.55,'pan','D4',1.31,-9)
        motif(8,'reply',long,['bow','bow','alto','bow'],[.90,.89,1.59,1.27],[-3,-4,-3,-4.5])
        play(8,'bass','D3',2.88,-11,attack=.27)
        play(9.52,'silk','B4',1.30,-15,attack=.25)
        play(10.92,'alto','A3',1.03,-10,attack=.22)
        play(13.94,'alto','D3',.72,-13,attack=.17)
        play(17,'bass','D3',3.75,-10,attack=.43,release=.003)
        play(17.045,'steel','D4',1.16,-8)
        play(17.71,'alto','A3',3.04,-9,attack=.61,release=.003)
        play(18.54,'silk','F#5',2.21,-10,attack=.57,release=.003)
        play(47.08,'bass','D3',3.04,-10,attack=.55)
        play(48.50,'silk','F#5',1.6,-14,attack=.34)
        play(49.32,'alto','A3',3.57,-11,attack=.33,release=.7)
        play(50.37,'silk','F#5',1.88,-14,attack=.33,release=.65)
        play(51.54,'steel','D4',1.82,-11)
        play(53.01,'bass','D3',2.90,-12,attack=.43,release=.73)
        play(54.41,'silk','F#5',1.51,-16,attack=.36,release=.72)
        end=['bow','bow','alto','bow']
    else:
        motif(2,'opening',normal,['pan','steel','pan','steel'],[.55,.6,.78,1.18],[-1,-3,-2,-1])
        for j,t in enumerate([2,2.375,2.75,3.5]):
            play(t+.008,'short',notes[j],.31 if j<3 else .58,-5 if j!=1 else -7)
        play(3.87,'s3','D4',.43,-7)
        play(4.61,'s1','A3',.4,-8)
        play(5,'bass','D3',2.55,-12,attack=.37,release=.48)
        for j,(t,pit) in enumerate([(5.36,'D3'),(5.75,'A3'),(6.47,'D3'),(7.25,'A3')]):
            play(t,'soft' if j%2 else 'short',pit,.4,-6 if j%2 else -7)
        motif(8,'reply',long,['s3','s1','s4','s2'],[.62,.62,.79,.70],[-1,-3,-2,-3])
        play(8.38,'short','D3',.42,-7)
        play(9.135,'soft','A3',.44,-8)
        play(9.885,'short','G3',.62,-7)
        play(10.635,'soft','A3',.44,-9)
        play(11.375,'short','D3',.54,-8)
        play(14,'soft','A3',.57,-12)
        play(17,'short','D3',.72,-5)
        play(17.37,'soft','A3',.61,-6)
        play(17.75,'bass','G3',1.0,-10,attack=.16)
        play(18.51,'bass','D3',2.24,-8,attack=.22,release=.003)
        play(18.51,'pan','F#4',1.5,-6)
        play(47.38,'short','D3',.60,-6)
        play(48.14,'soft','A3',.50,-7)
        play(48.52,'s1','A3',.48,-9)
        play(49.26,'short','D3',.54,-7)
        play(50.375,'s4','A3',.55,-8)
        play(51.125,'s1','D4',.55,-9)
        play(51.875,'soft','A3',.49,-9)
        play(52.625,'short','D3',.42,-8)
        play(54.51,'soft','D3',.61,-9)
        play(54.52,'pan','F#4',1.20,-9)
        end=['s1','s3','s2','bow']
    motif(17,'flight',normal,['s2' if idx!=1 else 'bow','s4' if idx==2 else 'bow','alto','bow'],
        [.445,.5,.93,2.25],[-4,-3,-3,-1])
    motif(47,'release',normal,['bow','s2' if idx==2 else 'bow','s3' if idx==2 else 'alto','s4' if idx==2 else 'bow'],
        [.57,.49,.90,1.63],[-4,-5,-5,-4] if idx!=2 else [-5,-8,-8,-7])
    for j in range(1,4):
        play(47+normal[j],['pan','steel','pan'][idx],notes[j],[0,.51,.85,1.02][j],[-6,-7,-2.5][idx])
    play(50,'bass','D3',2.8,-8,attack=.25,release=.51,trim=.09)
    motif(53,'last answer',normal,end,[.48,.47,.84,1.425],[-6,-8,-7,-7])
    # Use the exact four opening attacks in this take, two octaves up.
    # A narrow, nearly mono tone survives the small speaker. No added noise.
    for j,(dt,v) in enumerate(zip([0,.300,.600,1.2],lead)):
        a=scale(tone(v,150,4400),4)
        a=np.repeat(a.mean(axis=1)[:,None],2,axis=1)
        a=tone(tone(a,880,2180),870,2040)
        a=fades(a[:sample([.24,.245,.36,.399][j])],.014,.061)
        add(z,gain(a,-19-db(meter(a,.035).max())),57.65+dt,[-17,-15,-14,-16][j])
        log.append([version,'radio',notes[j][:-1]+str(int(notes[j][-1])+2),'opening edit',f'{57.65+dt:.3f}',sample(57.65+dt)])
    # Sharp stop at fibre release. Leave the whole standoff digital black.
    z[sample(47):sample(47.32)]=env(z[sample(47):sample(47.32)],
        [(0,-15),(.12,-8),(.24,-1),(.309,0)])
    z[sample(20.75):sample(47)]=0
    z[sample(56):sample(57.65)]=0
    z[sample(59.25):]=0
    z=pk(z,-6)
    for label,a,b in [('one',2,20.75),('two',47,56),('radio',57.65,59.25),('full',0,60)]:
        save(M/(version+'_'+label+'.wav'),z[sample(a):sample(b)])
    print(version, 'short-term dBFS max by segment', [round(float(db(meter(fs(z,a,b),.1).max())),1) for a,b in [(2,5),(5,8),(8,12),(17,20.75),(47,47.12),(47,50),(50,53),(53,56),(57.65,59.25)]])
if __name__=='__main__':
    for i in range(3):score(i)
    with (M/'notes.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['version','phrase','pitch','instrument_cut','film_second','sample_48k_zero_based'])
        w.writerows(log)
