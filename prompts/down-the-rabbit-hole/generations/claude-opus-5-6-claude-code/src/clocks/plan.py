import json,os
A=[("CLK_longcase_walnut",.50,.27,2.15,"standing"),("CLK_english_dial",.44,.16,.44,"wall"),("CLK_lantern",.17,.22,.75,"wall"),("CLK_regulator",.38,.18,1.25,"wall"),("CLK_pocketwatch",.20,.16,.05,"loose"),("CLK_tavern",.76,.18,1.40,"wall"),("CLK_bracket",.27,.18,.38,"standing"),("CLK_longcase_oak",.50,.26,2.10,"standing"),("CLK_skeleton",.27,.20,.40,"standing"),("CLK_movement",.13,.12,.16,"floating")]
json.dump([dict(name=a,w=w,d=d,h=h,tris=0,kind=k,moving=[],note="planned size") for a,w,d,h,k in A],open('/root/work/alice/assets/clocks.json','w'),indent=1)
