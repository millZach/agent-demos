from compare import *
grid([Image.open('look/'+f+'pair.jpg') for f in ('front','side','back')],796,493,3,'last')
grid([Image.open('look/'+f+'.jpg') for f in ('digits','knuckles','details','portrait')],717,498,2,'parts')
grid([Image.open('look/'+f+'.png') for f in ('alignf','aligns')],885,311,1,'facealign')
