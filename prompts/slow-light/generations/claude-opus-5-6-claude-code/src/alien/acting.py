"""What the listener's face does at the pool now sits in pose.py (face), because take/path.py and the table of bones load that file anyway. This name stays for older scripts:  import acting; acting.face(t)
Values from 22 to 25 s:  python alien/acting.py      The check that no lid ever closes:  python alien/_lids.py"""
from pose import CROSS, face
if __name__ == "__main__":
    for i in range(22 * 5, 25 * 5 + 1): print(i / 5, {k: round(v, 3) for k, v in face(i / 5).items()})
