"""The three films: which looks, how long, and with which mark each artist takes over.

kind of mark: 0 bristle stroke, 1 dot, 2 gold leaf, 3 drip, 4 leaf, 5 thrown thread, 6 soft touch, 7 wood-block cut
sizes and distances are in picture widths; order says where the repainting starts
"""

HOLD = [2.7, 2.2, 2.2, 2.2, 2.9]
TRANS = [2.3, 2.3, 2.3, 2.3]

FILMS = {
    'starry': {
        'hold': HOLD, 'trans': TRANS, 'push': .03, 'pushAt': (.5, .4),
        'looks': [
            {'file': 'starry-0-original-2048.png', 'name': 'Vincent van Gogh', 'line': 'The Starry Night, 1889', 'sway': .0025, 'live': {'travel': .050, 'size': (.020, .0050)}},
            {'file': 'starry-1-monet.png', 'name': 'Claude Monet', 'line': 'if he had painted it', 'sway': .003, 'live': {'travel': .034, 'size': (.013, .0055)}},
            {'file': 'starry-2-hokusai.png', 'name': 'Katsushika Hokusai', 'line': 'if he had painted it', 'sway': .0045},
            {'file': 'starry-3-dali.png', 'name': 'Salvador Dalí', 'line': 'if he had painted it', 'sway': .0045},
            {'file': 'starry-4-klimt.png', 'name': 'Gustav Klimt', 'line': 'if he had painted it', 'sway': .0012, 'gold': 1.},
        ],
        'steps': [
            {'order': ('spiral', .50, .32), 'dur': .95, 'marks': [
                {'kind': 0, 'n': 15000, 'size': (.017, .0062), 'angle': 'picture', 'travel': .13},
                {'kind': 0, 'n': 9000, 'size': (.012, .0050), 'angle': 'picture', 'travel': .10}]},
            {'order': ('dir', 1., .25), 'dur': .95, 'marks': [
                {'kind': 7, 'n': 6000, 'size': (.052, .0090), 'angle': 'picture', 'travel': .16, 'shadow': .08},
                {'kind': 7, 'n': 8000, 'size': (.030, .0060), 'angle': 'picture', 'travel': .12, 'shadow': .08}]},
            {'order': ('dir', .12, 1.), 'dur': 1.05, 'marks': [
                {'kind': 6, 'n': 9000, 'size': (.030, .014), 'angle': 'down', 'path': 'fall', 'travel': .06, 'twist': 0., 'shadow': 0.},
                {'kind': 3, 'n': 2600, 'size': (.075, .0160), 'angle': 'down', 'path': 'fall', 'travel': .17, 'twist': 0., 'shadow': .30},
                {'kind': 3, 'n': 4200, 'size': (.045, .0098), 'angle': 'down', 'path': 'fall', 'travel': .12, 'twist': 0., 'shadow': .30}]},
            {'order': ('spiral', .50, .32), 'dur': 1.0, 'marks': [
                {'kind': 2, 'n': 5200, 'size': (.0135, .0135), 'angle': 'level', 'path': 'spiral', 'c': (.50, .32), 'turn': 1.1, 'twist': 2.5, 'flip': True, 'shadow': .2},
                {'kind': 2, 'n': 9000, 'size': (.0085, .0085), 'angle': 'level', 'path': 'spiral', 'c': (.50, .32), 'turn': .8, 'twist': 2.5, 'flip': True, 'shadow': .2}]},
        ],
    },
    'mona': {
        'hold': HOLD, 'trans': TRANS, 'push': .05, 'pushAt': (.44, .27),
        'looks': [
            {'file': 'mona-0-original-2048.png', 'name': 'Leonardo da Vinci', 'line': 'Mona Lisa, about 1503', 'sway': .0022},
            {'file': 'mona-1-vermeer-v2.png', 'name': 'Johannes Vermeer', 'line': 'if he had painted her', 'sway': 0., 'gold': -1.},
            {'file': 'mona-2-vangogh-v2.png', 'name': 'Vincent van Gogh', 'line': 'if he had painted her', 'sway': .003, 'live': {'travel': .036, 'size': (.019, .0060)}, 'own': [(.12, .11, .16, 2.), (.90, .05, .14, 2.), (.80, .15, .10, 1.5)]},
            {'file': 'mona-3-kahlo-v2.png', 'name': 'Frida Kahlo', 'line': 'if she had painted her', 'sway': .004},
            {'file': 'mona-4-picasso.png', 'name': 'Pablo Picasso', 'line': 'if he had painted her', 'sway': 0.},
        ],
        'steps': [
            {'order': ('dir', 1., .12), 'dur': .80, 'calm': 1., 'marks': [
                {'kind': 6, 'n': 9000, 'size': (.034, .034), 'angle': 'random', 'path': 'side', 'travel': .05, 'shadow': 0., 's0': .5},
                {'kind': 6, 'n': 9000, 'size': (.016, .016), 'angle': 'random', 'path': 'side', 'travel': .04, 'shadow': 0., 's0': .5}]},
            {'order': ('to', .43, .27), 'dur': .90, 'calm': .85, 'marks': [
                {'kind': 0, 'n': 11000, 'size': (.030, .0090), 'angle': 'picture', 'path': 'spiral', 'c': (.43, .27), 'turn': .50, 'draw': .2, 'twist': .8},
                {'kind': 0, 'n': 14000, 'size': (.018, .0065), 'angle': 'picture', 'path': 'spiral', 'c': (.43, .27), 'turn': .36, 'draw': .2, 'twist': .8}]},
            {'order': ('to', .43, .27), 'dur': .95, 'marks': [
                {'kind': 6, 'n': 14000, 'size': (.022, .022), 'angle': 'random', 'path': 'still', 'shadow': 0., 's0': .6, 'where': 'still'},
                {'kind': 4, 'n': 2600, 'size': (.090, .0330), 'angle': 'grow', 'path': 'still', 'twist': .9, 's0': .06, 'shadow': .22, 'where': 'around'},
                {'kind': 4, 'n': 6000, 'size': (.050, .0190), 'angle': 'grow', 'path': 'still', 'twist': .9, 's0': .06, 'shadow': .22, 'where': 'around'}]},
            {'order': ('from', .43, .27), 'dur': 1.05, 'jitter': .22,
             'pieces': {'c': (.43, .27), 'k': 10, 'push': .075, 'turn': .9, 'max': .016, 'min': .0012, 'shadow': .55}},
        ],
    },
    'wave': {
        'hold': HOLD, 'trans': TRANS, 'push': .02, 'pushAt': (.55, .5),
        'looks': [
            {'file': 'wave-0-original-2048.png', 'name': 'Katsushika Hokusai', 'line': 'The Great Wave off Kanagawa, about 1831', 'sway': .0075},
            {'file': 'wave-1-turner-v2.png', 'name': 'J. M. W. Turner', 'line': 'if he had painted it', 'sway': .005, 'live': {'travel': .034, 'size': (.018, .0060)}},
            {'file': 'wave-2-seurat-v2.png', 'name': 'Georges Seurat', 'line': 'if he had painted it', 'sway': .0045, 'live': {'travel': .022, 'size': (.0042, .0042), 'kind': 1}},
            {'file': 'wave-3-matisse-v3.png', 'name': 'Henri Matisse', 'line': 'if he had cut it from paper', 'sway': .003},
            {'file': 'wave-4-pollock-v3.png', 'name': 'Jackson Pollock', 'line': 'if he had thrown it', 'sway': .0008},
        ],
        'steps': [
            {'order': ('from', .69, .21), 'dur': .95, 'marks': [
                {'kind': 6, 'n': 9000, 'size': (.060, .024), 'angle': 'flow', 'travel': .10, 'shadow': 0., 's0': .5},
                {'kind': 6, 'n': 9000, 'size': (.034, .010), 'angle': 'picture', 'travel': .09, 'shadow': 0., 's0': .5},
                {'kind': 0, 'n': 3500, 'size': (.018, .0040), 'angle': 'picture', 'travel': .09, 'shadow': .05, 'opacity': .8}]},
            {'order': ('from', .50, .35), 'dur': .85, 'marks': [
                {'kind': 1, 'n': 26000, 'size': (.0062, .0062), 'angle': 'random', 'travel': .07, 's0': .3, 'shadow': .2},
                {'kind': 1, 'n': 30000, 'size': (.0046, .0046), 'angle': 'random', 'travel': .05, 's0': .3, 'shadow': .2}]},
            {'order': ('dir', 1., -.3), 'dur': 1.05, 'jitter': .15,
             'pieces': {'c': (.45, .5), 'k': 9, 'push': .035, 'turn': .5, 'max': .05, 'min': .0010, 'flip': True, 'shadow': .5}},
            {'order': ('from', .55, .30), 'dur': .80, 'jitter': .25, 'marks': [
                {'kind': 5, 'n': 5200, 'size': (.120, .046), 'angle': 'random', 'path': 'fling', 'c': (.55, .30), 'travel': .075, 'twist': 1.8, 's0': .2, 'shadow': .4},
                {'kind': 1, 'n': 2600, 'size': (.0046, .0046), 'angle': 'random', 'path': 'fling', 'c': (.55, .30), 'travel': .085, 's0': .2, 'shadow': .4}]},
        ],
    },
}
