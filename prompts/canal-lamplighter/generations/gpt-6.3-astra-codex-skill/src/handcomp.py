from comp import sheet
for s in 'LR':
 sheet([f'test{s}{i}' for i in (1,13,14,15,16,17,18,19,20,21,33,35,37,39,41,53,55,57,59,61)],'moving'+s,(228,228),5)
 sheet([f'pose{s}{i}at{j}' for i in [1,21,41,61] for j in range(7)],'detail'+s,(212,212),7)
