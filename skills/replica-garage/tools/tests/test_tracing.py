"""trace_lines.py, trace_overlay.py, trace_mask.py and trace_check.py on drawn pictures and synthetic cameras."""
import numpy as np
from PIL import Image, ImageDraw

from conftest import blank_picture, camera_at, camera_entry, landmark_entry, read_json, run_tool, write_json

W, H, SS = 2000, 900, 4
XS = np.linspace(100, 1900, 200)


def edge_y(x):
    return 300 + 0.00012 * (np.asarray(x, float) - 1000) ** 2


def drawn_picture(path, erase=None):
    """Light above a gently curved edge, mid grey for 9 px below it, then dark; a dark gap line; a disc."""
    im = Image.new('RGB', (W * SS, H * SS), (200, 200, 200))
    d = ImageDraw.Draw(im)

    def below(offset, colour):
        top = [(x * SS, (edge_y(x) + offset) * SS) for x in np.linspace(0, W, 400)]
        d.polygon(top + [(W * SS, 520 * SS), (0, 520 * SS)], fill=colour)

    below(0, (120, 120, 120))
    below(9, (50, 50, 50))
    d.rectangle([0, 520 * SS, W * SS, H * SS], fill=(150, 150, 150))
    d.line([(150 * SS, 620 * SS), (900 * SS, 660 * SS)], fill=(20, 20, 20), width=3 * SS)
    d.ellipse([(1400 - 90) * SS, (700 - 60) * SS, (1400 + 90) * SS, (700 + 60) * SS], fill=(30, 30, 30))
    if erase:
        d.rectangle([erase[0] * SS, 250 * SS, erase[1] * SS, 420 * SS], fill=(150, 150, 150))
    im.resize((W, H), Image.LANCZOS).save(path)


def anchors(offset, x0=120, x1=1880, n=9):
    return [[float(x), float(edge_y(x) + offset)] for x in np.linspace(x0, x1, n)]


def setup(project, lines, erase=None):
    drawn_picture(project / 'refs' / 'photos' / 'side.png', erase)
    write_json(project / 'data' / 'landmarks.json', [landmark_entry('side', 'refs/photos/side.png')])
    write_json(project / 'data' / 'trace_spec' / 'side.json', {'lines': lines})


def traces(project):
    return {t['name']: t for t in read_json(project / 'data' / 'traces.json')['traces']}


def dense(points):
    p = np.asarray(points, float)
    return np.vstack([a + (b - a) * np.linspace(0, 1, 60)[:, None] for a, b in zip(p[:-1], p[1:])])


def error_to_edge(points, offset):
    p = dense(points)
    return np.percentile(np.abs(p[:, 1] - (edge_y(p[:, 0]) + offset)), 95)


def test_the_picked_edge_is_followed_to_the_pixel(project):
    line = {'name': 'sill_line_l', 'anchors': anchors(4.0)}          # clicked between the two edges
    setup(project, [line])
    r = run_tool('trace_lines.py', 'candidates', '--project', project)
    assert r.returncode == 0, r.stdout + r.stderr
    info = read_json(project / 'evidence' / 'trace-picks' / 'side.json')['sill_line_l']
    offered = info['runs'][0]['candidates']
    assert len(offered) >= 2 and all((project / 'evidence' / 'trace-picks' / 'side' / s).is_file()
                                     for s in info['sheets'])
    # both edges are offered; picking each follows it, wherever between them the anchors lay
    for truth in (0.0, 9.0):
        number = min(offered, key=lambda c: abs(c['median_offset_px'] - (truth - 4.0)) if c['family'] == 'falling'
                     else 1e9)['number']
        write_json(project / 'data' / 'trace_spec' / 'side.json', {'lines': [dict(line, pick=number)]})
        r = run_tool('trace_lines.py', 'build', '--project', project)
        assert r.returncode == 0, r.stdout + r.stderr
        assert error_to_edge(traces(project)['sill_line_l']['points'], truth) < 1.0


def test_a_line_without_a_pick_fails_and_is_marked(project):
    setup(project, [{'name': 'sill_line_l', 'anchors': anchors(2.0)}])
    r = run_tool('trace_lines.py', 'build', '--project', project)
    assert r.returncode == 1, r.stdout + r.stderr
    assert 'NO PICK: sill_line_l' in r.stdout
    assert 'unreviewed' in {d['why'] for d in traces(project)['sill_line_l']['doubt']}


