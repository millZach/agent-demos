"""collar.py for all pictures, then neck2.py, and the previews in one place in the line: ./W -p -m 3 -t 4 src/woman/collar_all.py [previews]"""
import subprocess, sys
r = [subprocess.Popen([sys.executable, "/root/worlds/src/woman/collar.py", f"{k}/3"]) for k in range(3)]
if any(p.wait() for p in r): sys.exit(1)
subprocess.run([sys.executable, "/root/worlds/src/woman/collar.py", "join", "3"], check=True)
subprocess.run([sys.executable, "/root/worlds/src/woman/neck2.py"], check=True)                  # lays the head of the yawn onto the finished neck
if "previews" in sys.argv:
    o = "/root/worlds/cache/woman/take/h_%s.ppm"; A = "6.75 8.7 8.85 9.0 9.2 9.45".split(); B = "9.7 9.95 10.1 10.25 10.4 10.7".split(); r = [subprocess.Popen([sys.executable, "/root/worlds/src/woman/peekhead.py", o % n, v] + T) for n, v, T in (("side", "side", A), ("front", "front", A), ("film", "film", A), ("left", "left", A), ("late", "side", B), ("latef", "front", B))]; [p.wait() for p in r]
