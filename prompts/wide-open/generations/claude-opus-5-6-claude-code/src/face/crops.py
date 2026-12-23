"""crops of the still at 100 percent and the eyes and mouth at 300:   python face/crops.py _t"""
import sys
from PIL import Image
t = sys.argv[1]; p = f"look/face/s4{t}/{sys.argv[2] if len(sys.argv) > 2 else 3354}.png"; i = Image.open(p).convert("RGB"); i.crop((1000, 280, 1720, 1100)).save("look/face/s4/face.png"); a = i.crop((1080, 540, 1580, 760)).resize((1500, 660), 3); b = i.crop((1130, 870, 1480, 1060)).resize((1050, 570), 3); S = Image.new("RGB", (1500, 1230)); S.paste(a, (0, 0)); S.paste(b, (0, 660)); S.save("look/face/s4/eyes.png")
