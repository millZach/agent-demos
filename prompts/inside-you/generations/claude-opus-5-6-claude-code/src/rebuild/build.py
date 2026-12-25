"""build.py [-j jobs] [-m GB] [-n] [step ...]: works out everything the film needs from nothing. No card needed, except the steps marked CARD.
   Runs steps side by side while processor threads and memory allow. A finished step leaves tmp/done/<step>; calling it again goes on where it stopped. -n only shows the plan. Named steps: only these and what they need.
   Log of every step: tmp/log/<step>.log"""
import argparse, glob, os, subprocess, sys, threading, time
R = '/root/work/insideyou'; P = f'{R}/.venv/bin/python'; os.chdir(R)
a = argparse.ArgumentParser(); a.add_argument('-j', type=int, default=8); a.add_argument('-m', type=float, default=0); a.add_argument('-n', action='store_true'); a.add_argument('step', nargs='*'); a = a.parse_args()
S = {}
def step(name, where, cmd, needs='', gb=2, out='', least=1, cores=4):
    """out: files (space between, * allowed) that must exist afterwards, at least `least` bytes each"""
    S[name] = dict(where=where, cmd=cmd.replace('PY ', P + ' '), needs=needs.split(), gb=gb, out=out.split(), least=least, cores=cores)
# ---- neuron ----
step('n_surface', 'neuron', 'PY surface.py skeleton.npz surface2.npz 0.34 6 && PY turn_spines.py surface2.npz skeleton.npz', gb=3, out='surface2.npz', least=5e7, cores=6)
step('n_fibres', 'neuron', 'PY fibres.py skeleton.npz surface2.npz fibres.npz', 'n_surface', 2, 'fibres.npz fibres_shade.npy', 1e5, 2)
step('n_scene', 'neuron', 'blender -b --factory-startup -t 8 --python-exit-code 3 -P scene.py -- surface2.npz skeleton.npz neuron.blend', 'n_fibres', 4, 'neuron.blend', 5e7)
# ---- the bump of the first look: places and shapes the film takes over ----
step('mol', 'spine', 'PY molecule.py', '', 3, ' '.join(f'tmp/mol/{m}_fine.npz' for m in 'ampar glud2 cav21 eaat aldolase calbindin camkii ribosome actin'.split()), 1e4)
step('vesicle', 'spine', 'PY vesicle.py', 'mol', 2, 'tmp/mol/vesicle_fine.npz tmp/mol/vesicle_lumen_fine.npz', 1e4)
WEB = 'neuron_membrane neuron_cytosol axon_membrane axon_cytosol glia_membrane glia_cytosol er_membrane er_lumen mito_outer mito_inner mito_matrix microtubules psd release_zone'
step('sp_web', 'spine', 'PY build.py web', '', 4, ' '.join(f'tmp/web/{l}.npz' for l in WEB.split()), 1e4, 6)
step('sp_fine', 'spine', 'PY build.py fine psd zone', '', 3, 'tmp/fine/*.npz', 1e4)
step('sp_ves', 'spine', 'PY place.py vesicles', 'sp_web', 2, 'tmp/inst/vesicles.npy')
step('sp_place', 'spine', 'PY place.py ribosomes && PY place.py channels transporters receptors && PY place.py actin && PY place.py slab ends && PY place.py proteins', 'sp_ves', 3, ' '.join(f'tmp/inst/{f}.npy' for f in 'ampa_receptors bridges calcium_channels transporters ribosomes actin slab_a slab_b aldolase calbindin camkii'.split()))
step('sp_cut', 'spine', 'PY cut.py mix cut -0.1 0 0 1 0 0', 'sp_place sp_fine vesicle', 3, 'tmp/cut/neuron_membrane.npz tmp/cut/vesicle_cut.npz tmp/cut/actin.npy')
# ---- molecules of the membrane and of the mitochondrion ----
step('lipids', 'membrane', 'PY lipids.py', '', 1, 'tmp/mol/tail_5_fine.npz tmp/mol/cholesterol_fine.npz tmp/mol/glycan_3_fine.npz', 1e3)
step('mproteins', 'membrane', 'PY proteins.py ampar_open ampar_closed cav21 spectrin actin cytosol_large cytosol_small', '', 3, ' '.join(f'tmp/mol/{m}_fine.npz' for m in 'ampar_open ampar_closed cav21 spectrin cytosol_large cytosol_small'.split()), 1e4)
MITO = 'atp_stator atp_rotor respirasome complex2 vdac tom ribosome hsp60 gdh mdh citsyn fumarase aconitase pdc cytc'
step('mito_mol', 'mito', 'PY proteins.py out/prot && PY extras.py out/prot', '', 4, ' '.join(f'out/prot/{m}.npz' for m in MITO.split()), 1e3, 8)
# ---- scene "membrane" ----
step('m_surf', 'film/membrane', 'PY surf.py', '', 4, 'tmp/surf.npz', 1e5)
step('m_receptor', 'film/membrane', 'PY receptor.py 200', '', 2, 'tmp/receptor.npz', 1e4)
step('m_proteins', 'film/membrane', 'PY place.py proteins', 'm_surf m_receptor mproteins mol sp_cut', 2, 'tmp/proteins.npz')
step('m_flow', 'film/membrane', 'PY flow.py', 'm_proteins', 3, 'tmp/flow.npz')
step('m_lipids', 'film/membrane', 'PY place.py lipids core', 'm_proteins lipids', 4, 'tmp/lipids.npz tmp/core.npz')
step('m_crowd', 'film/membrane', 'PY crowd.py', 'm_lipids m_flow', 3, 'tmp/crowd.npz tmp/cut.json')
step('m_rest', 'film/membrane', 'PY place.py rest small pairs', 'm_crowd', 3, 'tmp/rest.npz tmp/pairs.npz tmp/messenger.npz tmp/slab.json')
# ---- the long twig ----
for l, gb in dict(neuron=5, hero=3, axon=3, far=3, glia=3, er=4, heroer=3, mito=2, microtubules=1, synapse=3).items():
    step('t_' + l, 'film/spine', f'PY build_long.py {l}', 'n_fibres', gb, {'neuron': 'mesh/neuron_membrane.npz mesh/neuron_cytosol.npz', 'hero': 'mesh/hero_membrane.npz mesh/hero_cytosol.npz', 'axon': 'mesh/axon_membrane.npz mesh/axon_cytosol.npz', 'far': 'mesh/axon_far.npz mesh/glia_far.npz', 'glia': 'mesh/glia_membrane.npz mesh/glia_cytosol.npz', 'er': 'mesh/er_membrane.npz mesh/er_lumen.npz', 'heroer': 'mesh/hero_er_membrane.npz mesh/hero_er_lumen.npz', 'mito': 'mesh/mito_outer.npz mesh/mito_inner.npz mesh/mito_matrix.npz', 'microtubules': 'mesh/microtubules.npz', 'synapse': 'mesh/psd.npz mesh/release_zone.npz'}[l], 1e4, 6)
