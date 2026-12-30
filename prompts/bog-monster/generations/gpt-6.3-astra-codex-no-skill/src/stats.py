import json
for action in ('Walk','Attack'):
 try:r=json.load(open('work/eval_'+action+'.json'))
 except Exception:continue
 print(action)
 print("floor",[(f['frame'],f['lowest'],f['low']) for f in r if abs(f['low'])>.0006])
 print('mid',[(f['frame'],f['right'],f['worst'][0]) for f in r if f['worst'] and f['worst'][0][1]>22])
 print('min tail',min(f['tail'] for f in r))
 if action=='Walk':print('feet',[(f['frame'], f['feet']) for f in r[:17]])
