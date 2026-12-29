#!/bin/bash
magick reference.png -crop 465x846+0+0 +repage qa/front.png
magick reference.png -crop 225x846+450+0 +repage qa/profile.png
magick reference.png -crop 465x846+678+0 +repage qa/rear.png
magick reference.png -crop 540x842+1216+0 +repage qa/refHead.png
magick qa/front.png qa/cmp0.png qa/profile.png qa/cmp90.png +append qa/a.jpg
magick qa/rear.png qa/cmp180.png +append qa/c.jpg
magick qa/refHead.png qa/cmpHead.png +append qa/b.jpg
