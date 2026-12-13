"""Torso, limb saddles and feature loops. +X control points in millimetres."""
from math import sin, cos, pi, sqrt
from cage import mix, perimeter, disc


def circle_square(u, v):
    return u*sqrt(1-.5*v*v), v*sqrt(1-.5*u*u)


def chest(c, rim):
    # Start at upper medial corner, walk clockwise from the front.
    root = [
        (11,-86,1177),(25,-89,1181),(41,-90,1183),(58,-89,1183),
        (76,-85,1182),(91,-78,1177),(104,-71,1168),
        (116,-65,1152),(126,-60,1131),(135,-57,1105),
        (137,-57,1082),(128,-61,1063),(115,-66,1051),
        (99,-73,1044),(81,-79,1042),(62,-84,1041),
        (44,-87,1044),(28,-91,1047),(14,-93,1053),
        (9,-96,1066),(7,-100,1087),(6,-100,1111),
        (6,-95,1134),(7,-90,1158)]
    slope = [
        (23,-101,1159),(37,-104,1164),(51,-105,1166),(65,-104,1166),
        (79,-100,1164),(92,-95,1158),(104,-90,1149),
        (117,-86,1136),(128,-83,1118),(136,-82,1098),
        (134,-82,1081),(127,-85,1066),(114,-89,1055),
        (100,-94,1049),(83,-100,1045),(67,-104,1044),
        (51,-105,1046),(36,-105,1052),(24,-105,1060),
        (15,-105,1073),(11,-108,1090),(10,-108,1110),
        (12,-104,1128),(16,-101,1145)]
    fullness = [
        (34,-117,1140),(46,-119,1146),(58,-120,1149),(70,-119,1149),
        (83,-117,1147),(94,-114,1142),(105,-110,1135),
        (115,-108,1124),(123,-107,1111),(128,-106,1096),
        (127,-105,1082),(121,-105,1069),(111,-109,1059),
        (98,-113,1053),(84,-116,1050),(70,-118,1049),
        (56,-118,1051),(43,-117,1056),(32,-116,1065),
        (23,-115,1076),(19,-116,1091),(18,-117,1105),
        (21,-116,1119),(26,-116,1131)]

    def pole(u, v):
        u,v = circle_square(u,v)
        x = 76 + 43*u - 3*v
        z = 1092 + 41*v + 6*v*v
        y = -149 + (19 + 8*u)*u*u + 19*v*v - 2*v**3
        return x,y,z
    cap = [pole(i/3-1,1-j/3) for i,j in perimeter(6,6)]
    grid = disc(c,rim,6,[root,slope,fullness,cap],pole)
    c.groups['Bust apex'].add(grid[3,3])


def rump(c, rim):
    # Posterior patch. Ordered from sacrum toward the iliac crest, then
    # medially along the fold. Short return edges form the inner wall.
    roll = [
        (13,100,876),(34,103,876),(55,102,875),(76,98,873),
        (97,91,870),(116,81,867),(132,67,863),(144,51,858),(152,33,853),
        (162,34,837),(171,34,818),(178,34,797),(184,34,776),
        (188,34,755),(190,33,737),(190,34,722),
        (185,51,709),(175,69,701),(158,86,694),(139,97,688),
        (114,104,684),(88,107,683),(63,106,684),(40,101,688),(21,92,694),
        (8,87,712),(3,89,728),(2,94,747),(2,98,772),
        (3,102,799),(6,110,825),(9,109,851)]
    pad = [
        (25,112,856),(42,114,855),(58,113,854),(75,111,853),
        (92,106,851),(108,100,848),(123,91,844),(137,79,840),(149,64,834),
        (157,64,820),(164,64,805),(170,64,789),(175,64,771),
        (178,64,754),(179,64,738),(177,66,725),
        (172,76,715),(161,89,707),(146,101,700),(130,111,694),
        (112,118,690),(92,122,688),(72,122,688),(51,119,691),(32,113,696),
        (16,106,710),(7,109,725),(4,114,741),(4,118,763),
        (5,120,787),(9,122,809),(16,119,835)]

    def dome(u,v):
        # A wider lateral radius carries the pad into the greater trochanter.
        u,v = circle_square(u,v)
        x = 80 + (72 + 12*u)*u - 4*v
        z = 758 + 66*v + 8*v*v + 5*u*u
        y = 149 - (28 + 6*u)*u*u - (20 - 4*v)*v*v - 3*u*v
        return x,y,z

    cap = [dome(i*.25-1,1-j*.25) for i,j in perimeter(8,8)]
    # Pull the grid corners out a little to avoid a long diagonal transition.
    cap = [mix(a,b,0.28) for a,b in zip(cap,pad)]
    grid = disc(c,rim,8,[roll,pad,cap],dome)
    c.groups['Glute apex'].add(grid[4,4])


