"""Names, sizes and height classes. Imported by the builder; run directly to write the planned books.json."""
import json, os
# name: (width, class)
H = {'S': 0.19, 'M': 0.25, 'L': 0.34}
D = {'S': 0.135, 'M': 0.185, 'L': 0.26}
ROWS = [(.90, 'M'), (.72, 'S'), (.95, 'L'), (.55, 'M'), (1.08, 'S'), (1.10, 'M'), (.60, 'L'), (.34, 'M'), (.45, 'S'), (1.10, 'L'),
        (.78, 'M'), (.90, 'S'), (.22, 'M'), (.40, 'L'), (.30, 'S'), (1.00, 'M'), (.60, 'S'), (.78, 'L'), (.66, 'M'), (.22, 'S'),
        (.45, 'M'), (.25, 'L'), (1.00, 'S'), (.85, 'M')]


def planned():
    out = []
    def a(name, w, d, h, kind, note=''):
        out.append(dict(name=name, w=round(w, 3), d=round(d, 3), h=round(h, 3), tris=0, kind=kind, moving=[], note=note or 'planned size'))
    for i, (w, c) in enumerate(ROWS):
        a('BK_row_%02d' % (i + 1), w, D[c], H[c] + .02, 'standing', 'class %s: books up to %.2f m tall; planned size' % (c, H[c]))
    for i in range(4): a('BK_map_%02d' % (i + 1), .94, .04, .82, 'wall', 'origin at the peg')
    for i, (w, h) in enumerate([(.24, .30), (.30, .40), (.40, .34), (.56, .44), (.36, .42), (.24, .30), (.30, .40), (.20, .26)]):
        a('BK_frame_%02d' % (i + 1), w, .05, h + .10, 'wall', 'origin at the peg, frame hangs below')
    for i in range(5): a('BK_open_%02d' % (i + 1), .30, .22, .10, 'floating', 'origin at centre of mass')
    for i in range(8): a('BK_page_%02d' % (i + 1), .12, .19, .03, 'floating', 'origin at centre of mass')
    for i in range(12): a('BK_single_%02d' % (i + 1), .05, .15, .22, 'standing', 'closed book standing, spine to -Y')
    for i in range(4): a('BK_stack_%02d' % (i + 1), .26, .24, .18, 'standing', 'stack lying flat, spines to -Y')
    return out


if __name__ == '__main__':
    p = '/root/work/alice/assets/books.json'
    json.dump(planned(), open(p + '.tmp', 'w'), indent=1); os.replace(p + '.tmp', p); print(p, len(planned()))
