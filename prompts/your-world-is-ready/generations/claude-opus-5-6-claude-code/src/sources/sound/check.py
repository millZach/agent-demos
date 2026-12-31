import wave,numpy as np,json,pathlib
jobs,notes,second,retried=json.loads(pathlib.Path('.originals/notes.json').read_text())
rows=[]
for (n,d,_),note in zip(jobs,notes,strict=True):
 f=n+'.wav'
 with wave.open(f) as w:
  assert w.getparams()[:4]==(2,2,48000,round(d*48000)),f
  x=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2).astype(float)
 assert len(x)==round(d*48000) and not x[:4800].any(),f
 db=lambda a:20*np.log10(a/32768)
 p=db(np.max(abs(x)));r=db(np.sqrt(np.mean(x*x)))
 t=np.argmax(np.max(abs(x),axis=1))/48000
 take=2 if n in second else 1
 if n in retried and take==1:take='1 of 2'
 if abs(r+30 if d>=8 else p+12)>.15:print('level',f,p,r)
 rows.append(f'| [{f}]({f}) | {d} | {take} | {p:.1f} | {r:.1f} | {t:.3f} | {note} |')
assert len(rows)==38 and len(list(pathlib.Path('.').glob('*.wav')))==38
pathlib.Path('LIST.md').write_text("""# Your World Is Ready — isolated layers

Sound recordings selected by ear, trimmed and gain adjusted. Each file is 48 kHz stereo PCM16 with 100 ms of quiet. The selected take always uses the requested filename. Levels are sample peak and full-file RMS in dBFS across both channels. Peak time gives the loudest sample, which may follow the first contact.

| File | Seconds | Take | Peak | RMS | Peak time (s) | Listening notes |
|---|---:|---:|---:|---:|---:|---|
"""+'\n'.join(rows)+'\n')
print('verified',len(rows))
