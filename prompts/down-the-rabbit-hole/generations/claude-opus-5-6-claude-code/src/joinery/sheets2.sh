#!/bin/bash
# three contact sheets of the published file, on a queued card
cd /root/work/alice
L="bin/blg src/tools/look.py assets/joinery.blend out/joinery"
$L/sheet_pantry.png --only JNR_pan_shelf_a,JNR_pan_shelf_b,JNR_pan_shelf_c,JNR_pan_dresser,JNR_pan_cupboard_a,JNR_pan_cupboard_b,JNR_pan_drawers,JNR_pan_safe,JNR_pan_pegrail --res 2400x1200 --spp 96 --yaw 10 --pitch 4 --zoom 1.0 --cols 5
$L/sheet_library.png --only JNR_lib_bay_a,JNR_lib_bay_b,JNR_lib_bay_c,JNR_lib_glazed,JNR_lib_arch,JNR_lib_drawers,JNR_lib_ladder --cols 7 --res 2200x1000 --spp 96 --yaw 8 --pitch 3 --zoom 1.0
$L/sheet_oak.png --only JNR_oak_panel_a,JNR_oak_panel_b,JNR_oak_niche,JNR_oak_aumbry,JNR_oak_shelf,JNR_oak_bracket --cols 6 --res 2200x1000 --spp 96 --yaw 8 --pitch 3 --zoom 1.0
