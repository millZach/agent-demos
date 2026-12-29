from jacket import *
pants='15  /  Cargo trousers'
pockets='16  /  Bellows pockets'
denim=('383d52','373d53','323749','292d40')
ink='171724';shade='212435';lit='42485d'
p=Paint(652,812,-90,349,270,766,grad(-90,0,270,0,[(0,'252839'),(.12,'313549'),(.27,'393f55'),(.48,'31364c'),(.61,'32384b'),(.76,'393d51'),(.91,'2d3246'),(1,'242739')]))
D=p.draw;L=p.line
# waistband and curved fly
D('M-90 351 L270 349 L270 368 Q201 379 108 369 Q34 370 -90 379 Z','1819259c')
L('M-68 360 L-68 433',ink,1.48)
D('M-80 410 Q-43 415 -9 405 Q-37 419 -80 418 Z',shade)
D('M-90 421 Q-28 420 8 453 L-12 443 L16 466 Q-8 448 -41 436 Q-25 456 -14 492 L-42 450 L-37 460 L-73 435 Z','191b2a')
D('M-81 438 Q-45 464 -18 528 L-38 484 L-72 453 Z',shade)
D('M33 366 Q46 396 102 409 Q64 404 43 385 Z',shade)
L('M40 364 Q54 389 99 403 M44 367 Q61 388 101 400',ink,1.55)
L('M19 359 L22 425 L26 480 L22 523 L27 560 Q38 593 24 614 Q16 639 26 670 L17 706 L26 730 L12 748','222536',1.27)
L('M157 367 L157 411 L148 469 L152 512 L147 562 Q135 592 147 627 L157 689 L144 710 L148 753','222536',1.22)
L('M248 357 L248 423',ink,1.6)
D('M269 409 L251 414 Q226 428 175 430 L151 423 Q175 441 213 436 L246 428 L195 451 L225 444 L204 465 L265 433','1e2031')
D('M247 421 Q211 438 164 433 Q189 443 226 432 L261 426','141620')
D('M222 441 L256 439 L235 453 L214 477 L229 449 L190 487 Z','242638')
D('M114 399 Q87 419 117 444 L98 436 L105 448 Q65 435 62 394 L99 412 Z','25283b')
D('M26 483 L158 474 L154 546 Q100 558 43 549 L31 574 Z','181c2b')
# Graphic hard-edged creases over sculpted folds
D('M32 550 L54 537 L57 560 L40 585 L48 571 Z M-56 541 L-43 549 L-22 577 L-69 547 Z',shade)
D('M-92 548 C-74 578 13 611 2 625 Q-4 633 -49 596 L-76 606 Z','1d1f30')
D('M-66 560 L-61 585 L-28 586 Z M35 576 L74 595 L102 579 L97 551 Q128 594 61 606 Z','292c3d')
D('M90 578 Q124 570 156 554 L128 578 Q147 573 170 536 L145 579 L110 605 Z',shade)
D('M197 539 L225 570 L205 561 L234 594 L207 579 L177 541 Z M246 574 L255 596 L219 646 L206 642 L232 601 L218 613 Z',shade)
D('M10 648 C55 627 48 608 89 609 L152 585 C115 618 104 604 80 629 C64 634 29 660 15 675 Q-18 645 -6 649 Z','1e2030')
D('M101 624 L130 614 L162 582 C129 656 120 624 101 655 L77 684 Z','212333')
D('M-81 604 L-22 654 L5 699 Q-36 654 -50 654 L-80 674 Z','1c1f2e')
D('M-21 649 L13 692 L-18 663 Z M176 609 Q204 638 265 664 L253 686 L217 657 L241 674 L185 628 Z','202233')
D('M-87 665 L-62 677 Q-47 698 -21 717 L-47 714 L-25 730 L-85 720 Z M66 680 Q82 690 117 666 L129 644 Q133 670 117 684 L128 674 Q105 710 75 709 Z',shade)
D('M-30 720 Q7 697 54 700 L71 683 Q67 700 99 705 Q139 698 172 674 Q177 688 153 704 L166 702 Q130 714 92 719 Q35 739 31 749 L-3 742 L24 724 L2 726 L23 711 Q-22 727 -30 720','1c1e2d')
D('M158 708 Q170 701 195 684 Q203 682 210 696 Q237 710 274 706 L271 727 Q201 690 158 708 M177 716 L192 707 L249 730 L238 741 L203 730 L211 737 Z',shade)
D('M-85 714 L-30 727 L-64 723 Q-34 750 24 736 L59 721 L37 738 Q84 738 106 728 Q72 746 51 751 L-86 760 Z','222433')
D('M-90 741 Q-15 749 23 744 L15 750 L116 743 L190 749 L270 735 L270 790 L-90 790 Z','1b1d2b')
def legweight(s):
    def w(x,y,t):
        if t<473:
            # Let the center seam follow the pelvis and share leg influence
            f=smooth((t-370)/88)
            if abs(x)<.01:return {'Hips':1.-f*.87,'Thigh.L':f*.435,'Thigh.R':f*.435}
            return bw('Hips','Thigh'+suffix(s),f)
        if t<700:return bw('Thigh'+suffix(s),'Shin'+suffix(s),smooth((t-548)/83))
        return 'Shin'+suffix(s)
    return w
