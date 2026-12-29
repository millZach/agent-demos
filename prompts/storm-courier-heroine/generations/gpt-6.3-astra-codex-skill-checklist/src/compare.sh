#!/bin/bash
set -e
magick \( reference.png -crop 442x904+0+0 +repage \) tests/front.png \( reference.png -crop 200x904+440+0 +repage \) \( tests/port.png -crop 200x904+122+0 +repage \) \( reference.png -crop 396x904+662+0 +repage \) tests/rear.png +append tests/compare.png
magick \( reference.png -crop 605x712+1067+0 +repage \) \( tests/beauty.png -resize x712 \) +append tests/portrait.png
magick tests/starboard.png tests/three.png tests/hero.png +append tests/rot.png
magick tests/test_{run,crouch,reach,turn}.png +append tests/stress.png
magick tests/{blinktest,look}.png +append tests/express.png
