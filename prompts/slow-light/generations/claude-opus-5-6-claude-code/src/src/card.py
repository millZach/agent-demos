"""Takes a graphics card only when the first picture starts, not while the scene is still being built, and gives it back when Blender ends.
look.start() calls at_render() when tools/blend_farm.py asks for it (SL_CARD=late). It waits in the farm's own line (`gpu`), so the sharing between projects stays the same."""
import atexit, os, pathlib, subprocess, tempfile, time
held = None
def pick(n=None):
    """Use card n only; without n the program was given its card from outside (`gpu <command>`) and sees no other. Blender may have looked at the cards before this program was given one, and then sees all of them, so the card is found by its place on the bus."""
    import bpy
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices(); all_ = [d for d in p.devices if d.type == "OPTIX"]
    if len(all_) == 1: mine = all_
    elif n is None: raise RuntimeError(f"{len(all_)} cards in sight and none was given to us")
    else:
        q = subprocess.run(["nvidia-smi", "-i", str(n), "--query-gpu=pci.bus_id", "--format=csv,noheader"], capture_output=True, text=True, env={k: v for k, v in os.environ.items() if "VISIBLE" not in k}).stdout.strip(); dom, bus, dev = q.split(":"); place = f"{int(dom, 16):04x}:{int(bus, 16):02x}:{int(dev.split('.')[0], 16):02x}"
        mine = [d for d in all_ if place in d.id.lower()]
        if len(mine) != 1: raise RuntimeError(f"card {n} at {place} not found among {[d.id for d in all_]}")
    for d in p.devices: d.use = any(d.id == m.id and d.type == m.type for m in mine)
    return f"{sum(d.use for d in p.devices)} of {len(all_)} in use: {mine[0].id}"
def release():
    global held
    if held: (held[0] / "done").touch(); held = None
def take(*_):
    global held
    if held: return
    d = pathlib.Path(tempfile.mkdtemp(prefix="card-")); t = time.time(); hold = f"echo $CUDA_VISIBLE_DEVICES > {d}/n.part; mv {d}/n.part {d}/n; while [ ! -e {d}/done ] && kill -0 {os.getpid()} 2>/dev/null; do sleep .2; done; rm -rf {d}"
    q = subprocess.Popen(["gpu", "bash", "-c", hold], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True); held = (d, q); atexit.register(release)
    while not (d / "n").exists():
        if q.poll() is not None: raise RuntimeError("the line for the cards refused us")
        time.sleep(.1)
    n = (d / "n").read_text().strip(); os.environ["CUDA_VISIBLE_DEVICES"] = os.environ["NVIDIA_VISIBLE_DEVICES"] = n; print(f"[card] card {n} after {time.time() - t:.0f} s in line, {pick(n)}", flush=True)
def at_render():
    import bpy
    h = bpy.app.handlers.render_init
    if not any(getattr(f, "__name__", "") == "take_card" for f in h):
        @bpy.app.handlers.persistent
        def take_card(*a): take()
        h.append(take_card)
