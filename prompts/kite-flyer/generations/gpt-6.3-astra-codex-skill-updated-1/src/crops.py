from PIL import Image
r=Image.open('reference.png')
for i,b in enumerate([(23,7,458,398),(25,282,428,757),(503,0,695,760),(761,0,1231,758),(1195,20,1960,740),(542,13,665,145)]):
 k=[2,2,2,1,1,6][i];r.crop(b).resize(((b[2]-b[0])*k,(b[3]-b[1])*k)).save('checks/ref%d.png'%i)
