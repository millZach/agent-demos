#!/bin/bash
# check.sh  render the check pictures one after another through the card queue; log in logs/books_check.log
cd /root/work/alice; A=assets/books.blend; O=out/books
S="bin/blg src/books/shot.py $A"; L="bin/blg src/tools/look.py $A"
for j in ${@:-c1 c2 f1 s3 o2}; do
  case $j in
    c1) $S $O/c1.png BK_row_06,BK_row_03 -0.05,-0.68,0.42 0.0,0,0.30 28 1600x900 40 ;;
    k1) $S $O/k1.png BK_row_06,BK_row_03 -0.10,-0.42,0.52 -0.02,0,0.50 35 1600x900 48 ;;
    d1) $S $O/d1.png BK_row_06,BK_row_10,BK_row_16 0.0,-0.75,1.45 0.0,-0.03,0.50 24 1280x720 48 ;;
    c2) $S $O/c2.png BK_row_23,BK_row_10 0.05,-0.60,0.36 0.0,0,0.24 28 1600x900 40 ;;
    c3) $S $O/c3.png BK_row_14+BK_row_22+BK_row_20,BK_row_13+BK_row_18 0.0,-0.66,0.34 0.0,0,0.26 28 1600x900 40 ;;
    c4) $S $O/c4.png BK_row_01,BK_row_12,BK_row_16,BK_row_21 0.0,-1.30,0.62 0.0,0,0.55 28 1600x900 40 ;;
    c5) $S $O/c5.png BK_row_05,BK_row_11,BK_row_17,BK_row_24 0.0,-1.30,0.62 0.0,0,0.55 28 1600x900 40 ;;
    c6) $S $O/c6.png BK_row_02+BK_row_04,BK_row_07+BK_row_09,BK_row_15+BK_row_19 0.0,-1.15,0.45 0.0,0,0.42 26 1600x900 40 ;;
    a1) $L $O/rows.png --only BK_row_01,BK_row_02,BK_row_03,BK_row_04,BK_row_05,BK_row_06,BK_row_07,BK_row_08,BK_row_09,BK_row_10,BK_row_11,BK_row_12,BK_row_13,BK_row_14,BK_row_15,BK_row_16,BK_row_17,BK_row_18,BK_row_19,BK_row_20,BK_row_21,BK_row_22,BK_row_23,BK_row_24 --cols 4 --res 1920x1440 --spp 32 ;;
    a2) $L $O/other.png --only BK_single_01,BK_single_02,BK_single_03,BK_single_04,BK_single_05,BK_single_06,BK_single_07,BK_single_08,BK_single_09,BK_single_10,BK_single_11,BK_single_12,BK_stack_01,BK_stack_02,BK_stack_03,BK_stack_04,BK_open_01,BK_open_02,BK_open_03,BK_open_04,BK_open_05 --cols 10 --res 1920x1440 --spp 32 ;;
    f1) $L $O/f1.png --only BK_frame_01,BK_frame_02,BK_frame_03,BK_frame_04,BK_frame_05,BK_frame_06,BK_frame_07,BK_frame_08 --cols 4 --res 1600x900 --spp 40 ;;
    f2) $L $O/f2.png --only BK_frame_04 --res 1200x900 --spp 40 ;;
    f3) $L $O/f3.png --only BK_frame_05 --res 1200x900 --spp 40 ;;
    m1) $L $O/m1.png --only BK_map_01,BK_map_02,BK_map_03,BK_map_04 --cols 2 --res 1600x1200 --spp 32 ;;
    s3) $L $O/s3.png --only BK_stack_01,BK_stack_02,BK_stack_03,BK_stack_04,BK_single_01,BK_single_04,BK_single_06,BK_single_09,BK_single_11,BK_single_12 --cols 5 --res 1600x900 --spp 40 --pitch 22 --yaw 32 ;;
    o2) $L $O/o2.png --only BK_open_03 --res 1200x900 --spp 40 --pitch 25 ;;
    u1) $L $O/u1.png --only BK_row_08 --res 1600x900 --spp 40 --pitch 48 --yaw 25 ;;
    p1) $L $O/p1.png --only BK_page_01,BK_page_02,BK_page_03,BK_page_04,BK_page_05,BK_page_06,BK_page_07,BK_page_08 --cols 4 --res 1600x900 --spp 32 ;;
  esac 2>&1 | grep -E "Error|Saved"
  echo "DONE $j $(date +%T)"
done
echo ALLDONE
