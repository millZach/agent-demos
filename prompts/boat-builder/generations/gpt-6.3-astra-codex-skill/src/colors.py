from PIL import Image
import numpy as np
patches=[['boot',572,754,42,16],['sole',531,769,54,9],['pants',167,544,48,140],['apron',205,337,44,166],['back',895,320,89,188],['bib',222,209,65,45],['shirt',178,154,23,42],['backshirt',938,233,16,42],['collar',1455,435,27,25],['belt',271,294,33,12],['strap',898,135,9,10],['pouch',314,359,30,33],['straps',1394,468,28,129],['handle',161,399,10,26],['wood',157,311,35,20],['skin',113,277,20,12],['palm',61,370,26,26],['hair',601,24,37,28],['hair',928,33,38,41],['hair',1491,48,118,31],['neck',243,112,24,10],['face',1468,231,36,28],['face',1527,121,50,38],['shirt',1496,524,33,56],['bronze',1548,461,9,9]]
a=np.array(Image.open('reference.png').convert("RGB"))
if __name__=='__main__':
 for s,x,y,w,h in patches:print(s,np.median(a[y:y+h,x:x+w].reshape(-1,3),0).astype(int))
