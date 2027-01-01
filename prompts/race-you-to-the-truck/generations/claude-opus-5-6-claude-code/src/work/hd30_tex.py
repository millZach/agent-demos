import cv2, numpy as np, shutil
D = "/root/.config/blender/5.2/extensions/.user/user_default/mpfb/data/"; L = "/root/collie/lib/"; r = lambda n: cv2.imread(D + "skins/" + n)[:, :, :3].astype(np.float32)
def save(o, a): cv2.imwrite(L + o, np.clip(a, 0, 255).astype(np.uint8))
save("hd30_woman_skin.png", .6 * r("young_caucasian_female2/young_lightskinned_female_diffuse2.png") + .4 * r("middleage_caucasian_female/middleage_lightskinned_female_diffuse.png")); save("hd30_man_skin.png", .55 * r("middleage_caucasian_male/middleage_lightskinned_male_diffuse.png") + .45 * r("young_caucasian_male2/young_lightskinned_male_diffuse2.png"))
shutil.copy(D + "eyes/materials/bluegreen_eye.png", L + "hd30_woman_eye.png"); shutil.copy(D + "eyes/materials/brownlight_eye.png", L + "hd30_man_eye.png"); shutil.copy(D + "teeth/teeth_base/teeth.png", L + "hd30_teeth.png"); shutil.copy(D + "tongue/tongue01/tongue01_diffuse.png", L + "hd30_tongue.png")
for f in ("hd30_woman_eye.png", "hd30_teeth.png", "hd30_tongue.png"): print(f, cv2.imread(L + f, -1).shape)
a = [cv2.resize(cv2.imread(L + f)[:, :, :3], (500, 500)) for f in ("hd30_woman_eye.png", "hd30_teeth.png", "hd30_tongue.png")]; cv2.imwrite("/root/collie/dl/hd30/tx.jpg", np.hstack(a))
