tools/b src/render.py -- eye 3183 --final --force --out look/eye/m3 | grep -E "cloth|LOADED|FRAME|Error|NOT REAL"
tools/b src/render.py -- eye 3252 --final --force --out look/eye/m3 | grep -E "cloth|LOADED|FRAME|Error|NOT REAL"
py/bin/python eye/tone.py look/eye/m3 look/eye/m3j
