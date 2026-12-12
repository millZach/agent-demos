"""Read the Cycles timers written next to the actual frames."""
from pathlib import Path
import json,sys,statistics,numpy as np
for directory in sys.argv[1:]:
    path=Path(directory)
    files=sorted(path.glob('*.json'))
    timings={int(f.stem):json.loads(f.read_text()) for f in files}
    sections=[('Opening',1,90),('Reflection',91,180),('Tracking',181,340),('Fracture',341,420),('Scatter',421,470),('Hold',471,600)]
    est=0.;reports=[]
    for name,start,end in sections:
        t=[x['elapsed'] for f,x in timings.items() if start<=f<=end]
        if not t:continue
        avg=statistics.mean(t)
        est+=avg*(end-start+1)
        reports.append(dict(section=name,count=len(t),mean=round(avg,3),p90=round(np.percentile(t,90),3),worst=round(max(t),3)))
    out=dict(directory=directory,samples=sorted(set(x['samples'] for x in timings.values())),sections=reports,frames=len(timings),
             elapsed=sum(x['elapsed'] for x in timings.values()),estimate_secs=round(est,1),
             projected_minutes=round(est/60,2),seconds_per_frame=round(est/600,3))
    print(json.dumps(out,indent=2))
    Path(str(path.name)+'-timings.json').write_text(json.dumps(out,indent=2))

