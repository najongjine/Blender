"""Anatomical sections for the cranium, mandible and throat. Units are mm."""
from math import sin, cos, pi, sqrt, exp, asin
from cage import mix
from sculpt import Curve, ease, blend
from shared_spec import get_neck_seam_ring, get_neck_support_ring

# The facial meridian at the centre line, before the lip relief.
PROFILE = Curve((1322.5,-98),(1323.5,-101.3),(1326,-103.7),(1330,-105.4),
                (1336,-106.8),(1341,-108.3),(1346,-110.4),(1351,-111.2),
                (1356,-111.8),(1361,-112.3),(1367,-112.4),(1370,-113.0),
                (1374,-115.6),(1378,-119.9),(1382,-123.5),(1384,-124.0),
                (1387,-120.1),(1392,-113.7),(1397,-110.2),(1403,-107.6),
                (1411,-106.1),(1420,-106),(1430,-107.6),(1440,-110.2),
                (1455,-115.2),(1477,-118))
CHEEK = Curve((1322.5,-98),(1326,-103.7),(1330,-105.4),(1341,-108.3),
              (1351,-111.2),(1361,-112.3),(1370,-112.4),(1384,-111.7),
              (1397,-110.2),(1406,-108.2),(1420,-106),(1430,-107.6),
              (1440,-110.2),(1455,-115.2),(1477,-118))
WIDTH = Curve((1378,93.6),(1392,98.6),(1410,104.8),(1430,109.7),
              (1450,112.9),(1468,114.4),(1486,114.85))
BACK = Curve((1378,77),(1392,92),(1410,107.5),(1430,118.5),
             (1450,125.6),(1465,128.15),(1477,128.7))
BANDS = [1455,1447]+[1440-4.8*j for j in range(11)]+[1388,1384]
FOREHEAD = [1560,1556,1552,1548,1544,1539,1534,1529,1524,1519,1514,
            1509,1504,1498,1492,1486,1481,1477,1472,1466,1460]
LOWER = [1384,1380,1376,1372,1367,1361.5,1356,1351,1346,1341,1335.5,
         1330,1326,1323.5,1322.5]


def dome_radii(z):
    return (114.85*sqrt(1-((z-1486)/114)**2) if z>1486 else WIDTH(z),
            sqrt(1-((z-1477)/123)**2) if z>1477 else 1.)


def line(x,z):
    """Forehead and gently flattened facial plane with a narrow nasal dorsum."""
    rx,scale = dome_radii(z)
    s = min(1.,x/rx)
    u = 1-sqrt(max(0.,1-s*s))
    base = CHEEK(z) if z<=1477 else 5.35-123.35*scale
    facial = ease((1520-z)/72)
    y = base + (5.35-base)*u*(1-.53*facial*(1-s**4))
    if z<=1420:
        width = 5.8 + 2.8*exp(-((z-1396)/12)**2)
        y += (PROFILE(z)-CHEEK(z))*exp(-(x/width)**2)
    return y


def section(i,z):
    rx,scale = dome_radii(z)
    back = BACK(z) if z<=1477 else 5.35+123.35*scale
    t = i*pi/64
    dome = (rx*sin(t),5.35-123.35*scale*cos(t),z)
    if z>=1520:
        return dome
    edgex = rx*.846
    if i<=23:
        # Denser sampling over the nasal bridge and philtrum.
        x = (0.,2.65,5.6,9.1,13.25,17.6)[i] if i<=5 else 17.6+(edgex-17.6)*(i-5)/18
        p = x,line(x,z),z
    else:
        if i<=34:
            t = (i-23)/11
            y0 = line(edgex,z)
            y = blend(y0,-3,t)
            # Tangent-matched cubic at the temples.
            slope = (line(edgex,z)-line(edgex-.01,z))/.01
            x = blend(edgex,rx*sqrt(1-((8.35)/(back-5.35))**2),ease(t))
            x += t*(1-t)*((1-t)*(-3-y0)/slope - t*6.)
        elif i<=40:
            y = -3+(i-34)*26/6
            x = rx*sqrt(1-((y-5.35)/(back-5.35))**2)
        else:
            a = asin(17.65/(back-5.35))
            a += (pi/2-a)*(i-40)/24
            x,y = rx*cos(a),5.35+(back-5.35)*sin(a)
        p = x,y,z
    return mix(p,dome,ease((z-1440)/80))


