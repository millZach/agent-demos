"""Download CC0 textures into /root/work/alice/tex/<id>/.

ph.py <poly haven id> [1k|2k|4k]      diffuse, gl normal, roughness, ao, displacement, metal if present (jpg)
ph.py --search <word>                 list Poly Haven texture ids whose name, tags or categories hold the word
ph.py --acg <ambientCG id> [1K|2K|4K] an ambientCG set
ph.py --hdri <id> [1k|2k]             a Poly Haven HDRI
"""
import sys, os, json, urllib.request, zipfile, io, fcntl
ROOT = '/root/work/alice/tex'
UA = {'User-Agent': 'blender-texture-fetch/1.0'}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()


def save(path, url):
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return
    data = get(url)
    tmp = path + '.part%d' % os.getpid()
    open(tmp, 'wb').write(data)
    os.replace(tmp, path)


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__); return
    if a[0] == '--search':
        w = a[1].lower()
        d = json.loads(get('https://api.polyhaven.com/assets?t=textures'))
        for k, v in sorted(d.items()):
            blob = ' '.join([k, v.get('name', '')] + v.get('tags', []) + v.get('categories', [])).lower()
            if w in blob:
                print(k, '|', ', '.join(v.get('tags', [])[:8]), '|', v.get('dimensions'))
        return
    if a[0] == '--acg':
        i = a[1]; r = a[2] if len(a) > 2 else '2K'
        out = f'{ROOT}/{i}'
        os.makedirs(out, exist_ok=True)
        if not any(r in f for f in os.listdir(out)):
            z = zipfile.ZipFile(io.BytesIO(get(f'https://ambientcg.com/get?file={i}_{r}-JPG.zip')))
            for n in z.namelist():
                b = os.path.basename(n)
                if b.lower().endswith(('.jpg', '.png')) and 'NormalDX' not in b:
                    open(os.path.join(out, b), 'wb').write(z.read(n))
        print('\n'.join(sorted(os.path.join(out, f) for f in os.listdir(out))))
        return
    if a[0] == '--hdri':
        i = a[1]; r = a[2] if len(a) > 2 else '2k'
        d = json.loads(get(f'https://api.polyhaven.com/files/{i}'))
        out = f'{ROOT}/{i}'; os.makedirs(out, exist_ok=True)
        p = f'{out}/{i}_{r}.hdr'
        save(p, d['hdri'][r]['hdr']['url']); print(p); return
    i = a[0]; r = a[1] if len(a) > 1 else '2k'
    d = json.loads(get(f'https://api.polyhaven.com/files/{i}'))
    out = f'{ROOT}/{i}'; os.makedirs(out, exist_ok=True)
    want = {'Diffuse': 'diff', 'nor_gl': 'nor_gl', 'Rough': 'rough', 'AO': 'ao', 'Displacement': 'disp', 'Metal': 'metal'}
    for key, short in want.items():
        for cand in (key, key.lower(), short):
            if cand in d:
                try:
                    u = d[cand][r]['jpg']['url']
                except KeyError:
                    continue
                p = f'{out}/{i}_{short}_{r}.jpg'
                save(p, u); print(p); break
        else:
            alt = [k for k in d if k.lower().startswith(key.lower()[:4])]
            for k in alt:
                try:
                    u = d[k][r]['jpg']['url']
                except (KeyError, TypeError):
                    continue
                p = f'{out}/{i}_{k.lower()}_{r}.jpg'
                save(p, u); print(p)


main()
