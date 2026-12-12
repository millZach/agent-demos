"""Download unmodified recordings from the two CC0 sample collections."""
from pathlib import Path
import hashlib,subprocess,urllib.parse
sources=Path("sources")
sources.mkdir(exist_ok=True)
credits="""UNDERTOW  /  THE TIDAL LOOM

All instrumental parts composed and sequenced for this film. Every sound comes
from recorded instrument samples by Versilian Studios LLC and contributors.
Recordings are trimmed, tuned, resampled, layered, enveloped, filtered and
spatially processed. No backing tracks. All visual assets are procedural.

The Versilian Community Sample Library (VCSL)
https://github.com/sgossner/VCSL
VS Chamber Orchestra 2 Community Edition (VSCO 2 CE)
https://versilian-studios.com/vsco-community/
https://github.com/sgossner/VSCO-2-CE

Sam Gossner / Versilian Studios, CC0 1.0 Universal
https://creativecommons.org/publicdomain/zero/1.0/
The two LICENSE files are copied alongside the samples below. The links
include the precise revision of each license and source recording.
"""
for line in Path('sources.txt').read_text().splitlines():
    name,project,version,path=line.split('|')
    url='https://raw.githubusercontent.com/sgossner/'+project+'/'+version+'/'+urllib.parse.quote(path)
    f=sources/name
    if not f.exists() or f.stat().st_size<1024:
        print(name,flush=True)
        subprocess.run(['curl','-fLsS','--retry','2','--max-time','25',url,'-o',str(f)],check=True)
    if name.endswith('.wav'):assert f.read_bytes()[:4]==b'RIFF',name
    credits+='\n'+str(f)+'\n'+url+'\nSHA256 '+hashlib.sha256(f.read_bytes()).hexdigest()+'\n'
Path('credits.txt').write_text(credits)
