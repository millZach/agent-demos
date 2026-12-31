"""Makes the table ANSUR in src/crowd2/form.py again: python3 publish/sources/clothes/ansur.py <male.csv> <female.csv>
measure (cm) = a + b * height (cm) + c * BMI + d * age, per sex (men, women), last number = standard deviation of the rest (cm).
Files: ANSUR_II_MALE_Public.csv and ANSUR_II_FEMALE_Public.csv from https://tools.openlab.psu.edu/publicData/ (about: https://www.openlab.psu.edu/ansur2/)"""
import csv, sys

import numpy as np

K="acromialheight biacromialbreadth bideltoidbreadth neckcircumference neckcircumferencebase chestcircumference waistcircumference waistbreadth waistdepth buttockcircumference hipbreadth buttockdepth thighcircumference lowerthighcircumference calfcircumference anklecircumference bicepscircumferenceflexed forearmcircumferenceflexed wristcircumference shoulderlength shoulderelbowlength radialestylionlength crotchheight waistheightomphalion trochanterionheight cervicaleheight suprasternaleheight axillaheight chestheight tenthribheight iliocristaleheight interscyei waistbacklength shouldercircumference buttockheight kneeheightmidpatella tibialheight footlength footbreadthhorizontal chestdepth".split()
out={}
for s,f in (("m",sys.argv[1]),("f",sys.argv[2])):
    R=[{k.lower():v for k,v in r.items()} for r in csv.DictReader(open(f,encoding="latin-1"))]
    H=np.array([float(r["stature"]) for r in R])/10; kg=np.array([float(r["weightkg"]) for r in R])/10; age=np.array([float(r["age"]) for r in R]); B=kg/(H/100)**2
    A=np.stack([np.ones(len(H)),H,B,age],1)
    for k in K:
        y=np.array([float(r[k]) for r in R])/10; c,*_=np.linalg.lstsq(A,y,rcond=None); sd=(y-A@c).std()
        out.setdefault(k,{})[s]=[round(float(v),4) for v in c]+[round(float(sd),2)]
print("ANSUR = {")
for k in K: print(f'    "{k}": ({tuple(out[k]["m"])}, {tuple(out[k]["f"])}),')
print("}")
