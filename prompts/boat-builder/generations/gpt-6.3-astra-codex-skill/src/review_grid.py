from compare import *
def padded_crop(box):
    im=Image.new("RGB",(box[2]-box[0],box[3]-box[1]),(210,209,211))
    im.paste(ref,(-box[0],-box[1]))
    return im
def scaled(im,h):return im.resize((int(im.width*h/im.height),h),Image.Resampling.LANCZOS)
pairs=[('face',(1318,-21,1775,436),547),('head_90',(529,-2,679,148),487),('shirt',(109,86,399,311),530),('shirt_180',(795,85,1085,310),530),('tools',(119,252,389,451),520),('tools_180',(805,252,1075,451),520),('palm',(379,322,490,453),441),('palm_180',(704,322,815,453),441),('pants',(126,506,382,762),496),('boots',(124,644,384,800),404),('heel_90',(510,678,655,787),436),('arm',(319,200,477,440),458)]
for f,box,h in pairs:
 try:join('pair_'+f,[scaled(padded_crop(box),h),scaled(open0(f),h)])
 except FileNotFoundError:pass
for k,ff in [('full',['body_40','body_-90','body_90','game_160']),('expressions',['h1_p0','h21_p0','h41_p0','h61_p0']),('right',['h1_r0','h21_r0','h41_r0','h61_r0']),('backhands',['h1_r180','h1_p180','h21_p180','h41_r180']),('back2',['h21_r180','h41_p180','h61_p180','h61_r180'])]:
 try:join(k,[scaled(open0(f),620 if k=='full' else 384) for f in ff])
 except FileNotFoundError:pass
