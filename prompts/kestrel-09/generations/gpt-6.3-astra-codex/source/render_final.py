import bpy, sys, time, os, argparse
from pathlib import Path
def gpu(s):
    p=bpy.context.preferences.addons["cycles"].preferences
    for backend in ('OPTIX','CUDA','HIP','METAL','ONEAPI'):
        try:
            p.compute_device_type=backend
            p.refresh_devices()
            devices=[d for d in p.devices if d.type==backend]
            if not devices:continue
            for d in p.devices:d.use=d in devices
            s.render.engine='CYCLES';c=s.cycles;c.device='GPU'
            c.use_denoising=True;c.denoising_use_gpu=True
            c.denoiser='OPTIX' if backend=='OPTIX' else 'OPENIMAGEDENOISE'
            print('RENDER DEVICE:',c.device,backend,[d.name for d in devices], 'DENOISER:',c.denoiser,flush=True)
            return
        except TypeError:continue
    print('STOP. No supported graphics card for Cycles.',flush=True)
    os._exit(2)
def quality(s,w=1080,h=1350,samples=96):
    s.render.engine='CYCLES'
    r=s.render;c=s.cycles
    s.frame_start=1;s.frame_end=900;s.frame_step=1
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.view_settings.exposure=0;s.view_settings.gamma=1
    r.pixel_aspect_x=1;r.pixel_aspect_y=1
    r.use_border=False;r.use_crop_to_border=False
    r.use_file_extension=True;r.use_sequencer=False;r.use_simplify=False
    r.use_stamp=False;r.use_multiview=False
    r.dither_intensity=1
    c.device='GPU';c.use_denoising=True;c.denoising_use_gpu=True
    c.denoising_input_passes='RGB_ALBEDO_NORMAL';c.use_light_tree=True
    c.sample_clamp_direct=0;c.volume_bounces=0;c.blur_glossy=1
    c.time_limit=0;c.use_preview_denoising=False
    r.resolution_x=w;r.resolution_y=h;r.resolution_percentage=100
    r.fps=30;r.fps_base=1;r.image_settings.file_format='PNG';r.image_settings.color_mode='RGB';r.image_settings.color_depth='8';r.image_settings.compression=18
    r.use_compositing=True;r.film_transparent=False;r.use_persistent_data=True
    c.samples=samples;c.max_bounces=5 if samples>=12 else 2;c.diffuse_bounces=3 if samples>=12 else 1;c.glossy_bounces=3;c.transmission_bounces=5;c.transparent_max_bounces=8
    c.sample_clamp_indirect=4;c.use_adaptive_sampling=samples>12;c.adaptive_threshold=.017;c.adaptive_min_samples=16
    c.use_auto_tile=False;c.use_animated_seed=False;c.seed=13
    c.caustics_reflective=False;c.caustics_refractive=False
    r.use_motion_blur=samples>=48;r.motion_blur_shutter=.148;r.motion_blur_position='CENTER'
def shot(f):
    return 1 if f<=240 or f>=751 else 3 if f<=360 else 4 if f<=480 else 5 if f<=600 else 6
def stage(s,k):
    for coll in bpy.context.view_layer.layer_collection.children:
        if coll.name[:2].isdigit():
            value=int(coll.name[:2])!=k
            if coll.exclude!=value:coll.exclude=value
def checkmem():
    f=Path('/proc/meminfo')
    if f.exists():
        mem=int(f.read_text().split('MemAvailable:')[1].split()[0])//1024
        if mem<840:raise MemoryError('Paused at '+str(mem)+' MiB available')
        return mem
def render(s,path):
    now=time.perf_counter()
    s.render.filepath=str(Path(path).resolve())
    bpy.ops.render.render(write_still=True)
    print('TIME',path,round(time.perf_counter()-now,3),'s free MiB',checkmem(),flush=True)
def prepare(s,f):
    stage(s,shot(f))
    s.frame_set(f)
    markers=[m for m in s.timeline_markers if m.camera and m.frame<=f]
    if markers:s.camera=max(markers,key=lambda m:m.frame).camera
    assert s.camera and s.camera.name[0:2].isdigit()
    checkmem()
def run():
    parser=argparse.ArgumentParser()
    parser.add_argument('--start',type=int,required=True)
    parser.add_argument('--end',type=int,required=True)
    parser.add_argument('--out',type=Path,required=True)
    a=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if not 1<=a.start<=a.end<=900:raise ValueError('Need an inclusive range within 1–900')
    s=bpy.context.scene
    gpu(s);quality(s)
    a.out.mkdir(parents=True,exist_ok=True)
    for f in range(a.start,a.end+1):
        target=a.out/f'frame_{f:04d}.png'
        if target.exists():
            print('SKIP',target,flush=True);continue
        prepare(s,f)
        tmp=target.with_suffix('.partial.png')
        render(s,tmp)
        tmp.replace(target)
if __name__=='__main__':
    try:run()
    except BaseException:
        import traceback
        traceback.print_exc();sys.stdout.flush();sys.stderr.flush();os._exit(1)
