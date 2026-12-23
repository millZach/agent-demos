import sys
def sub(p, L):
    s=open(p,encoding='utf8').read()
    for a,b in L:
        assert s.count(a)==1,(p,s.count(a),a[:70]); s=s.replace(a,b)
    open(p,'w',encoding='utf8',newline='\n').write(s)