def test_gap_ellipse_weak_stretch_and_other_lines_are_kept(project):
    gap = {'name': 'door_shut_l', 'anchors': [[160, 625], [520, 636], [890, 664]], 'pick': 1}
    disc = {'name': 'tail_lamp_l', 'ellipse': True, 'pick': 1,
            'anchors': [[1400 + 94 * np.cos(a), 700 + 63 * np.sin(a)] for a in np.linspace(0, 5.5, 7)]}
    broken = {'name': 'sill_line_l', 'anchors': anchors(0.0), 'pick': 1, 'band': 6}
    setup(project, [gap, disc, broken], erase=(800, 1000))
    write_json(project / 'data' / 'traces.json',
               {'traces': [{'name': 'badge', 'view': 'side', 'points': [[1, 1], [5, 5]]}]})
    r = run_tool('trace_lines.py', 'build', '--project', project)
    assert r.returncode == 0, r.stdout + r.stderr
    got = traces(project)
    assert 'badge' in got
    p = dense(got['door_shut_l']['points'])
    assert np.percentile(np.abs(p[:, 1] - (620 + (p[:, 0] - 150) * 40 / 750)), 95) < 1.2
    q = np.asarray(got['tail_lamp_l']['points'], float)
    radius = np.hypot((q[:, 0] - 1400) / 90, (q[:, 1] - 700) / 60)
    assert got['tail_lamp_l']['closed'] and np.abs(radius - 1).max() < 0.03
    weak = [d for d in got['sill_line_l']['doubt'] if d['why'] == 'weak']
    assert weak and any(780 < u < 1020 for d in weak for u, _ in d['points'])


def test_a_name_needs_a_definition(project):
    setup(project, [{'name': 'thingummy', 'anchors': anchors(0.0)}])
    r = run_tool('trace_lines.py', 'build', '--project', project)
    assert r.returncode == 2 and 'definition' in r.stderr
    write_json(project / 'data' / 'trace_names.json', {'thingummy': {'means': 'the upper edge', 'kind': 'edge'}})
    r = run_tool('trace_lines.py', 'build', '--project', project)
    assert r.returncode == 1, r.stdout + r.stderr          # defined now, not yet picked


def test_a_switch_is_joined_and_marked_and_at_finds_the_edges(project):
    line = {'name': 'sill_line_l', 'anchors': anchors(4.0)}
    setup(project, [line])
    r = run_tool('trace_lines.py', 'at', '--view', 'side', '--line', 'sill_line_l', '1000,304', '--project', project)
    assert r.returncode == 0, r.stdout + r.stderr
    found = [ln.split() for ln in r.stdout.splitlines() if ' at ' in ln and ln.startswith('  ')]
    heights = {int(f[0]): float(f[3].split(',')[1]) for f in found}
    upper = min(heights, key=lambda n: abs(heights[n] - edge_y(1000)))
    lower = min(heights, key=lambda n: abs(heights[n] - edge_y(1000) - 9))
    assert abs(heights[upper] - edge_y(1000)) < 1 and abs(heights[lower] - edge_y(1000) - 9) < 1
    assert 'px along it' in r.stdout and not (project / 'data' / 'traces.json').exists()
    write_json(project / 'data' / 'trace_spec' / 'side.json',
               {'lines': [dict(line, pick=upper, switch=[[0, 880, lower]])]})
    r = run_tool('trace_lines.py', 'build', '--project', project)
    assert r.returncode == 0 and 'steps sideways' in r.stdout, r.stdout + r.stderr
    got = traces(project)['sill_line_l']
    assert 'step' in {d['why'] for d in got['doubt']}
    p = dense(got['points'])
    off = p[:, 1] - edge_y(p[:, 0])
    across = (off > 1.5) & (off < 7.5)                      # the change from one edge to the other is a ramp
    assert 4 < np.ptp(p[across, 0]) < 30


