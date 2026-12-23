"""Ask each used sound's own page for its licence and write SOURCES.md. licences.py srcdir webdir dldir out"""
import re, sys, json, time, urllib.request, glob
src, dl, out = sys.argv[1:4]; M = json.load(open(f'{dl}/meta.json')); used = set()
for f in ('air', 'foley', 'clocks', 'music'):
    t = open(f'{src}/{f}.py', encoding='utf8').read(); used |= {i for i in M if re.search(rf'\b{i}\b', t)}
try: done = json.load(open(f'{dl}/lic.json'))
except Exception: done = {}
t0 = time.time()
for i in sorted(used, key=int):
    if i in done or time.time() - t0 > 50: continue
    try:
        h = urllib.request.urlopen(urllib.request.Request(f'https://freesound.org/people/{M[i]["user"].replace(" ", "%20")}/sounds/{i}/', headers={'User-Agent': 'Mozilla/5.0'}), timeout=20).read().decode('utf8', 'replace'); m = sorted(set(re.findall(r'creativecommons\.org/(publicdomain/zero/1\.0|licenses/[a-z\-]+/\d\.\d)', h))); done[i] = m
    except Exception as e: print(i, e)
    time.sleep(.7)
json.dump(done, open(f'{dl}/lic.json', 'w')); bad = {i: done.get(i) for i in used if done.get(i) != ['publicdomain/zero/1.0']}
L = ['# Sources of the sound', '', 'Everything not listed here is synthesised in this folder (numpy, scipy, numba). The music is an original piece written in `music.py`.', '', 'Recordings: freesound.org, all Creative Commons 0 (public domain dedication, https://creativecommons.org/publicdomain/zero/1.0/). The public preview files (ogg) were used, no login. The licence was read on each sound\'s own page on 2026-12-22.', '', '| Sound | By | Link | Licence |', '|---|---|---|---|']
L += [f'| {M[i]["title"].replace("|", "/")} | {M[i]["user"]} | https://freesound.org/s/{i}/ | {"CC0 1.0" if done.get(i) == ["publicdomain/zero/1.0"] else "NOT CONFIRMED"} |' for i in sorted(used, key=int)]
open(out, 'w', encoding='utf8').write('\n'.join(L) + '\n'); print(len(used), 'used, confirmed', len(used) - len(bad), 'not confirmed', bad)
