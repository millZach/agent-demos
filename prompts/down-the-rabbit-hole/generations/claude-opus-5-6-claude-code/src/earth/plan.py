"""Planned names and sizes, and the notes that merge.py reuses in the final json. Plain python."""
import json, os

HOOKS = [[0.0, round(6.6 + 1.8 * i, 3), 2.17] for i in range(7)]
ROOT_LEN = [0.6, 0.85, 1.1, 1.35, 1.6, 1.9, 2.2, 2.5]
T = '/root/work/alice/tex/'
SHELL = [
    dict(name='packed_earth', tex='brown_mud_02', dir=T + 'brown_mud_02', res='4k', tile_m=1.3, note='dark damp loam with grit; use just under the mouth'),
    dict(name='dug_earth', tex='excavated_soil_wall', dir=T + 'excavated_soil_wall', res='4k', tile_m=2.0, note='cut soil face; darken to about 0.45 value and lower saturation 0.75 to match ERT_mouth'),
    dict(name='damp_brick', tex='medieval_red_brick', dir=T + 'medieval_red_brick', res='4k', tile_m=2.0, note='old hand-made brick; value 0.5, saturation 0.7 for damp and dark'),
    dict(name='plaster_on_brick', tex='damaged_plaster', dir=T + 'damaged_plaster', res='4k', tile_m=1.85, note='lime plaster fallen off brick; value 0.6 and warm it slightly'),
    dict(name='rough_plaster', tex='rough_plaster_brick', dir=T + 'rough_plaster_brick', res='4k', tile_m=1.5, note='older, mostly fallen plaster, very rough'),
    dict(name='dark_limestone', tex='rock_wall_08', dir=T + 'rock_wall_08', res='4k', tile_m=1.8, note='dark coursed limestone for the lower well, joins ERT_passage'),
    dict(name='rough_rock', tex='rock_wall_10', dir=T + 'rock_wall_10', res='4k', tile_m=1.8, note='dry rubble, the oldest part'),
]
NOTES = {
    'ERT_mouth': 'Origin at hole centre, ground level Z=0, down to about Z=-6.4 to -6.9. Inner radius about 0.55 at the rim, 1.6 at Z=-5, 1.66 to 1.715 from Z=-5.4 to -6.1, then it runs out behind a wall of radius 1.81 in a ragged line, so it hides that wall above Z=-6.1. Layers, flints, bones, worn ledges and root curtains between Z=-3.3 and -6. Thin roots hang in from the wall: nothing comes nearer the axis than 0.29 m above Z=-1, 0.65 m from Z=-2.5 to -3.5, 0.86 m from there to -5, 1.09 m below; 99 percent stays outside 1.0 m between Z=-3.5 and -5. Open at both ends. Ground ring reaches out to radius 2.3 so no light leaks round it.',
    'ERT_heap': 'Origin at floor level, centre of the well.',
    'ERT_passage': 'Origin at the well centre on the floor. Well floor and wall radius 1.7 up to Z=2.5. Tunnel leaves to +Y from y=1.7 to y=5.7, hall from y=5.7 to y=19.7. Lamps hang from hooks.',
}


def planned():
    L = [dict(name='ERT_mouth', w=4.6, d=4.6, h=5.2, kind='shell')]
    L += [dict(name=f'ERT_root_{i+1:02d}', w=round(.3 + l * .35, 2), d=round(.12 + l * .12, 2), h=round(l * .8, 2), kind='wall') for i, l in enumerate(ROOT_LEN)]
    L += [dict(name=f'ERT_clod_{i+1:02d}', w=s, d=s, h=s, kind='floating') for i, s in enumerate([.01, .018, .026, .037, .05])]
    L += [dict(name=f'ERT_daisy_{i+1:02d}', w=.026, d=.026, h=h, kind='floating') for i, h in enumerate([.07, .09, .11])]
    L += [dict(name='ERT_petal', w=.003, d=.011, h=.002, kind='floating'), dict(name='ERT_daisychain', w=.4, d=.2, h=.08, kind='floating')]
    L += [dict(name=f'ERT_leaf_{i+1:02d}', w=.07, d=.11, h=.025, kind='floating') for i in range(12)]
    L += [dict(name=f'ERT_stick_{i+1:02d}', w=round(.12 + .08 * i, 2), d=.04, h=.04, kind='loose') for i in range(8)]
    L += [dict(name='ERT_heap', w=2.8, d=2.8, h=.55, kind='set'), dict(name='ERT_passage', w=4.0, d=22.0, h=2.6, kind='set')]
    for a in L:
        a.setdefault('tris', 0); a['moving'] = []; a['note'] = NOTES.get(a['name'], 'planned size')
        if a['name'] == 'ERT_passage':
            a['hooks'] = HOOKS
            a['hook_note'] = 'lowest inside point of each hook, metres from the asset origin; hall floor is Z=0'
    return L


def write(L, path='/root/work/alice/assets/earth.json'):
    # contract asks for a list; the shell textures are the last entry of the list
    L = L + [dict(name='shell', kind='textures', w=0, d=0, h=0, tris=0, moving=[], note='tiling CC0 sets for the well wall', shell=SHELL)]
    json.dump(L, open(path + '.tmp', 'w'), indent=1); os.replace(path + '.tmp', path)


if __name__ == '__main__':
    write(planned()); print('wrote')
