"""Fetches the public preview of freesound recordings into in/fs and writes down title, author and licence from each sound's own page (in/fs/info.json). python fetch.py 123 456 ...
Refuses anything that is not CC0 or CC BY."""
import re, html, sys, subprocess, json, os, pathlib, time
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding='utf8', errors='replace'); R = pathlib.Path(__file__).resolve().parent / 'in/fs'; R.mkdir(parents=True, exist_ok=True); J = R / 'info.json'
def get(u, o=None): return subprocess.run(['curl', '-sL', '-m', '60', '-A', 'Mozilla/5.0', *(['-o', str(o)] if o else []), u], capture_output=True).stdout
def one(i):
    for _ in range(3):
        h = get(f'https://freesound.org/s/{i}/').decode('utf8', 'ignore')
        if len(h) > 15000: break
        time.sleep(1.5)
    lic = [a or b for a, b in re.findall(r'creativecommons\.org/(?:(publicdomain/zero/[\d.]+)|(licenses/[a-z+-]+/[\d.]+))', h)]; who = re.search(r'/people/([^/"]+)/sounds/%s/' % i, h); t = re.search(r'<title>\s*(?:Freesound\s*-\s*)?(.*?)</title>', h, re.S); m = None
    for x in re.finditer(r'data-sound-id="(\d+)"[^>]*', h):
        if x[1] == str(i): m = re.search(r'data-mp3="([^"]+)"', x[0]); break
    m = m or re.search(r'data-mp3="([^"]+)"', h); L = lic[0] if lic else '?'
    if not m or not (L.startswith('publicdomain/zero') or L.startswith('licenses/by/')): return i, dict(lic=L, ok=False, title=html.unescape(t[1]).strip() if t else '')
    u = m[1].replace('-lq.mp3', '-hq.mp3'); u = 'https:' + u if u.startswith('//') else u; f = R / f'{i}.mp3'
    if not f.exists() or f.stat().st_size < 2000: get(u, f)
    return i, dict(title=html.unescape(t[1]).strip() if t else '', author=who[1] if who else '', lic=L, ok=True, page=f'https://freesound.org/s/{i}/', size=f.stat().st_size)
if __name__ == '__main__':
    with ThreadPoolExecutor(6) as e: got = list(e.map(one, sys.argv[1:]))
    d = json.loads(J.read_text('utf8')) if J.exists() else {}
    for i, x in got: d[i] = x; print(i, x['lic'], x.get('author'), '|', x['title'][:60], x.get('size'))
    J.write_text(json.dumps(d, indent=1, ensure_ascii=False), 'utf8')
