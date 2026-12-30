#!/bin/bash
set -e
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=$PWD
mkdir -p proof
SAMPLES=6 ./blender.sh background look.py "${1:-test/preview.glb}" \
 turn,0,0,0,0,389,778,460,778 turn,90,0,0,0,389,778,235,778 turn,180,0,0,0,389,778,460,778 turn,-90,0,0,0,389,778,235,778 \
 close,0,0,0,0,98.4,180,765,742 face,90 face,-90 all,42 game,163,13 \
 hand,0 hand,180 offhand,0,0,-156,-12,342,118,760,780 offhand,180,0,-156,-12,342,118,760,780 \
 boots,0 shoes,71,16 hip,0 hip,180 hip,-64,22 chest,0 chest,180 \
 @Walk,1 stride,0,0,0,0,389,778,460,778 stride,90,0,0,0,389,778,440,778 \
 @Walk,7 stride,0,0,0,0,389,778,460,778 stride,90,0,0,0,389,778,440,778 @Walk,17 game,170,13 \
 @Hands,1 hand,0 hand,180 @Hands,19 hand,0 hand,180 @Hands,37 hand,0 hand,180 @Hands,55 hand,0 hand,180 >test/proof.log
cd test
magick turn0_0.png turn90_0.png turn180_0.png turn-90_0.png +append ../proof/turn.png
magick ../reference.png -crop 765x742+1207+0 +repage close0_0.png +append ../proof/portrait.png
magick face90.png face-90.png +append -resize 82% ../proof/profile.png
magick turn0_0.png \( ../reference.png -crop 460x778+17+0 +repage \) +append ../proof/front.png
magick turn180_0.png \( ../reference.png -crop 460x778+770+0 +repage \) +append ../proof/back.png
magick turn90_0.png \( ../reference.png -crop 235x778+491+0 +repage \) +append ../proof/side.png
magick montage -tile 2x2 -geometry 540x480+2+2 hand0.png hand180.png offhand0_0.png offhand180_0.png ../proof/both.png
magick montage -tile 2x2 -geometry 670x595+2+2 chest0.png chest180.png boots0.png shoes71_16.png ../proof/outfit.png
magick montage -tile 1x3 -geometry 700x430+2+2 hip0.png hip180.png hip-64_22.png ../proof/gear.png
magick montage -tile 4x2 -geometry 400x400+1+1 hand0.{1,19,37,55}.png hand180.{1,19,37,55}.png ../proof/poses.png
magick montage -tile 4x1 -geometry 380x670+1+1 stride0_0.1.png stride90_0.1.png stride0_0.7.png stride90_0.7.png ../proof/stride.png
magick montage -tile 3x1 -geometry 550x960+1+1 all42.png game163_13.png game170_13.17.png ../proof/camera.png
