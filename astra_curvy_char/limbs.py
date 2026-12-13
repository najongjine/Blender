"""Paired appendages are modelled once, including the welded crotch strip."""
from math import sin, cos, pi
from hands import add_hand
from feet import add_foot


def arm(c, socket):
    shoulder = [
        (143,-46,1170),(147,-42,1203),(149,-23,1234),(150,6,1246),
        (149,35,1234),(147,52,1203),(143,56,1170),(137,47,1140),
        (131,30,1117),(129,6,1108),(131,-18,1117),(137,-35,1140)]
    deltoid = [
        (159,-40,1145),(166,-34,1171),(176,-17,1198),(180,6,1211),
        (176,29,1198),(166,47,1172),(159,53,1146),(149,47,1123),
        (142,28,1100),(137,7,1092),(142,-14,1100),(149,-32,1123)]
    for points in [shoulder,deltoid]:
        ring = c.ring(points)
        c.bridge(socket,ring)
        socket = ring
    # Position and the local X,Y radii, plus tilt of the plane of the loop.
    path = [
        (168,8,1124,28,43,33),(178,9,1104,31,42,26),
        (190,10,1083,33,41,21),(201,11,1061,34,40,19),
        (212,12,1039,34,39,16),(223,13,1018,34,38,16),
        (234,14,998,34,37,16),(242,15,980,35,36,17),
        (248,16,968,36,35,18),(256,15,954,37,36,20),
        (267,13,937,37,37,22),(280,10,918,35.5,36,23),
        (293,7,899,33,34,23),(306,4,880,30,32,21),
        (320,0,860,27,29,19),(332,-3,841,24,27,17),
        (342,-6,821,21.5,25,14),(350,-8,803,20,23,12),
        (362,-10,785,20,23,12)]
    for x,y,z,a,b,tilt in path:
        ring = []
        for j in range(12):
            t = pi*j/6
            ring.append(c.v(x+a*sin(t),y-b*cos(t),z+tilt*sin(t)))
        c.bridge(socket,ring)
        if z in (968,785):
            c.groups['Wrist' if z==785 else 'Elbow'].update(ring)
        socket = ring
    add_hand(c,socket)


def leg(c, pelvis, cleft):
    mid = c.ring([(0,51,703),(0,31,701),(0,15,700),(0,0,700),
                  (0,-16,700),(0,-32,702),(0,-48,707)])
    c.groups['Crotch saddle'].update(mid)
    c.split_pole(pelvis[-1],cleft,mid[0],(12,66,702))
    root = pelvis[2:]+mid+pelvis[:2]
    # Upper adductor surface fans away from the perineal strip.
    transition = [
        (66,-102,693),(92,-112,693),(118,-111,693),(146,-99,694),
        (171,-79,694),(189,-44,693),(196,-6,692),(193,22,683),
        (184,48,675),(168,69,668),(146,84,662),(119,92,659),
        (91,93,658),(62,85,662),(36,71,672),(20,54,679),
        (13,36,682),(10,15,683),(9,-4,684),(11,-26,684),
        (14,-45,685),(20,-63,687),(30,-79,690),(46,-91,692)]
    ring = c.ring(transition)
    c.bridge(root,ring)
    # Each row contains z, inner/outer x, anterior/posterior y. Keep the
    # thigh loops slightly oblique until they run clear of the gluteal fold.
    path = [
        (652,11,193,-113,91),(624,15,186,-109,86),(596,19,181,-105,80),
        (569,23,173,-100,74),(544,28,164,-95,68),(521,32,157,-89,61),
        (500,35,153,-85,56),(482,37,150,-83,53),(465,38,149,-82,52),
        (449,40,149,-81,52),(432,45,151,-78,55),(415,51,155,-71,62),
        (398,54,159,-65,69),(380,55,163,-60,75),(362,56,166,-56,80),
        (345,57,168,-54,83),(326,59,168,-51,84),(306,61,167,-48,83),
        (286,64,163,-45,81),(266,68,160,-42,78),(247,72,156,-40,74),
        (229,76,153,-39,69),(212,78,150,-38,67),(196,80,148,-38,65),
        (181,81,146,-38,62),(168,82,145,-39,59),(156,82,144,-40,56),
        (144,81.5,144.5,-41,53),(130,81,145,-43,51)]
    for z,xi,xo,front,back in path:
        row = []
        for i in range(24):
            twist = max(0,(z-560)/92)
            t = (i-twist)*pi/12
            x = (xo+xi)/2 + (xo-xi)*.506*sin(t)
            y = (front+back)/2 - (back-front)*.506*cos(t)
            row.append(c.v(x,y,z+twist*twist*14*cos(t)))
        c.bridge(ring,row)
        if z in (465,345,130):
            c.groups[{465:'Knee',345:'Calf',130:'Ankle'}[z]].update(row)
        ring = row
    add_foot(c, ring)