# A full mandibular arch, with a short shelf behind the point of the chin.
JAW_GUIDES = [(0,0,-98,1322.5),(2,5.3,-97.65,1323.1),(6,18,-95,1327),
              (10,31,-89.7,1333),(15,46,-80.8,1340),(20,60,-68,1348),
              (25,71,-52,1356),(30,79,-35,1364),(34,82,-22,1368),
              (40,78,3,1364.5),(48,62,34,1358),(56,34,54,1352),
              (64,0,59,1349)]
JAW = [Curve(*[(row[0],row[k]) for row in JAW_GUIDES]) for k in range(1,4)]


def jaw(i):
    return tuple(c(i) for c in JAW)


def lower(i,h):
    if h==0:
        return section(i,1384)
    if h==len(LOWER)-1:
        return jaw(i)
    j = jaw(i)
    a = section(i,1384)
    t = (1384-LOWER[h])/61.5
    t = blend(t,h/(len(LOWER)-1),ease((i-9)/22))
    x,y,z = mix(a,j,t)
    x += sin(pi*t)*3.4*ease(i/17)
    # The nose relief falls away independently of the cheek.
    q = ease((23-i)/12)
    central = CHEEK(z) - CHEEK(1384)*(1-t) - t*(-98)
    y += q*(central + (PROFILE(z)-CHEEK(z))*exp(-(x/5.8)**2)
            - (1-t)*(PROFILE(1384)-CHEEK(1384))*exp(-(a[0]/5.8)**2))
    y -= 3.2*sin(pi*t)*ease(i/9)*ease((32-i)/18)
    return x,y,z


def cap(c, border):
    """Rounded cube top. The front and rear meridians cross a 32² grid."""
    def coord(i,j):
        u = sqrt(2)*sin(i*pi/64)
        v = sqrt(2)*sin((j-16)*pi/64)
        a,b = u*sqrt(1-v*v/2),v*sqrt(1-u*u/2)
        r2 = min(1,a*a+b*b)
        z = 1486+114*sqrt(1-r2*(1-(74/114)**2))
        rx,ry = dome_radii(1560)
        return a*rx,5.35+b*123.35*ry,z
    prev = None
    for j in range(33):
        row=[]
        for i in range(17):
            if j==0:
                idx=border[i]
            elif j==32:
                idx=border[64-i]
            elif i==16:
                idx=border[16+j]
            else:
                idx=c.v(*coord(i,j))
            row.append(idx)
        if prev:
            c.bridge(prev,row,False)
        if j==16:
            c.groups['Crown'].add(row[0])
        prev=row


def throat(c, jawline):
    """The 32-edge half neck becomes 64 edges beneath the jaw."""
    base = [tuple(1000*v for v in p) for p in get_neck_seam_ring()[:33]]
    guide = [tuple(1000*v for v in p) for p in get_neck_support_ring(.008)[:33]]
    rim=c.ring(base)
    next_row=c.ring(guide)
    c.bridge(rim,next_row,False)
    c.groups['Neck seam'].update(rim)
    c.groups['Neck tangent'].update(next_row)
    def curve(i,t):
        p = guide[i//2] if i%2==0 else mix(guide[i//2],guide[i//2+1],.5)
        s = jaw(i)
        front = ease((28-i)/24)
        a = (p[0]*.94,p[1]*.96,p[2]+12.+11*sin(i*pi/64))
        b = (p[0]*.4+s[0]*.60,p[1]*.52+s[1]*.48,s[2]-(2.+10*(1-front)))
        start = mix(mix(p,a,t),mix(a,b,t),t)
        end = mix(mix(a,b,t),mix(b,s,t),t)
        return mix(start,end,t)
    row=next_row
    for t in (.10,.225,.338):
        new = c.ring(curve(i,t) for i in range(0,65,2))
        c.bridge(row,new,False)
        row=new
    coarser = c.ring(curve(i,.44 if i%4==0 else .389) for i in range(0,65,2))
    c.bridge(row,coarser,False)
    finer = c.ring(curve(i,.632 if i%4==2 else .573) for i in range(65))
    for i in range(0,64,4):
        a,b,d,e,f = finer[i:i+5]
        u,v,w = coarser[i//2:i//2+3]
        mid=c.v(*curve(i+2,.506))
        c.f(a,b,mid,u)
        c.f(b,d,e,mid)
        c.f(mid,e,f,w)
        c.f(mid,w,v,u)
    row=finer
    for t in (.679,.755,.829,.895,.952):
        new=c.ring(curve(i,t) for i in range(65))
        c.bridge(row,new,False)
        row=new
    c.bridge(row,jawline,False)
