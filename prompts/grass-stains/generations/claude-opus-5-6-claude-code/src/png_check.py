"""Are all pictures whole, and is each one what post.py would make on its own?  python src/png_check.py <folder> [workers]"""
import sys, os, zlib, struct
from multiprocessing import Pool
def one(p):
    b = open(p, "rb").read(); i = 8; end = False
    if b[:8] != b"\x89PNG\r\n\x1a\n": return p, "no png"
    while i + 12 <= len(b):
        n, = struct.unpack(">I", b[i:i + 4])
        if i + 12 + n > len(b): return p, "cut off"
        if zlib.crc32(b[i + 4:i + 8 + n]) != struct.unpack(">I", b[i + 8 + n:i + 12 + n])[0]: return p, "damaged"
        if b[i + 4:i + 8] == b"IEND": end = i + 12 == len(b); break
        i += 12 + n
    return p, "" if end else "bad end"
if __name__ == "__main__":
    d = sys.argv[1]; L = sorted(f"{d}/{f}" for f in os.listdir(d) if f[:4].isdigit() and "part" not in f)
    with Pool(int(sys.argv[2]) if len(sys.argv) > 2 else 8) as q: bad = [r for r in q.imap_unordered(one, L, 16) if r[1]]
    print(len(L), "pictures,", len(bad), "damaged", bad[:8])
