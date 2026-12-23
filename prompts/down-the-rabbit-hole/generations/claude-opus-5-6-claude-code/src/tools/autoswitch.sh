#!/bin/bash
# autoswitch.sh <out dir> <jobs> : waits until the queue's file /root/share/gpu/own names alice, then lets the render script run <jobs> pieces at once
cd /root/work/alice; o=$1; j=$2
until grep -qi alice /root/share/gpu/own 2>/dev/null; do sleep 15; done
echo $j > $o/JOBS; echo "$(date -u +%H:%M:%S) OWN SLOTS, JOBS $j"
