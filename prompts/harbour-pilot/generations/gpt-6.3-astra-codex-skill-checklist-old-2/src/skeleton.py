from hands import *
def skeleton():
    bone('Root',(0,563,822),(0,563,772),None)
    bone('Hips',(0,566,374),(0,558,297),'Root')
    bone('Spine',(0,558,297),(0,563,232),'Hips')
    bone('Chest',(0,563,232),(0,565,144),'Spine')
    bone('Neck',(0,565,144),(0,553,88),'Chest')
    bone('Head',(0,553,88),(0,555,29),'Neck')
    bone('Bun',(0,593,78),(0,608,88),'Head')
    bone('Whistle',(2,502,192),(2,499,214),'Chest')
    bone('Glass',(34,506,301),(52,501,400),'Hips')
    bone('Hawser',(-35,508,294),(-46,496,427),'Hips')
    bone('Vent',(0,624,341),(0,653,604),'Hips')
    for s in [1,-1]:
        l=side(s)
        def add(name,A,B,parent):
            bone(name+l,np.array(A)*[s,1,1],np.array(B)*[s,1,1],parent)
        add('Eye',(11,532.4,59),(11,524,59),'Head')
        add('Curl',(28,539,62),(33,543,99),'Head')
        add('Scarf',(26,518,170),(30,504,256),'Chest')
        add('Skirt',(61,518,334),(97,515,608),'Hips')
        add('Tail',(61,612,339),(89,639,601),'Hips')
        add('Clavicle',(18,565,151),(65.9,568.6,167.5),'Chest')
        add('UpperArm',(65.9,568.6,167.5),(101,587,259),'Clavicle'+l)
        add('Forearm',(101,587,259),(146.8,574.3,346.9),'UpperArm'+l)
        add('Hand',(146.8,574.3,346.9),(163,574,390),'Forearm'+l)
        for k,name in enumerate(digits):
            for i in range(3):
                add(name+str(i+1),yawhand(joints[k][i]),yawhand(joints[k][i+1]),('Hand' if i==0 else name+str(i))+l)
        add('Thigh',(34,566,377),(54,567,556),'Hips')
        add('Shin',(54,567,556),(70,583,765),'Thigh'+l)
        add('Foot',(70,583,765),(77,527,808),'Shin'+l)
        add('Toe',(77,527,808),(80,497,811),'Foot'+l)
