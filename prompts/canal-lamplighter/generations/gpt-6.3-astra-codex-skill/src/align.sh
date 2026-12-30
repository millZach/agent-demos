#!/bin/bash
T="~/.agents/skills/blender-game-assets/scripts/line_up.py"
python "$T" reference.png check/head.png check/align.png --ref 1533,322 1647,322 --render 332,427 478,427 --zoom 4.8 --down -.06 --size 600
python "$T" reference.png check/profile.png check/align2.png --ref 563,108 578,137 --render 196,468 247,605 --zoom 4.15 --down -.25 --size 512