def test_switches_hold_by_distance_however_they_are_listed(project):
    line = {'name': 'sill_line_l', 'anchors': anchors(4.0)}
    setup(project, [line])
    r = run_tool('trace_lines.py', 'at', '--view', 'side', '--line', 'sill_line_l', '1000,304', '--project', project)
    found = [ln.split() for ln in r.stdout.splitlines() if ' at ' in ln and ln.startswith('  ')]
    heights = {int(f[0]): float(f[3].split(',')[1]) for f in found}
    upper = min(heights, key=lambda n: abs(heights[n] - edge_y(1000)))
    lower = min(heights, key=lambda n: abs(heights[n] - edge_y(1000) - 9))
    built = []
    for switches in ([[0, 500, lower], [0, 1200, upper]], [[0, 1200, upper], [0, 500, lower]]):
        write_json(project / 'data' / 'trace_spec' / 'side.json',
                   {'lines': [dict(line, pick=upper, switch=switches)]})
        r = run_tool('trace_lines.py', 'build', '--project', project)
        assert r.returncode == 0, r.stdout + r.stderr
        built.append(traces(project)['sill_line_l']['points'])
    assert built[0] == built[1]
    p = dense(built[1])
    far_end = p[:, 0] > 1700                                 # past the second switch the line is back on the first edge
    assert np.abs(p[far_end, 1] - edge_y(p[far_end, 0])).max() < 1.5


def test_anchor_warnings_and_a_kind_for_each_run(project):
    back = {'name': 'sill_line_l', 'anchors': [[120, edge_y(120)], [900, edge_y(900)], [500, edge_y(500)],
                                               [1700, edge_y(1700)]]}
    loop = {'name': 'tail_lamp_l', 'anchors': [[1310, 700], [1400, 640], [1490, 700], [1400, 760], [1315, 706]]}
    two = {'name': 'door_shut_l', 'anchors': [[160, 625], [520, 636], [890, 664]], 'corners': [1],
           'kind': ['gap', 'edge']}
    setup(project, [back, loop, two])
    r = run_tool('trace_lines.py', 'candidates', '--project', project)
    assert r.returncode == 0, r.stdout + r.stderr
    assert 'check sill_line_l: the anchors turn back at anchor 1' in r.stdout
    assert 'check tail_lamp_l: its ends are' in r.stdout and 'closed' in r.stdout
    runs = read_json(project / 'evidence' / 'trace-picks' / 'side.json')['door_shut_l']['runs']
    assert {c['family'] for c in runs[0]['candidates']} == {'dark'}
    assert {c['family'] for c in runs[1]['candidates']} <= {'rising', 'falling'}
    write_json(project / 'data' / 'trace_spec' / 'side.json', {'lines': [dict(two, kind=['gap'])]})
    assert run_tool('trace_lines.py', 'candidates', '--project', project).returncode == 2


def test_zoom_draws_a_trace_beside_the_clean_pixels(project):
    setup(project, [{'name': 'sill_line_l', 'anchors': anchors(0.0), 'pick': 1}])
    assert run_tool('trace_lines.py', 'build', '--project', project).returncode == 0
    out = project / 'zoom.jpg'
    r = run_tool('zoom.py', project / 'refs' / 'photos' / 'side.png', out, '1000,300', '--size', '60', '--lift',
                 '--traces', project / 'data' / 'traces.json', '--view', 'side')
    assert r.returncode == 0, r.stdout + r.stderr
    assert Image.open(out).width == 2 * 360 + 4
    r = run_tool('zoom.py', project / 'refs' / 'photos' / 'side.png', out, '1000,300', '--traces',
                 project / 'data' / 'traces.json', '--view', 'nowhere')
    assert r.returncode == 2


def test_overlay_and_mask(project):
    outline = {'name': 'silhouette', 'closed': True, 'pick': 0,
               'anchors': [[200, 200], [700, 190], [1200, 200], [1250, 400], [1200, 600], [700, 610], [200, 600],
                           [150, 400]]}
    setup(project, [outline])
    assert run_tool('trace_lines.py', 'build', '--project', project).returncode == 0
    r = run_tool('trace_mask.py', '--project', project)
    assert r.returncode == 0, r.stdout + r.stderr
    mask = np.asarray(Image.open(project / 'refs' / 'masks' / 'side.png')) > 127
    assert mask[400, 700] and not mask[100, 700]
    r = run_tool('trace_overlay.py', '--view', 'side', '--project', project)
    assert r.returncode == 0, r.stdout + r.stderr
    report = read_json(project / 'evidence' / 'traces' / 'side-trace.json')
    assert report['traces']['silhouette']['doubt'] == ['as_clicked']


# ------------------------------------------------------------------ the check across views

