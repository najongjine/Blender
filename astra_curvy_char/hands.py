"""Left hand cage. Dimensions in mm, local frame aligned to the wrist."""

from math import cos, exp, pi, sin, sqrt
from mathutils import Vector


def add_hand(c, wrist):
    """Split a 12-edge wrist into a thumb and a continuous four-finger fan."""
    # d follows the forearm, u points radially away from the body. y is world y.
    def point(d, u, y):
        return c.v(362 + (2*d + 3*u)/sqrt(13), y, 785 + (2*u - 3*d)/sqrt(13))

    # On the radial side, two strips from the wrist turn into the thenar pad.
    root = [point(11, u, y) for u, y in (
        (-6,-34), (12,-32), (24,-24), (27,-10), (21,5), (11,15),
        (0,19), (-15,15), (-25,7), (-29,-6), (-27,-18), (-19,-28))]
    c.bridge(wrist, root)

    # The dorsal knuckles describe an arc. A shorter ulnar edge keeps the
    # little finger proximal to the central pair. Separate dorsal/palmar
    # depths give the hand a gently cupped transverse arch.
    def palm(depths, off_u, off_y, slopes, half_widths, bulges):
        out = []
        for sign in (1, -1):
            for i in (range(5) if sign == 1 else reversed(range(5))):
                w = slopes[i]
                n = bulges[i] + sign*half_widths[i]
                out.append(point(depths[i], off_u + .85*n - .527*w,
                                 off_y + .527*n + .85*w))
        return out

    mid = palm((24,24,24,23,22), 1,-9, (-31,-15,2,17,33),
               (10,17,19,17,12), (2,3,2,1,-3))
    edge = palm((37,39,38,35,32), 3,-7, (-35,-17,2,18,34),
                (12,16,16,14,10), (2,5,4,2,-2))
    base = palm((47,49,48,44,39), 5,-5, (-36,-17,2,19,35),
                (10,12,12,11,9), (1,3,3,1,-2))
    webs = palm((55,57,56,52,46), 6,-4, (-36,-17,2,19,35),
                (8.5,8,8,7.5,7), (1.5,1,2,1,-2))
    rim = root[2:10] + root[:2]
    for a, b in ((rim,mid), (mid,edge)):
        for j in range(-1, 9):
            if j != 7:
                c.f(a[j], a[j+1], b[j+1], b[j])
    c.bridge(edge, base)
    c.bridge(base, webs)

    # Thumb. The radial web rolls from the palm into an opposed cylinder.
    loop = [root[9], root[10], root[11], root[0], mid[8], edge[8], edge[7], mid[7]]
    thenar = [point(*p) for p in (
        (21,-33,-15), (17,-35,-26), (19,-30,-36), (24,-23,-42),
        (33,-15,-40), (39,-12,-31), (39,-18,-21), (31,-26,-16))]
    c.bridge(loop, thenar)
    loop = thenar
    for d,u,y,r,angle in (
        (36,-28,-34,11.5,.55), (44,-32,-40,10,.35), (51,-35,-45,9.5,.22),
        (57,-36,-48,8,.12), (61,-36,-49,5.8,.03)):
        new = []
        for j in range(8):
            t = (j-1)*pi/4
            q = r*cos(t)
            new.append(point(d - q*sin(angle), u - q*cos(angle), y - r*sin(t)))
        c.bridge(loop, new)
        loop = new
    center = point(64,-36,-50)
    for j in range(0,8,2):
        c.f(loop[j], loop[j+1], center, loop[j-1])

    # Each finger has a small bend at its two interphalangeal joints. Cross
    # sections follow the tangent, and their shared edge at the palm forms
    # the web. A four-sided end patch becomes a 2 x 2 grid after one level.
    digits = (
        ((65,24,-30,6.9), (74,26,-31,7.2), (83,28,-32,7.5), (91,30,-33,6.8),
         (99,31.5,-34,6.5), (106,32,-35,6.4), (114,32.4,-36,5.8), (119.6,32.3,-37,3.7)),
        ((66,13,-11,7), (75,15,-12,7.5), (84,17,-13,7.6), (92,18,-14,7),
         (100,18,-15,6.8), (107,17,-16,6.9), (113,16,-17,6.2), (117.5,15,-18,3.8)),
        ((63,3,7,6.5), (71,5,7,6.9), (79,6,7,7.2), (86,6,6,6.5),
         (93,5.5,5,6.4), (99.5,5,4,5.8), (105,4,3,3.4)),
        ((56,-8,23,5.8), (63,-7,23,6.2), (70,-6,23,6.3), (76,-6,22,5.8),
         (82,-6,21,5.7), (87,-7,20,5), (91,-8,19,3)),
    )
    for i, path in enumerate(digits):
        loop = [webs[i], webs[i+1], webs[8-i], webs[9-i]]
        for j, (d,u,y,r) in enumerate(path):
            before = Vector(path[max(0,j-1)][:3])
            after = Vector(path[min(j+1,len(path)-1)][:3])
            tangent = (after-before).normalized()
            across = tangent.cross(Vector((0,.85,.527))).normalized()
            dorsal = across.cross(tangent)
            new = [point(*(Vector((d,u,y)) + r*(a*across + b*dorsal)))
                   for a,b in ((-1,1), (1,1), (1,-1), (-1,-1))]
            c.bridge(loop, new)
            loop = new
        c.f(*loop)


def sculpt_hand(x, y, z):
    """Round the muscle at the base of the thumb and fan out the knuckles."""
    u = (3*(x-362) + 2*(z-785))/sqrt(13)
    d = (2*(x-362) - 3*(z-785))/sqrt(13)
    weight = min(1., max(0., (x-310)/22)) * min(1., max(0., (835-z)/19))
    medial = exp(-((u+31)/21)**2)
    dorsal = exp(-((u-36)/25)**2)
    x += weight * (10.5*dorsal*exp(-((z-778)/38)**2)
                   + medial*(4.5*exp(-((z-737)/19)**2)
                             - 10.5*exp(-((z-773)/17)**2)))
    # Offset the small proximal drift from averaging unequally spaced rows.
    wrist = weight * exp(-(d/23)**2)
    return x + 2.85*wrist, y - .87*wrist, z - 2.32*wrist
