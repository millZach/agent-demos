import OpenImageIO as o, sys, glob, os
for f in sorted(glob.glob('/root/work/alice/cache/tx/*')):
    b = os.path.basename(f)
    if any(k in b.lower() for k in ('height', 'disp', '_nor', 'bump', 'hnd')):
        s = o.ImageInput.open(f).spec(); print(b[:70], s.width, s.height, s.nchannels, s.format, 'tile', s.tile_width, s.getattribute('oiio:ColorSpace'))
