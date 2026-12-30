import sys,re
for ln in open('checks/audit.log'):
    if 'hands ' in ln and not ln.strip().endswith('.'):print(ln.strip())
    if not ln.startswith('gait'):continue
    pairs=re.split(r' (\d+/\d+) ',ln.strip())
    print(ln.split()[1],*(k+'='+str(sum(map(int,re.findall(':(\\d+)',v)))) for k,v in zip(pairs[1::2],pairs[2::2]) if v!='.'))
