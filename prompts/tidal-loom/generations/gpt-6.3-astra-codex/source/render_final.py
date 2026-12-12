import bpy
def gpu():
    prefs=bpy.context.preferences.addons['cycles'].preferences
    for api in ['OPTIX','CUDA','HIP','METAL','ONEAPI']:
        try:
            prefs.compute_device_type=api
            prefs.refresh_devices()
        except Exception:continue
        cards=[d for d in prefs.devices if d.type==api]
        if cards:
            for d in prefs.devices:d.use=d.id==cards[0].id
            print("CYCLES DEVICE",api,cards[0].name,"GPU DENOISING",flush=True)
            return api
    raise RuntimeError('No compatible graphics card')
def setup(scene,api,w=1080,spp=40):
    r=scene.render
    r.engine='CYCLES'
    c=scene.cycles
    c.device='GPU'
    c.samples=spp
    c.use_adaptive_sampling=spp>12
    c.adaptive_threshold=.019
    c.adaptive_min_samples=12
    c.use_denoising=True
    c.denoiser='OPENIMAGEDENOISE'
    c.denoising_prefilter='ACCURATE'
    c.denoising_input_passes='RGB_ALBEDO_NORMAL'
    c.denoising_use_gpu=True
    c.max_bounces=3
    c.diffuse_bounces=1
    c.glossy_bounces=3
    c.transmission_bounces=1
    c.caustics_reflective=False
    c.caustics_refractive=False
    c.sample_clamp_indirect=16.
    c.blur_glossy=.12
    c.use_animated_seed=False
    r.resolution_x=w
    r.resolution_y=int(w*1.25)
    r.resolution_percentage=100
    r.use_persistent_data=True
    r.use_motion_blur=False
    r.fps=30
    r.fps_base=1
    r.film_transparent=False
    r.image_settings.file_format='PNG'
    r.image_settings.color_mode='RGB'
    r.image_settings.color_depth='8'
    r.image_settings.compression=20
    r.use_file_extension=True
    r.use_compositing=True
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - Medium High Contrast'
    scene.view_settings.exposure=.12
import os,sys,struct,zlib,hashlib,argparse,traceback,time
from pathlib import Path
def tag(frame,w,spp):
    return ('LoomFrame\x00%s:%04d:%d:%d'%(version,frame,w,spp)).encode()
def chunk(name,body):
    return struct.pack('>I',len(body))+name+body+struct.pack('>I',zlib.crc32(name+body))
def neutral_png(raw):
    """Remove Blender's File, Date and ancillary text while preserving the IDAT stream."""
    off=8; keep=[raw[:8]]
    if raw[:8]!=b'\x89PNG\r\n\x1a\n':raise ValueError('Unexpected PNG signature')
    while off<len(raw):
        size,name=struct.unpack_from('>I4s',raw,off)
        end=off+12+size
        if end>len(raw):raise ValueError('Incomplete PNG chunk')
        if name not in {b'tEXt',b'iTXt',b'zTXt',b'eXIf'} or (name==b'tEXt' and raw[off+8:off+8+size].startswith(b'LoomFrame\x00')):
            keep.append(raw[off:end])
        off=end
    return b''.join(keep)
def valid(path,frame,w,spp):
    """Accept only a complete, decodable frame at this quality from this build."""
    try:
        if not path.is_file() or not 100<path.stat().st_size<16_000_000:return False
        raw=path.read_bytes()
        if raw[:8]!=b'\x89PNG\r\n\x1a\n':return False
        off=8; stamped=False; dim=False; compressed=bytearray()
        h=w*5//4
        while off<len(raw):
            size,name=struct.unpack_from('>I4s',raw,off)
            body=raw[off+8:off+8+size]
            if zlib.crc32(name+body)!=struct.unpack_from('>I',raw,off+size+8)[0]:return False
            off+=12+size
            if name==b'IHDR':
                if dim or struct.unpack('>IIBBBBB',body)!=(w,h,8,2,0,0,0):return False
                dim=True
            if name in {b'tEXt',b'iTXt',b'zTXt',b'eXIf'}:
                if name!=b'tEXt' or body!=tag(frame,w,spp) or stamped:return False
                stamped=True
            if name==b'IDAT':compressed.extend(body)
            if name==b'IEND':
                if not (stamped and dim and size==0 and off==len(raw)):return False
                n=h*(1+3*w)
                dec=zlib.decompressobj()
                scan=dec.decompress(bytes(compressed),n+1)
                return dec.eof and not dec.unused_data and len(scan)==n and max(scan[::1+3*w])<=4
    except (OSError,ValueError,zlib.error,struct.error):return False
    return False
def render(preview=False):
    global version
    parser=argparse.ArgumentParser()
    parser.add_argument('--start',type=int,required=True)
    parser.add_argument('--end',type=int,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--select',help='Subset for isolated test stills, e.g. 1,151,401')
    argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    opt=parser.parse_args(argv)
    if not 1<=opt.start<=opt.end<=900:parser.error('Expected 1 <= start <= end <= 900')
    requested=range(opt.start,opt.end+1)
    if opt.select:
        shots=sorted(set(map(int,opt.select.split(','))))
        if not shots or any(f not in requested for f in shots):parser.error('Invalid subset')
        requested=shots
    if not bpy.app.background:raise RuntimeError('Render in background mode')
    sc=bpy.context.scene
    api=gpu()
    w,spp=(432,8) if preview else (1080,64)
    setup(sc,api,w,spp)
    sc.frame_start=1;sc.frame_end=900;sc.frame_step=1
    sc.render.use_border=False
    sc.render.use_sequencer=False
    sc.render.use_stamp=False
    sc.render.use_stamp_filename=False
    sc.render.use_file_extension=True
    sc.render.use_placeholder=False
    sc.render.use_overwrite=True
    sc.render.threads_mode='FIXED';sc.render.threads=4
    sc.view_layers[0].cycles.use_denoising=True
    act=bpy.data.texts['loom.py'].as_string()
    version=hashlib.sha256((act+sc['variant']).encode()).hexdigest()[:20]
    for im in bpy.data.images:
        if im.source=='FILE' and not im.packed_file:raise RuntimeError('Unpacked texture '+im.name)
    print('Packed textures verified | scene',version,'|',w,'x',sc.render.resolution_y,'| denoiser',sc.cycles.denoiser,'GPU',sc.cycles.denoising_use_gpu,flush=True)
    exec(compile(act,'loom.py','exec'),{})
    out=opt.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    for f in requested:
        path=out/f'frame_{f:04d}.png'
        if valid(path,f,w,spp):
            print(f'SKIP valid {path.name}',flush=True)
            continue
        if path.exists():print('REPLACE invalid',path.name,flush=True)
        tmp=out/f'.{path.stem}.{os.getpid()}.png'
        start=time.monotonic()
        sc.frame_set(f)
        sc.render.filepath=str(tmp)
        status=bpy.ops.render.render(write_still=True)
        if 'FINISHED' not in status:raise RuntimeError('Cycles did not finish '+path.name)
        data=neutral_png(tmp.read_bytes())
        if data[-8:-4]!=b'IEND':raise RuntimeError('PNG was interrupted')
        tmp.write_bytes(data[:-12]+chunk(b'tEXt',tag(f,w,spp))+data[-12:])
        if not valid(tmp,f,w,spp):raise RuntimeError('Invalid output for '+path.name)
        os.replace(tmp,path)
        print(f'VALIDATED {path.name} seconds={time.monotonic()-start:.3f}',flush=True)
if __name__=='__main__':
    try: render()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
