"""python src/trunk_foilcomp.py <new.jpg> <out.jpg>   the photograph, the present still 4 and the new one, same piece of the picture, one above the other"""
import cv2, sys, numpy as np
W = 1700; L = lambda t, a: cv2.putText(cv2.putText(a, t, (14, 40), 0, 1.1, (0, 0, 0), 6), t, (14, 40), 0, 1.1, (255, 255, 255), 2)
def cut(f, b): a = cv2.imread(f); h, w = a.shape[:2]; a = a[int(b[1] * h):int(b[3] * h), int(b[0] * w):int(b[2] * w)]; return cv2.resize(a, (W, int(a.shape[0] * W / a.shape[1])), interpolation=cv2.INTER_AREA if a.shape[1] > W else cv2.INTER_CUBIC)
B = (.06, .36, .83, .82); cv2.imwrite(sys.argv[2], np.vstack([L("photograph", cut("look/trunk/foil/photo_crop.jpg", (0, 0, 1, 1))), L("present", cut("review/stills/4_new.jpg", B)), L("new", cut(sys.argv[1], B))]), [1, 90])
