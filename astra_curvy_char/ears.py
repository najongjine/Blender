"""Auricle patch for the +X half of the facial mesh, in millimetres."""

from math import exp, sqrt
from cage import perimeter, mix


# Top anterior corner, across the helix, down its back and around the lobe.
# Heights are relative to the ear centre.
_EDGE = (
    (114.3,  3.1, 23.6), (115.1,  6.5, 26.1), (115.9, 10.4, 27.6),
    (116.9, 14.6, 28.0), (117.7, 18.5, 27.2), (118.5, 21.8, 25.3),
    (119.3, 24.4, 22.4), (120.0, 26.3, 18.9), (120.6, 27.5, 14.8),
    (121.1, 28.0, 10.4), (121.5, 27.9,  5.9), (121.6, 27.3,  1.3),
    (121.1, 26.0, -3.3), (120.1, 24.0, -7.9), (118.2, 21.4,-12.6),
    (115.7, 18.6,-17.1), (113.0, 15.9,-21.4), (110.3, 13.0,-24.7),
    (107.9,  9.9,-26.9), (105.5,  6.5,-28.0), (103.9,  3.4,-27.4),
    (102.8,  1.0,-25.7), (102.1, -1.2,-22.7), (102.5, -2.5,-18.8),
    (103.5, -3.0,-14.7), (104.8, -3.6,-10.2), (106.2, -4.6, -5.5),
    (107.6, -5.0, -0.1), (108.8, -4.3,  5.2), (110.2, -3.4, 10.6),
    (111.5, -2.0, 15.7), (112.9,  0.1, 20.1))


def _helix(i):
    j = i // 2
    if i % 2:
        a,b,c,d = (_EDGE[k % 32] for k in range(j-1,j+3))
        x,y,z = [(9*(q+r)-p-s)/16 for p,q,r,s in zip(a,b,c,d)]
    else:
        x,y,z = _EDGE[j]
    return x,y,1416+z


def _bowl(i,j):
    """Concha floor with the two crura, the tragus and the inferior notch."""
    u,v = i/6-1,1-j/10
    h = 18.4*v*sqrt(1-.50*u*u)
    y = 10.3 + 9.2*u*sqrt(1-.50*v*v) + .177*h
    x = 113.6 + .48*(y-10) + .155*h - .0035*h*h

    def bell(a,b):
        return exp(-a*a-b*b)

    # A bifurcating antihelix runs around the back of the concha.
    sculpt = (2.9*bell((y-16+.027*(h-2)**2)/2.3,(h-2)/11.8)
              + 1.9*bell((y-11.6+.40*(h-11))/2.2,(h-12)/6)
              - 2.0*bell((y-9)/3.6,(h-9)/4.7)
              - 4.5*bell((y-8.8-.20*h)/5.4,(h+.4)/6.6)
              + 2.9*bell((y-5)/3.1,(h+5)/3.6)
              + 2.4*bell((y-11.3)/3.6,(h+9.7)/3.1)
              - 1.7*bell((y-6.)/2.7,(h+10)/2.8)
              + 1.1*bell((y-6.)/6.5,(h+16.5)/4.9))
    return x+sculpt, y-.17*sculpt, 1416+h


def add_ear(c, rim):
    """Continue a 6 x 10 lateral scalp opening into a closed ear."""
    if len(rim)!=32:
        raise ValueError("A 32-edge temporal opening is required")
    outer = [_helix(i) for i in range(64)]
    origin = [mix(c.verts[rim[i//2]],c.verts[rim[(i//2+1)%32]],(i%2)*.5)
              for i in range(64)]
    # Increase density on the hidden posterior surface before the free rim.
    # Each pair of coarse edges spawns four finer edges across three quads.
    finer = c.ring(mix(p,q,(.30,.21,.39,.21)[i%4]) for i,(p,q) in
                   enumerate(zip(origin,outer)))
    for j in range(0,32,2):
        a,b,d = rim[j],rim[j+1],rim[(j+2)%32]
        l,m,n,o,r = (finer[(2*j+k)%64] for k in range(5))
        c.f(a,b,m,l)
        c.f(b,o,n,m)
        c.f(b,d,r,o)
    loop = finer
    for s in (.55,.79):
        row = c.ring(mix(a,b,s) for a,b in zip(origin,outer))
        c.bridge(loop,row)
        loop = row
    first = len(c.verts)
    boundary = perimeter(12,20)
    inner = [_bowl(i,j) for i,j in boundary]
    for t,dx in ((0,0),(.085,1.70),(.28,2.70),(.49,2.10),(.68,.45),(.84,-.20),(1,None)):
        positions=[]
        for i,(a,b) in enumerate(zip(outer,inner)):
            x,y,z = mix(a,b,t)
            if dx is not None:
                lobule = exp(-((a[2]-1390)/9)**2)
                weight = max(0,(t-.37)/.63)
                h = dx*(1-.45*lobule) + 1.7*t*lobule
                x = (a[0]+h)*(1-weight) + x*weight
            positions.append((x,y,z))
        row=c.ring(positions)
        c.bridge(loop,row)
        loop=row
    grid = dict(zip(boundary,loop,strict=True))
    for j in range(1,20):
        for i in range(1,12):
            grid[i,j] = c.v(*_bowl(i,j))
    for j in range(20):
        for i in range(12):
            c.f(grid[i,j],grid[i+1,j],grid[i+1,j+1],grid[i,j+1])
    c.groups["Ear detail"].update(range(first,len(c.verts)))