step('t_split', 'film/spine', 'PY cuts.py split', 't_neuron t_er', 3, 'mesh/rest_membrane.npz mesh/rest_cytosol.npz mesh/rest_er_membrane.npz mesh/rest_er_lumen.npz', 1e4)
step('t_inst', 'film/spine', 'PY cuts.py inst', 't_split t_hero t_glia sp_place', 2, 'inst/vesicles.npy inst/transporters.npy inst/transporters_rest.npy')
SEC = 't_inst t_hero t_axon t_glia t_heroer t_mito t_synapse vesicle'
step('t_still', 'film/spine', 'PY fusion.py static', 't_inst', 2, 'fuse/still.npz', 1e4)
step('t_near', 'film/spine', 'PY cuts.py near', SEC, 3, 'fuse/near.npz', 1e4)
step('t_sec0', 'film/spine', 'PY cuts.py sec 60 $(pictimes 5.35 6.55 0)', SEC, 3, 'cut/x_-00100.npz inst/drops.npy', 1e3)
step('t_drops', 'film/spine', 'PY fusion.py drops', 't_sec0 t_still m_flow', 2, 'fuse/drops.npz')
step('t_wall0', 'film/spine', 'PY cuts.py wall 60 $(pictimes 15.60 17.90 0)', 't_split t_microtubules', 3, 'cut/y_+00000.npz', 1e4)
step('t_surf0', 'film/spine', 'PY fusion.py surf 30', 't_still', 3, 'fuse/f_08800.npz', 1e4)
step('t_sec1', 'film/spine', 'PY cuts.py sec 60 $(pictimes 5.35 6.55 1)', 't_sec0', 3)
step('t_wall1', 'film/spine', 'PY cuts.py wall 60 $(pictimes 15.60 17.90 1)', 't_wall0', 3)
step('t_surf1', 'film/spine', 'PY fusion.py surf 60', 't_surf0', 3)
# ---- the mitochondrion of the film ----
step('b_fine', 'film/branch', 'PY fine.py', '', 3, 'out/fine/atp_ring.npz out/fine/atp_alpha.npz', 1e4)
step('b_geom', 'film/branch', 'PY geom_b.py 2.6 out/g', '', 4, 'out/g/body.npy out/g/inner.npy out/g/meta.json', 100, 8)
step('b_mesh', 'film/branch', f'PY {R}/mito/mesh.py out/g out/m 18 15 200 140 && PY {R}/mito/fill.py out/m', 'b_geom', 3, 'out/m/hi_m.npz out/m/hi_om_out.npz', 1e4)
step('b_place', 'film/branch', f'PY place_b.py out/g out/m {R}/mito/out/prot out/p', 'b_mesh mito_mol', 2, 'out/p/atp.npy out/p/hero.npy')
step('b_whole', 'film/branch', 'PY cuts.py whole', 'b_mesh', 2, 'out/cut/whole.npz', 1e4)
step('b_rest', 'film/branch', 'PY cuts.py rest', 'b_whole', 4, 'out/cut/rest.npz', 1e4)
step('b_skin', 'film/branch', 'PY skin.py', 'b_rest', 4, 'out/cut/lipids.png out/cut/lipids_h.png out/cut/lipids.json')
step('b_crowd', 'film/branch', 'PY crowd_b.py', 'b_place b_fine b_rest', 4, 'out/crowd.npz out/cut/pair.npz')
step('b_em', 'film/branch', 'PY em_b.py', 'b_place t_wall0', 4, 'out/em/levels.json')
step('b_slices', 'film/branch', 'PY cuts.py moving 18.25 19.80 60 && PY repair.py', 'b_rest', 4, 'out/cut/y_*.npz', 1e3)
# ---- signs for the drawer (film/final.py reads tmp/cuts60.log) ----
step('s_30', 'film', f'echo "CUTS 0 DONE" >> {R}/tmp/cuts60.log', 't_sec0 t_wall0 t_surf0 t_drops t_near', 0, cores=0)
step('s_60', 'film', f'echo "CUTS 1 DONE" >> {R}/tmp/cuts60.log', 't_sec1 t_wall1 t_surf1 s_30', 0, cores=0)
step('s_slices', 'film', f'echo "SLICES DONE" >> {R}/tmp/cuts60.log', 'b_slices', 0, cores=0)
# ---- everything without which no picture can be drawn ----
step('ready', 'film', 'true', 'n_scene sp_cut lipids m_rest m_crowd t_far t_drops t_near t_microtubules b_crowd b_em b_skin s_30 s_slices', 0, cores=0)
LATE = ['t_sec1', 't_wall1', 't_surf1', 's_60']                                 # only for 60 a second: they start last and may still run while drawing begins
D = f'{R}/tmp/done'; L = f'{R}/tmp/log'; [os.makedirs(x, exist_ok=True) for x in (D, L)]
[sys.exit(f'step {k} needs unknown {n}') for k, s in S.items() for n in s['needs'] if n not in S]
def wanted(k, w): [wanted(n, w) for n in S[k]['needs'] if n not in w]; w.setdefault(k); return w
W = {}; [wanted(k, W) for k in (a.step or S)]; order = [k for k in W if k not in LATE] + [k for k in W if k in LATE]; done = {k for k in order if os.path.exists(f'{D}/{k}')}
if a.n:
    for k in order: print('done ' if k in done else 'to do', f'{k:12}', f"{S[k]['gb']} GB", S[k]['needs'], '|', S[k]['cmd'][:90])
    sys.exit()
