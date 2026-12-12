"""Batch player. Project reference points for lens effects in the finishing pass."""
def frames_from_string(x):
    for part in x.split(','):
        if '-' in part:
            z=[int(n) for n in part.split('-')]
            yield from range(z[0],z[1]+1,z[2] if len(z)>2 else 1)
        else:yield int(part)
def project(point):
    v=world_to_camera_view(scene,cam,V(point))
    return [float(v.x),1.-float(v.y),float(v.z)]
def update(frame):
    scene.frame_set(frame)
    tm=fruitanim(frame);figureanim(frame);finaldrops(frame)
    p=action(frame)
    bpy.context.view_layer.update()
    eye=cam.location
    return dict(f=frame,hero=project(orign),sun=project(eye+sunvec*100),lens=project((-34.943,-.103,.592)),flash=project((-34.016,-.107,.437)),chip=project(p),tip=project(p+np.array([.076,0,0])),tail=project(p-np.array([.079,0,0])),time=tm)
if opts.save:
    update(422)
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Sundog.blend'),compress=True)
started=time.perf_counter()
for index,frame in enumerate(frames_from_string(opts.frames)):
    file=folder/('%04d.png'%frame)
    if opts.skip and file.exists() and file.stat().st_size>100:continue
    t0=time.perf_counter()
    meta=update(frame)
    scene.render.filepath=str(file)
    if opts.bench:
        scene.cycles.samples=opts.samples
    bpy.ops.render.render(write_still=True)
    meta['elapsed']=time.perf_counter()-t0
    meta['samples']=scene.cycles.samples
    with open(file.with_suffix('.json'),'w') as fp:json.dump(meta,fp)
    print('TAKE %04d - %.3f s - total %.2f s'%(frame,meta['elapsed'],time.perf_counter()-started),flush=True)
print('RENDER END',flush=True)

