import os,sys
from pathlib import Path
from glbinfo import g,acc
tris=sum(len(acc(p['indices']))//3 for m in g['meshes'] for p in m['primitives'])
assert sorted(a['name'] for a in g['animations'])==['Hands','Walk']
assert len(g['skins'])==1 and len(g['skins'][0]['joints'])==75 and len(g['materials'])==6
s=Path('notes_template.md').read_text().replace('COUNT',f'{tris:,}')
s=s.replace('Enable overlays','Enable overlays')
s=s.replace('**Known limits** · FAULTS','''**Known limits**

- The hair has heavier waves, wirier strands and a gap at the nape. Eyes, nostrils and jaw are sharper, the upper lip thinner and neck smoother.
- Finger spread, wrist angle and nail rims differ. Tendons are softer. Fists compress at the knuckles, with fingertip contact inside the palm.
- Cuffs, collar and apron are stiffer, with gaps under straps and pocket. Trouser folds repeat. Boots have squarer toes, heavy laces and simpler tread. Tools sit forward and are less visible from behind. Shirt, leather, wood and skin can look lighter.
- Covered skin is omitted. Layer edges overlap at seams, thighs, boots and gear. Deep squats and high strides can clip the apron or cuffs. The braid can enter the shirt in a crouch. Adjust its bones for bends and strong head turns. The mouth interior is simple.''')
s+='\n<details>\n<summary>Thumb pose licence from handy.js</summary>\n\n'+Path('mesh-wizard/hands/LICENSE.handy').read_text().strip()+'\n\n</details>\n'
Path('final/notes.md').write_text(s)
print('saved notes for',tris,'triangles')