def shell(rx, yf, yb, z, side=0):
    return [(rx*sin(i*pi/16), side+(yf-side)*cos(i*pi/16) if i<8
             else side+(side-yb)*cos(i*pi/16),z) for i in range(17)]


def torso(c):
    # The 17 columns span sternum -> flank -> spine. At the deltoid they
    # split and wrap front/back around a 2 by 4 opening for the arm.
    rows = [
        [(39.5*sin(i*pi/16), 2.5-43.6*cos(i*pi/16),
          1300+(.010/.044)*(2.5-43.6*cos(i*pi/16))) for i in range(17)],
        [(40.3*sin(i*pi/16), 2.5-44.8*cos(i*pi/16),
          1280+(.010/.044)*(2.5-44.8*cos(i*pi/16))) for i in range(17)],
        [(0,-46,1257),(12,-45,1257),(24,-43,1258),(37,-39,1259),
         (46,-34,1255),(54,-27,1256),(60,-19,1257),(65,-8,1258),
         (66,6,1259),(65,21,1260),(60,33,1262),(54,43,1264),
         (49,48,1266),(36,50,1267),(24,50,1267),(12,51,1267),(0,51,1267)],
        [(0,-55,1232),(16,-55,1234),(33,-54,1237),(50,-52,1239),
         (69,-47,1240),(87,-42,1241),(103,-34,1242),(117,-22,1246),
         (123,6,1252),(117,34,1246),(103,46,1242),(87,57,1239),
         (69,64,1238),(50,68,1238),(33,70,1239),(16,70,1239),(0,69,1239)],
        [(0,-75,1199),(17,-75,1200),(35,-74,1202),(53,-72,1203),
         (71,-68,1204),(88,-63,1206),(103,-55,1207),(118,-44,1211),
         None,(118,53,1211),(104,65,1209),(89,75,1208),
         (73,82,1207),(55,86,1206),(36,89,1206),(17,89,1206),(0,88,1206)]]
    # The pectoral patch replaces the interior of columns 0..6.
    for z, mid, x6, y6, x7,y7,yr,rx,b in [
        (1170,-83,105,-48,115,-42,56,123,94),
        (1140,-90,111,-41,116,-33,46,128,95),
        (1110,-98,114,-37,117,-19,31,119,93),
        (1081,-99,120,-33,126,-17,24,128,90),
        (1053,-96,114,-35,119,-17,20,121,86)]:
        section = shell(rx,mid,b,z,4)
        section[:7] = [(0,mid,z)] + [None]*5 + [(x6,y6,z)]
        section[7]=(x7,y7,z)
        section[8]= None if z>1110 else (rx,5,z)
        section[9]=(x7,yr,z)
        if z>=1140:
            section[10]=(107,yr+11,z)
            section[11]=(95,b-10,z)
        rows.append(section)
    rows.append(shell(116.5,-92,77,1029,-1))
    for z,w,f,b in [(1007,110,-90,68),(985,105,-87,67.5),
                    (963,108,-87,69),(934,125,-90,77),(901,144,-96,95)]:
        rows.append(shell(w,f,b,z,-7))
    # Arc from lower abdomen to the inguinal crease. Columns past the hip
    # are replaced by the rear annuli. Center points roll under the pelvis.
    for z,w,f,b,spine,side in [
        (877,156,-99,99,877,-6),(853,166,-100,102,853,-6),
        (830,175,-100,98,829,-5),(807,183,-99,92,803,-3),
        (784,189,-97,84,778,0),(761,194,-95,75,753,2),
        (738,196,-91,70,724,4)]:
        sec = shell(w,f,b,z,side)
        sec[9:]=[None]*7+[(0,b,spine)]
        # round the anterior thigh roots
        blend = max(0,(872-z)/134)
        for j in range(8):
            x,y,zz = sec[j]
            sec[j] = mix((x,y,zz), [(0,-91,738),(28,-91,739),(55,-95,741),
                       (84,-103,742),(115,-105,743),(146,-94,742),
                       (174,-72,740),(191,-37,739)][j],blend**1.4)
        rows.append(sec)
    rows.append([
        (0,-63,715),(23,-77,717),(51,-92,718),(79,-106,719),
        (111,-110,720),(144,-100,721),(171,-79,720),(190,-41,717),
        (197,2,715),(194,33,702),(183,59,693),(164,79,686),
        (137,90,682),(104,95,680),(71,94,680),(34,84,689),(0,62,708)])
    assert len(rows)==24
    # A half-grid inset at the umbilicus supplies two extra rings for the
    # recess. After reflection these are continuous four-sided quad bands.
    rows[14][0] = None
    ids = [[c.v(*p) if p else None for p in row] for row in rows]
    rim = [ids[13][0],ids[13][1],ids[14][1],ids[15][1],ids[15][0]]
    for extent in (15,8):
        midz = 925 + (extent-8)*.43
        row = c.ring([(0,-91,midz+extent*1.2),(extent,-90,midz+extent),
                      (extent,-93,midz),(extent,-93,midz-extent),
                      (0,-94,midz-extent*1.2)])
        c.bridge(rim,row,False)
        rim = row
    core = c.v(0,-90,925)
    c.f(rim[0],rim[1],rim[2],core)
    c.f(core,rim[2],rim[3],rim[4])
    c.groups['Navel'].add(core)
    for j in range(23):
        for i in range(16):
            if i==0 and 13<=j<15:
                continue
            if j==1:
                continue
            if (3<=j<7 and 7<=i<9) or (4<=j<10 and i<6) or (j>=15 and i>=8):
                continue
            c.f(ids[j][i],ids[j][i+1],ids[j+1][i+1],ids[j+1][i])
    # Extra neck rows redistribute density between the 64-point seam and
    # the broad trapezius. The expansion is more gradual close to the seam.
    top = ids[1]
    for t in (.32,.65):
        strip=[]
        for a,b in zip(rows[1],rows[2]):
            x,y,_ = mix(a,b,t**1.6)
            strip.append(c.v(x,y,a[2]+t*(b[2]-a[2])))
        c.bridge(top,strip,False)
        top=strip
    c.bridge(top,ids[2],False)
    chest(c,[ids[4+j][i] for i,j in perimeter(6,6)])
    rump(c,[ids[15+j][16-i] for i,j in perimeter(8,8)])
    socket = [ids[5][7],ids[4][7],ids[3][7],ids[3][8],ids[3][9],
              ids[4][9],ids[5][9],ids[6][9],ids[7][9],ids[7][8],
              ids[7][7],ids[6][7]]
    c.groups['Neck seam'].update(ids[0])
    c.groups['Shoulder saddle'].update(socket)
    c.groups['Cleft'].update(row[16] for row in ids[15:])
    return socket,ids[-1],ids[-2][16]
