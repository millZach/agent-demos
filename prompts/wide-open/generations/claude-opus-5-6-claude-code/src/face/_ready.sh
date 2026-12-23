#!/bin/bash
# after a rebuild of the body: wait for it (at most 40 s), then load all three scenes and measure
cd /root/work/wideopen; for i in $(seq 40); do pgrep -f "py/bin/python face/slee[v]e.py" > /dev/null || break; sleep 1; done
tail -2 out/face/sleeve.log | cut -c1-420; bash face/check & timeout 50 py/bin/python face/_probe.py | grep -E '^(3.[5-9]|4|5.[024]|morning|fastest|6[6-9]|70)'; wait
