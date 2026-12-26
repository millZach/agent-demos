"""Downloads the three public-domain scans and trims frame and edge: python originals.py -> looks/<film>-0-original-2048.png"""
import io, os, urllib.request
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
W = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/'
SCANS = {   # address, then the part of the scan that is kept (left, top, right, bottom)
    'starry': (W + 'e/ea/Van_Gogh_-_Starry_Night_-_Google_Art_Project.jpg/3840px-Van_Gogh_-_Starry_Night_-_Google_Art_Project.jpg', (.014, .006, .988, .992)),
    'mona': (W + 'e/ec/Mona_Lisa%2C_by_Leonardo_da_Vinci%2C_from_C2RMF_retouched.jpg/3840px-Mona_Lisa%2C_by_Leonardo_da_Vinci%2C_from_C2RMF_retouched.jpg', (.004, .004, .996, .996)),
    'wave': ('https://images.metmuseum.org/CRDImages/as/original/DP130155.jpg', (.004, .004, .996, .992)),
}
os.makedirs(f'{HERE}/looks', exist_ok=True)
for name, (url, b) in SCANS.items():
    r = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (compatible; art-study-script/1.0)'})
    im = Image.open(io.BytesIO(urllib.request.urlopen(r, timeout=120).read())).convert('RGB'); w, h = im.size
    im = im.crop((int(b[0] * w), int(b[1] * h), int(b[2] * w), int(b[3] * h))); s = 2048 / max(im.size)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    im.save(f'{HERE}/looks/{name}-0-original-2048.png'); print(name, im.size)
