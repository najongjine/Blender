"""Left (+X) foot. All dimensions are millimetres in the common body cage."""
from math import cos, exp, pi, sin


def _hindfoot(c, ankle):
    # Rotate half a sector so that the sole grid straddles the heel centre.
    ring = ankle
    for z, width, anterior, posterior, offset in (
            (115, 32.2, -43, 49, .15),
            (100, 32.1, -45, 46, .35),
            (84,  31.6, -51, 45, .50)):
        row = []
        for i in range(24):
            a = (i - offset) * pi / 12
            r = sin(a)
            x = 113 + width*r
            y = (posterior+anterior)/2 - (posterior-anterior)/2*cos(a)
            row.append(c.v(x, y, z - 5*r*r*(130-z)/46))
        c.bridge(ring, row)
        ring = row

    # The front is left open below the instep. Indices increase from the
    # medial side to the lateral side along each arc of six vertices.
    ring = ring[-2:] + ring[:-2]
    # Heel block, moving from dorsal to plantar. Each row gives the medial
    # and lateral x, side height, backmost y and amount of heel rounding.
    layers = []
    for left, right, height, rear, turn in (
            ((90, 86, 84, 84, 85, 87, 89, 94),
             (136,141,143,143,141,139,136,132),
             (54,58,61,62,62,62,61,60), 46, 9),
            ((83, 84, 85, 85, 86, 87, 89, 92),
             (145,143,142,141,140,139,137,134),
             (38,39,40,41,41,40,40,39), 52.16, 10),
            ((81, 83, 84, 84, 85, 87, 89, 92),
             (148,146,144,143,142,141,138,134),
             (16,16,16,16,16,16,17,17), 52.68, 11),
            ((88, 89, 90, 90, 91, 93, 94, 97),
             (143,141,139,137,136,135,132,129),
             (1,1,1,1,1,1,1,1), 43, 7)):
        grid = {}
        for j in range(8):
            for i in range(6):
                if 0 < i < 5 and 0 < j < 7 and len(layers) < 3:
                    continue
                if 0 < i < 5 and j == 0 and len(layers) in (1, 2):
                    continue
                t = i/5
                dome = 4*t*(1-t)
                x = left[j] + (right[j]-left[j])*t
                y = (-48, -34, -20, -6, 7, 18, 28, rear-turn)[j]
                z = height[j]
                if j == 7:
                    y += turn*dome
                if j == 0 and not layers:
                    y -= 11*dome
                    z += 13*dome
                if len(layers) == 3:
                    z -= 1.6*dome
                grid[i,j] = c.v(x, y, z)
        layers.append(grid)
        strip = ([grid.get((i,0)) for i in range(6)] +
                 [grid[5,j] for j in range(1,8)] +
                 [grid[i,7] for i in reversed(range(5))] +
                 [grid[0,j] for j in reversed(range(1,7))])
        for i in range(0 if len(layers) == 1 else 5, 24):
            j = (i+1) % 24
            c.f(ring[i], ring[j], strip[j], strip[i])
        ring = strip
    for j in range(7):
        for i in range(5):
            c.f(grid[i,j], grid[i+1,j], grid[i+1,j+1], grid[i,j+1])
    return ([layers[0][i,0] for i in range(6)] +
            [layers[1][5,0], layers[2][5,0]] +
            [layers[3][i,0] for i in reversed(range(6))] +
            [layers[2][0,0], layers[1][0,0]])