# U-shaped upper rings, shared median seam, one lower tube per leg
hip=[(346,54.8,7,39),(363,61,7,44),(380,69,7,48.5),(398,76,7.5,50.7),(410,78,8,51)]
leg=[(425,39.7,8,40,50),(441,41.7,8,39.5,48.5),(461,45,9,40,47.5),(491,50,9,39.5,46),(523,54,10,38,44.1),(543,56,10,36.5,43.3),(566,56.5,9,34.6,43),(579,60,8,35.6,45),(594,64,8,35,45.4),(607,65.5,8,33.4,42),(624,67,12,38,42.4),(640,70,16,37.6,41),(661,73,17,32.2,39),(675,73,17,34.1,43),(695,75,14,40,42),(706,76,15,40,38),(718,77,18,33.1,36),(728,78,17,24.5,38.7),(737,78,16,25.8,33.4),(743,78,16,22,29),(755,78,15,20.8,25)]
n=20;outer=14
tr=Mesh();table={}
def buildleg(s):
    wt=legweight(s)
    ids=[];us=[]
    for i,(t,r,y,d) in enumerate(hip):
        row=[];uv=[]
        for j in range(outer+1):
            a=pi*j/outer
            x=s*r*sp(sin(a),.93);b=y-d*sp(cos(a),.93)
            t1=t
            if j in [0,outer]:
                x=0;b+=min(4.,max(0,t-388)*.16)*cos(a)
            q=(x,b,t1);key=(i,j)
            if s<0 and j in [0,outer]:idx=table[key]
            else:idx=table[key]=tr.vert(q,wt,.73)
            row.append(idx)
            uv.append(p(j*18-69,t))
        ids.append(row);us.append(uv)
    for i,(t,x,y,r,d) in enumerate(leg):
        row=[];uv=[]
        for j in range(n):
            a=2*pi*(j-2)/n;f=1.;dz=0
            if t>=439:
                f+=(.027 if t<558 else .046)*sin(a*3+.35*i+.14*s*i)
                if t>600:f+=.019*sin(4*a-i*.71)
                dz=(3 if t<539 else (7 if t<721 else 3.6))*sin(a*2+i*.8+s*.32)
                if i in [7,11,14,16]:dz+=6*sin(a-.4*i)
            xx=x+r*sp(sin(a),.955)*f;yy=y-d*sp(cos(a),.955)*f
            if i==0:
                if j>=outer or j==0:
                    xx=0
                    frac=(n-j)%n/(n-outer);yy=y-27+frac*54
                    dz=2*sin(frac*pi)
                elif j in [1,13]:xx=10;yy=y-42*(1 if j==1 else -1)
            q=(s*xx,yy,t+dz);key=(i+10,j)
            if s<0 and i==0 and xx==0:idx=table[key]
            else:idx=table[key]=tr.vert(q,wt,.72)
            row.append(idx)
            u=(j*18-69 if j<=outer else (-69-(n-j)*6 if j>=17 else 183+(j-14)*29)) if i==0 else (-90+(j+3)%20*18)
            uv.append(p(u,t))
        ids.append(row);us.append(uv)
    for i in range(len(ids)-1):
        for j in range(outer if i<len(hip) else n):
            cs=[(i,j),(i+1,j),(i+1,(j+1)%n),(i,(j+1)%n)]
            verts=[ids[l][k] for l,k in cs];tc=[us[l][k] for l,k in cs]
            if i>=len(hip):
                if j==16:
                    tc[2]=p(270,leg[i+1-len(hip)][0]);tc[3]=p(270,leg[i-len(hip)][0])
            tr.face(verts if s>0 else verts[::-1],tc if s>0 else tc[::-1])
