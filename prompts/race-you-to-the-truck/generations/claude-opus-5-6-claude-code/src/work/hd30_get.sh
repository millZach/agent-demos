cd /root/collie/dl/hd30
for p in makehuman_system_assets skins01 skins02 skins03 eyebrows01 eyelashes01 visemes01 visemes02 faceunits01 cheek01 nose01 ears01 bodyparts05; do
( curl -sL -m 20 https://static.makehumancommunity.org/assets/assetpacks/$p.html > page_$p.html
  u=$(grep -oE 'https?://[^ ">]*\.zip' page_$p.html | sort -u | head -1); l=$(sed 's/<[^>]*>/ /g' page_$p.html | grep -oiE 'CC0|CC-BY' | sort | uniq -c | tr '\n' ' ')
  curl -sL -m 1500 -o $p.zip "$u"; echo "$p | $u | $l | $(stat -c %s $p.zip)" >> packs.txt ) &
done; wait; echo ALL >> packs.txt