def _forefoot(c, ring):
    # Cross-sections flatten and widen towards the ball. The fifth
    # metatarsal head sits a little behind the first one.
    for y, arc, setback, left, right, height, crown in (
            (-64, 8, 2, 79, 151, 42, 12),
            (-79, 6, 5, 77.5, 155, 32, 10),
            (-94, 4, 9, 77.5, 157, 25, 7)):
        top, sole = [], []
        for i in range(6):
            t = i/5
            dome = 4*t*(1-t)
            u = (0, .24, .45, .65, .83, 1)[i]
            x = left + 7 + (right-left-14)*u
            top.append(c.v(x, y-arc*dome+setback*t*t,
                           height+crown*dome-6*t))
            sole.append(c.v(x, y+setback*t*t, 1-1.5*dome))
        row = (top + [c.v(right-2, y+setback, .68*(height-4)),
                      c.v(right, y+setback+3, .26*(height-4))] +
               sole[::-1] + [c.v(left, y+3, .31*height),
                              c.v(left+1, y, .75*height)])
        c.bridge(ring, row)
        ring = row
    dorsal, plantar = [], []
    for x, y, z in ((78,-109,21), (99,-111,24), (116,-110,22),
                    (131,-107,20), (144.5,-101,18), (156,-94,15)):
        dorsal.append(c.v(x, y, z))
        plantar.append(c.v(x, y, 1))
    for i in range(5):
        c.f(ring[i], ring[i+1], dorsal[i+1], dorsal[i])
        c.f(ring[13-i], ring[12-i], plantar[i+1], plantar[i])
    for a, b, d, e, j in ((0,15,14,13,0), (5,6,7,8,5)):
        c.f(ring[a], ring[b], plantar[j], dorsal[j])
        c.f(ring[b], ring[d], ring[e], plantar[j])
    return dorsal, plantar


def _digits(c, dorsal, plantar):
    # Individual phalange loops: centre x, y, width, plantar z, dorsal z.
    # The shared interdigital edges at the roots form the webs. Each distal
    # quad becomes a rounded 2 x 2 patch in the subdivided mesh.
    toes = (
        ((88,-119,19.5, 0,24), (89,-127,20.5,-2,25),
         (90,-136,19.5,-1,22), (91,-142,13,3,18)),
        ((108,-119,13.5,0,20), (108.5,-126,16,-1.5,21),
         (109,-133,15,-1,19), (109,-139,9,3,15)),
        ((123.5,-117,11.5,-.3,19), (124,-126,14.5,-1.5,19),
         (124,-133,9,2,15)),
        ((138,-112,10.5,-.3,17), (138,-119,12.5,-1.5,17),
         (138,-126,8,2,14)),
        ((151,-105,9.5,-.3,15), (151,-112,10.5,-1.5,16),
         (151,-118,7,2,13)))
    for i, toe in enumerate(toes):
        ring = [dorsal[i], dorsal[i+1], plantar[i+1], plantar[i]]
        for x, y, w, lo, hi in toe:
            row = [c.v(x+s*w/2, y, z) for s,z in
                   ((-1,hi), (1,hi), (1,lo), (-1,lo))]
            c.bridge(ring, row)
            ring = row
        c.f(*ring)


def add_foot(c, ankle):
    """Continue the 24-edge ankle directly into a closed five-toed foot."""
    _digits(c, *_forefoot(c, _hindfoot(c, ankle)))


def sculpt_foot(x, y, z):
    """Final surface: medial arch, offset malleoli, grounded plantar pads."""
    if z >= 130:
        return x, y, z
    side = (x-113)/32
    medial = (side < 0)
    mound = exp(-((y-(0 if medial else 10))/14)**2
                -((z-(89 if medial else 79))/13)**2)
    x += 3.4*side*mound
    if z < 47:
        arch = exp(-((y+33)/30)**2)
        instep = exp(-((x-89)/33)**2)
        z += (2 + 12*instep)*arch*(1-(z/47)**2)**2
    if y < -94 and z < 25:
        # Round the inner webs. The Catmull-Clark edge point sits too
        # close to the next loops when the two digit axes are staggered.
        for u, v, h in ((99.1,-113,12), (116,-112,11),
                        (131,-109,10), (144.55,-103,9)):
            d = x-u
            w = exp(-((y-v)/4.5)**2 - ((z-h)/5)**2)
            y += 1.85 * w * exp(-(d/.63)**2)
            x += 1.6 * w * d * exp(-(d/1.45)**2)
    return x, y, max(0, z)
