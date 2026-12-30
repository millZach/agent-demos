from pathlib import Path
p=Path('lower.py')
p.write_text(p.read_text().replace("mn,mx=[(0,4),(4,10),(10,14)][0 if i<4 else 1 if i<10 else 2]","mn,mx=0,14"))
p=Path('lower.art');s=p.read_text()
a=s.index("            dot(0,6.4");b=s.index("        else:",a)
s=s[:a]+"""            for stud in (-20.6,20.6):
                c.save()
                c.translate(stud,0)
                c.scale(.60 if cloth else .72,1)
                dot(0,6.4,3.35,'bark')
                dot(0,6.35,2.65,'steel' if cloth else 'brass')
                dot(0,6.5,1.7,edge)
                dot(-.65,5.35,.74,light)
                c.restore()
"""+s[b:]
p.write_text(s)