total = a.m or max(4, int(next(l for l in open('/proc/meminfo') if l.startswith('MemAvailable')).split()[1]) / 1e6 - 8); cores = os.cpu_count(); T0 = time.time(); run, bad = {}, []; lock = threading.Lock(); say = lambda *x: print(time.strftime('%H:%M:%S'), *x, flush=True)
ENV = {**os.environ, 'WHO': 'insideyou', 'ROOM_FLOOR': '8', 'PYTHONPATH': f'{R}/spine/pylib', 'NUMBA_NUM_THREADS': str(min(cores, 24)), 'OPENBLAS_NUM_THREADS': '4', 'OMP_NUM_THREADS': '4', 'PATH': f'{R}/rebuild/tools:' + os.environ['PATH']}
def go(k):
    s = S[k]; t = time.time(); [os.makedirs(f"{R}/{s['where']}/{x}", exist_ok=True) for x in ('tmp', 'log', 'out')]
    with open(f'{L}/{k}.log', 'w') as f: q = subprocess.Popen(['nice', '-n', '10', 'bash', '-c', s['cmd']], cwd=f"{R}/{s['where']}", stdout=f, stderr=f, stdin=subprocess.DEVNULL, env=ENV); _, c, use = os.wait4(q.pid, 0); q.returncode = c = os.waitstatus_to_exitcode(c)
    miss = [o for o in s['out'] if not (q := glob.glob(f"{R}/{s['where']}/{o}")) or min(os.path.getsize(x) for x in q) < s['least']]; text = open(f'{L}/{k}.log', errors='replace').read(); fail = [x for x in text.splitlines() if x.startswith(('FAIL', 'NOT SOLID', 'MemoryError'))][:2]
    with lock:
        run.pop(k)
        if c or miss or fail: bad.append(k); say('FAILED', k, f'code {c}', 'missing or too small: ' + ' '.join(miss) if miss else '', *fail, '| last lines:', ' / '.join(text.splitlines()[-3:])[-500:])
        else: done.add(k); open(f'{D}/{k}', 'w').write(f'{time.time() - t:.0f} s\n'); say('ok', f'{k:12}', f'{time.time() - t:4.0f} s', f'{use.ru_maxrss / 1e6:4.1f} GB', f'{len(done & set(order))} of {len(order)}')
say('START', len(done), 'of', len(order), 'steps are done;', f'{total:.0f} GB, {cores} threads, {a.j} side by side')
while True:
    with lock:
        left = [k for k in order if k not in done and k not in run and k not in bad]
        for k in left:
            s = S[k]
            if any(n not in done for n in s['needs']) or len(run) >= a.j or run and (sum(S[x]['gb'] for x in run) + s['gb'] > total or sum(S[x]['cores'] for x in run) + s['cores'] > cores * 1.5): continue
            run[k] = 1; threading.Thread(target=go, args=(k,), daemon=True).start()
        if not run: break
    time.sleep(.5)
say('BUILT EVERYTHING' if not left else f'ENDED. Failed: {bad}. Not done: {left}', f'{(time.time() - T0) / 60:.1f} minutes'); sys.exit(bool(left or bad))
