#!/bin/bash
# our own python with numba (the shared py has none). Lives in out/girl/py, touches nothing else
cd "${PLANCK:-.}"; P=out/girl/py
[ -x $P/bin/python ] && $P/bin/python -c 'import numba, scipy, cv2, PIL' 2>/dev/null && exit 0
U=./py/bin/uv; mkdir -p out/girl; $U venv -q --python /usr/bin/python3 $P && $U pip install -q --python $P/bin/python numpy scipy numba pillow opencv-python-headless && $P/bin/python -c 'import numba, scipy, numpy; print("python ready: numba", numba.__version__, "numpy", numpy.__version__)'