VIEWS = {'front_left': (-4000.0, -5200.0, 1900.0), 'left': (1200.0, -7000.0, 1100.0),
         'rear_left': (6200.0, -4200.0, 2400.0), 'right': (900.0, 6800.0, 1500.0)}


def line_3d(z, y=-900.0):
    x = np.linspace(100, 2300, 24)
    return np.stack([x, np.full_like(x, y), z + 0.00008 * (x - 1200) ** 2], 1)


def cameras_project(project, seen):
    """seen: [(view, name, 3D points)]; writes the pictures, cameras and traces."""
    cams = {v: camera_at(C) for v, C in VIEWS.items()}
    for v in cams:
        blank_picture(project / 'refs' / 'photos' / (v + '.png'), 1600, 1000)
    write_json(project / 'data' / 'landmarks.json',
               [landmark_entry(v, 'refs/photos/%s.png' % v) for v in cams])
    write_json(project / 'data' / 'cameras.json', {'cameras': {v: camera_entry(c) for v, c in cams.items()}})
    write_json(project / 'data' / 'traces.json', {'traces': [
        {'name': name, 'view': v, 'points': cams[v].project(X).round(1).tolist()} for v, name, X in seen]})


def check(project):
    r = run_tool('trace_check.py', '--project', project)
    out = read_json(project / 'evidence' / 'trace-check' / 'trace_check.json')
    return r, {rec['line']: rec for rec in out['lines']}


def test_views_that_agree_pass_and_a_mirrored_name_counts(project):
    good = line_3d(700.0)
    cameras_project(project, [('front_left', 'sill_line_l', good), ('left', 'sill_line_l', good),
                              ('rear_left', 'sill_line_l', good), ('right', 'sill_line_r', good * [1, -1, 1]),
                              ('left', 'silhouette', line_3d(1200.0))])
    r, lines = check(project)
    assert r.returncode == 0, r.stdout + r.stderr
    assert lines['sill_line']['status'] == 'checked' and lines['sill_line']['median_mm'] < 5
    assert any('mirrored' in v for v in lines['sill_line']['views'])
    assert 'silhouette' not in lines                       # view-dependent lines are left out


def test_the_view_that_traced_another_line_is_named(project):
    good, other = line_3d(700.0), line_3d(430.0)
    cameras_project(project, [('front_left', 'sill_line_l', good), ('left', 'sill_line_l', other),
                              ('rear_left', 'sill_line_l', good), ('right', 'sill_line_r', good * [1, -1, 1])])
    r, lines = check(project)
    assert r.returncode == 1, r.stdout + r.stderr
    rec = lines['sill_line']
    assert rec['flagged'] and rec['suspect'] == 'left'
    assert (project / 'evidence' / 'trace-check' / rec['picture']).is_file()


def test_a_flag_that_rests_on_a_weak_camera_says_so(project):
    good, other = line_3d(700.0), line_3d(430.0)
    cameras_project(project, [('front_left', 'sill_line_l', good), ('left', 'sill_line_l', other),
                              ('rear_left', 'sill_line_l', good), ('right', 'sill_line_r', good * [1, -1, 1])])
    doc = read_json(project / 'data' / 'cameras.json')
    doc['cameras']['left']['grade'] = 'visual'
    write_json(project / 'data' / 'cameras.json', doc)
    r, lines = check(project)
    assert r.returncode == 1, r.stdout + r.stderr
    assert 'passes without left' in lines['sill_line']['note']


def test_three_views_cannot_say_which_is_wrong(project):
    good, other = line_3d(700.0), line_3d(430.0)
    cameras_project(project, [('front_left', 'sill_line_l', good), ('left', 'sill_line_l', other),
                              ('rear_left', 'sill_line_l', good)])
    r, lines = check(project)
    assert r.returncode == 1, r.stdout + r.stderr
    rec = lines['sill_line']
    assert rec['flagged'] and rec['suspect'] == 'cannot tell'
    assert (project / 'evidence' / 'trace-check' / rec['picture']).is_file()


def test_segment_letters_and_sides_are_read_from_names():
    import trace_check as C
    names = {'door_shut_r', 'door_shut_r_b', 'diffuser_pocket_c', 'engine_vent_l_2'}
    assert C.split_name('door_shut_r_b', names) == ('door_shut', 'r')
    assert C.split_name('diffuser_pocket_c', names) == ('diffuser_pocket_c', None)
    assert C.split_name('engine_vent_l_2', names) == ('engine_vent_2', 'l')