for s in [1,-1]:buildleg(s)
tr.build(pants)
# Cargo pockets. Curved bellows follow the leg, with twin studs and a center pleat
def pouchtex(flap):
    p=Paint(296,95 if flap else 240,0,0,100,100,grad(0,0,100,0,[(0,'1f2234'),(.12,'363b4d'),(.39,'393e50'),(.66,'353a4d'),(.87,'33374a'),(1,'191d2c')]))
    if not flap:
        p.rect(0,0,100,31,'17182786')
        for a in [6,39,61,94]:
            p.line([(a,7),(a+1,86),(a-.3,96)],'191d2b',1.)
            p.line([(a+1,26),(a+1.9,89)],'484b6077',.74)
        p.rect(0,96,100,4,'1e202d')
    else:
        p.rect(0,91,100,10,'202436')
        p.rect(1,3,98,8,'42485d')
        for x in [13,87]:
            p.ell(x+1,67,4.9,15,'151520')
            p.ell(x,62,4.4,13.7,grad(0,43,0,78,[(0,'b38a48'),(.45,'917039'),(1,'6c4829')]),'17131e',1.24)
            p.ell(x-1.5,56,1.4,4.8,'f2cc74')
    return p
def pocket(s,flap,tex):
    n=18;u=[0,.025,.11,.27,.48,.68,.89,.975,1]
    prof=[(0,1.1,.965),(1,4,1),(3,5,1),(22,5,1),(25,4,.985),(27,2,.94)] if flap else [(0,1,.93),(3,3,.99),(12,4,1),(58,6,1),(79,7.5,.99),(85,6,.94),(88,3,.9)]
    rows=[]
    for i,(t,d,k) in enumerate(prof):
        row=[];tt=458+t
        cx=45+(tt-461)*.146;cy=9.5
        for j in range(n):
            a=u[j if j<9 else 17-j]
            phi=radians(90+(a-.5)*(115 if flap else 108)*k)
            offset=d+(6 if flap else 0) if j<9 else (4 if flap else -5)
            if j in (0,8):offset-=2
            r=40-(tt-460)*.035+offset
            x=cx+sin(phi)*r;y=cy-cos(phi)*(r+.8)
            row.append((s*x,y,tt-6*sin(phi)+6*(1-sin(phi))))
        rows.append(row)
    grid(pockets,rows,'Thigh'+suffix(s),lambda i,j,v:tex(100*u[j%18 if j%18<9 else 17-j%18],prof[i][0]/prof[-1][0]*100),.79,'1c1d29')
for flap in [False,True]:
    tex=pouchtex(flap)
    for s in [1,-1]:pocket(s,flap,tex)
