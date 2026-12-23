#!/usr/bin/env bash
# Fetches the few notes the score uses from VSCO 2 Community Edition (real recorded instruments, CC0, https://github.com/sgossner/VSCO-2-CE). bash tools/strings.sh
cd "$(dirname "$0")/.." || exit 1; mkdir -p sfx/strings; B=https://raw.githubusercontent.com/sgossner/VSCO-2-CE/master/Strings
{ for n in A2 B1 B3 C1 C3 D2 D4 E1_v1 E3 F2 F4 G1 G3; do case $n in E1_v1) f=susvib_E1_v1_1.wav;; *) f=susvib_${n}_v1_1.wav;; esac; echo "$B/Cello%20Section/susvib/$f cello_$f"; done
  for n in A3 B4 C4 D3 D5 E4 F%233 G4 B2 A2 G2; do echo "$B/Violin%20Section/susVib/VlnEns_susVib_${n}_v1.wav violin_${n/\%23/s}.wav"; done
  for n in A2 A4 A6 B3 B5 C3 C5 D2 D4 D6 E3 E5 F2 F4 F6 G3 G5; do echo "$B/Harp/KSHarp_${n}_mf.wav harp_$n.wav"; done
  for n in 'A%230' A1 C1 'C%232' D1 E1 'F%231' G0 'G%231'; do echo "$B/Solo%20Contrabass/SusVib/BKCtbss_SusVib_${n}_v1_rr1.wav bass_${n/\%23/s}.wav"; done; } > sfx/strings/list.txt
xargs -P 8 -L 1 sh -c 'test -s "sfx/strings/$1" || curl -s -f -m 60 -o "sfx/strings/$1" "$0" || echo "missing $1"' < sfx/strings/list.txt; ls sfx/strings/*.wav | wc -l; du -sh sfx/strings
