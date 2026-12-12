from interior import *
from refine import *
def berthing():
    for s in (-1,1):
        with space(scale=(s,1,1)):
            # Deep diagonal knees on the opening, with service pockets and bolted sill.
            for y in (8.84,9.49):
                profile=[(4.79,7.671),(6.35,6.017),(6.744,6.18),(6.73,7.97),(4.81,8.03)]
                slab((0,y,0),profile,.396,'navy',.036)
                beam((4.91,y-.213,7.725),(6.284,y-.213,6.251),.169,.109,'titan',.019)
                for j in range(6):
                    bolt((5.129+.205*j,y-.274,7.491-.214*j),.035,'Y','metal',True)
            for y in (7.998,8.521,9.049):
                panel((6.184,y,4.214),.743,.676,6.616,.102,'trim',.026,'Z')
                for z in (1.42,2.632,4.268,5.416):
                    panel((6.184,y-.376,z),.604,.806,.151,.095,'gun',.009)
                    screwline((6.006,y-.455,z-.289),(6.356,y-.455,z-.289),3,.032,'metal')
                    for i in (-1,1):box((6.184+.121*i,y-.448,z+.046),(.102,.032,.438),'bone',.011,(0,.36,0))
            # Short recessed tie rings on bolted sockets.
            for j in range(9):
                y=-4+j*1.465
                panel((3.149,y,.029),.215,.131,.016,.028,'gun',.002,'Z')
                for i in (-1,1):
                    bolt((3.149+.11*i,y,.034),.016,'Z','metal',True)
                    connector((3.149+.074*i,y-.037,.041),(3.149+.074*i,y+.036,.041),.018)
            for y in (-3.046,-.147,2.651,5.417):
                with space((1.643,y,7.822)):
                    box((0,0,.23),(2.118,.159,.38),'navy',.041)
                    for z in (-.06,.088):
                        bolt((-.465,-.086,z),.042,'Y','titan')
            for y in (-4.91,-.117,4.441):
                # Deck to wall junction, hidden fasteners on inward lip
                with space((4.81,y,.322)):
                    slab((0,.0,.0),[(-.346,-.314),(.313,-.317),(.323,.414),(-.048,.196)],.266,'trim',.022)
                    for i in (-1,1):bolt((.036+i*.127,-.145,-.095),.031,'Y','chrome')
    with space((-6.386,3.72,0),(0,0,pi/2)):
        for x in (-1.116,1.146):
            box((x,.119,1.321),(.313,.826,2.673),'navy',.052)
            cable_ladder((x,-.309,.092),(x,-.309,2.613),.034,3,(.088,0,0))
            for z in (.708,1.939):
                inlay((x+.089,-.384,z),.371,.124,'trim',.129)
                screwline((x-.034,-.455,z),(x+.216,-.455,z),2,.017)
            box((x,-.157,2.583),(.574,.622,.249),'gun',.028)
        for z in (2.52,2.61):
            conduit((-1.162,-.186,z),(1.22,-.186,z),.034,'titan',.352)
        # Pilaster and bearer plates under the upper gallery
        for x in (-5.496,-2.011,2.088):
            slab((x,-.882,2.52),[(-.148,-.411),(.148,-.411),(.151,.442),(-.147,.443)],1.34,'trim',.028)
            beam((x,-.266,1.815),(x,-1.58,2.924),.228,.151,'trim',.019)
            screwline((x,-1.565,2.432),(x,-1.565,2.897),3,.035)
        for y in (-1.36,-1.158):
            conduit((-7.574,y,2.862),(3.812,y,2.862),.055,'gasket',1.526)
        for t in range(8):
            x=2.95-t*1.32
            for z in (3.023,3.142):
                bolt((x,-1.668,z),.027,'Y','metal',True)
        light((0,-1.236,2.461),(0,-.114,.875),50.4,.913,(1,.642,.353),width=.279)
        light((-2.334,-2.17,5.638),(-1.438,.0,3.751),79,1.736,(1,.669,.377),width=.447)
        label((-.714,-.197,5.428),'BERTH',.136,'gun')
        label((.846,-.197,5.428),'DECK    C',.112,'gun')
    # Dark cross members interlace the ceiling light troughs
    for y in (-4.161,.673,4.692,7.176):
        box((0,y,7.478),(13.743,.363,.371),'trim',.049)
        box((0,y-.156,7.372),(13.146,.236,.108),'navy',.014)
        for i in range(13):
            x=-5.929+.967*i
            plate((x,y-.211,7.513),.58,.202,'gun',.119,.028)
            for k in (-1,1):bolt((x+.208*k,y-.286,7.504),.033,'Y','titan',True)
    for x in (-3.984,4.148):
        for j in range(3):conduit((x+.154*j,-7.673,7.619),(x+.154*j,8.49,7.619),.063,'titan' if j==2 else 'gun',1.32)
    with space((3.697,-9.79,0),(0,0,.323)):
        # Hinged threshold and worn handle collars in the close foreground.
        for z in (1.58,3.41):
            plate((-1.321,-.404,z),.417,.296,'gun',.132,.039)
            for k in (-1,1):
                for j in (-1,1):bolt((-1.281+.137*k,-.483,z+.094*j),.023,'Y','chrome',True)
            connector((-1.216,-.424,z),(-1.216,-.572,z),.074,'titan')
        for z in (1.896,3.073):
            cyl((-1.216,-.659,z),(-1.216,-.659,z+.079),.054,'brass',.004)
        for x in (-1.777,1.789):
            screwline((x,-.272,.437),(x,-.272,4.573),12,.024,'chrome')
        box((.216,-.081,.094),(2.814,.319,.182),'gun',.024)
        for j in range(13):
            box((-1.066+j*.214,-.114,.182),(.067,.201,.029),'titan',.004,(0,0,-.345))
    # low warm reflected light into the windscreen, handles and guide rails
    for x in (-3.746,2.322):
        light((x,-5.146,1.522),(x*.226,-2.494,.058),33,.751,(1,.654,.313),width=.209)
    light((3.679,-8.027,4.067),(2.17,-4.518,.064),114,3.644,(1,.73,.572),width=.589)
