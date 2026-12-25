cd /root/work/insideyou/mito; P=/root/work/insideyou/.venv/bin/python; export ROOM_FLOOR=40 WHO=insideyou
room 2 bash -c "$P em.py out/g out/p out/prot tmp/em_a.png '{\"point\":[-0.2,0.75,0.12],\"normal\":[0,-0.05,1],\"width\":22.5,\"thick_nm\":50}'; $P em.py out/g out/p out/prot tmp/em_b.png '{\"point\":[-4.5,0.4,0.12],\"normal\":[0,-0.05,1],\"width\":7,\"thick_nm\":50,\"bar\":100,\"cell\":0}'"
