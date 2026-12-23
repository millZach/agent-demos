"""The numbers round some places of curves.csv (lead/curves.py):  python lead/kicks.py review/astra/picture.csv 3826 1977 ..."""
import csv, sys
R = list(csv.DictReader(open(sys.argv[1]))); f = lambda x: float(x) if x else float("nan")
for c in map(int, sys.argv[2:]):
    print(f"--- {c} = {c / 60:.2f} s   frame: dx dy zoom turn | kick step odd")
    for i in range(max(0, c - 5), min(len(R), c + 6)):
        r = R[i]; print(f"  {i}: {f(r['dx']):6.2f} {f(r['dy']):6.2f} {f(r['zoom']):6.2f} {f(r['turn']):7.1f} | {f(r['kick']):5.2f} {f(r['step']):6.2f} {f(r['odd']):5.2f}")
