# Proof of continuous playback, two synchronized angles of the exported skin.
sc.render.film_transparent=False
world.node_tree.nodes.get('Background').inputs[0].default_value=(.67,.677,.69,1)
world.node_tree.nodes.get('Background').inputs[1].default_value=1.
sc.cycles.samples=8
for j in range(32):
    at(j)
    for k,a in [('bow',-43),('stern',148)]:
        shot('loop/'+k+'%02d'%j,a,(0,565,419),891,460,788,6 if k=='bow' else 9,14)

