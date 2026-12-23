#!/bin/bash
# review.sh [spp] [only-regex]   the review pictures, on a card
cd /root/work/alice; V='review_reach_up@reach_up@112@eye0@27@reach
review_reach_up_left@reach_up@112@.0,.0,.0,.11,-.42,.01@60@reach
review_reach_up_end@reach_up@205@eye0@27@reach
review_reach_up_close@reach_up@205@.0,.0,.0,-.10,-.42,.03@75@reach
review_take_jar_grab@take_jar@52@eye-20@27@jar
review_take_jar@take_jar@145@eye-17@27@jar
review_take_jar_tip@take_jar@225@eye-19@27@jar
review_take_jar_thumb@take_jar@145@.06,.0,-.02,-.055,-.35,-.10@85@jar
review_take_jar_left@take_jar@145@.06,.0,.0,.04,-.33,-.19@80@jar
review_drift@drift@150@eye-15@27@drift
review_drift_close@drift@150@.0,.0,.0,-.09,-.42,-.07@75@drift
review_brace@brace@78@eye-50@27@brace
review_brace_close@brace@78@.0,.0,.0,-.13,-.43,-.36@75@brace
review_rest@rest@200@eye-68@27@rest
review_rest_close@rest@200@-.12,-.10,-.05,-.255,-.31,-.415@65@rest
review_nails@rest@200@-.19,-.28,-.24,-.255,-.335,-.415@75@rest
review_nails_top@test@1@-.115,-.62,.13,-.115,-.485,0@80@back
review_back@test@1@-.02,-.22,.17,-.125,-.40,0@62@back
review_open@test@1@-.12,-.46,.44,-.12,-.42,0@62@back
h_t1@brace@14@eye-20@27@brace
h_t2@brace@30@eye-20@27@brace
h_t3@brace@46@eye-40@27@brace
h_t4@drift@30@eye-15@27@drift
h_t5@drift@230@eye-15@27@drift
h_t6@drift@310@eye-15@27@drift
review_wrist@rest@200@-.14,-.10,-.20,-.265,-.225,-.415@80@rest'
[ -n "$2" ] && V=$(echo "$V" | grep -E "$2")
T=6 bin/blg src/hands/shot.py out/hands ${FILE:+--file $FILE} --jar --ev ${EV:-.6} --res 1920x1200 --spp ${1:-96} --views "$(echo "$V" | paste -sd';')" 2>&1 | grep -E 'rror:|^SHOT|line [0-9]'; date
