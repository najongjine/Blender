"""Profile projection and local detail on the subdivided control surface.

All shape functions use mm. Cross sections are independent of vertex order.
Lateral half ellipses receive both X and Y corrections to keep their tangent
continuous where the posterior and anterior arcs meet.
"""
from bisect import bisect_right
from math import exp, sqrt
from sections import read_reference


def ease(t):
    t = min(1.,max(0.,t))
    return t*t*(3.-2.*t)


def blend(a,b,t):
    return a + (b-a)*t


class Curve:
    """Piecewise cubic Hermite interpolation through measured landmarks."""
    def __init__(self,*data):
        self.z,self.v = zip(*data)
        z,v=self.z,self.v
        slopes=[(v[i+1]-v[i])/(z[i+1]-z[i]) for i in range(len(z)-1)]
        self.s = [slopes[0]]
        for a,b in zip(slopes,slopes[1:]):
            self.s.append(0 if a*b<=0 else (a+b)/2)
        self.s.append(slopes[-1])

    def __call__(self,z):
        i = bisect_right(self.z,z)-1
        if i<0 or i>=len(self.v)-1:
            return self.v[0 if i<0 else -1]
        h = self.z[i+1]-self.z[i]
        t = (z-self.z[i])/h
        return (blend(self.v[i],self.v[i+1],ease(t))
                + t*(1.-t)*h*((1-t)*self.s[i]-t*self.s[i+1]))


# Retain the authored dimensions where the pixel silhouette includes a
# different limb. Use local averages to smooth raster steps on the free leg.
def _leg_tracks():
    front,side = read_reference()
    def sample(z):
        rows = [p for p in front if abs(p['z_m']*1000-z)<10]
        inner,outer = zip(*(p['segs_m'][-1] for p in rows))
        a,b = [sum(values)*1000/len(values) for values in (inner,outer)]
        rows = [p for p in side if abs(p['z_m']*1000-z)<10]
        yf,yb = [sum(p[k]*1000 for p in rows)/len(rows) for k in ('y_front_m','y_back_m')]
        return z,a,b,yf,yb
    table = [(130,81,145,-43,51),(145,81,145,-42,54),
             (175,81.6,145.5,-42.5,61.5)]
    table.extend(sample(z) for z in (200,230,265,300,323))
    table += [(345,57,168,-62.6,83)]
    table.extend(sample(z) for z in (371,400,428,446))
    table += [(465,38,149,-92,52)]
    table.extend(sample(z) for z in (486,510,540,575,610,640))
    table += [(670,11,194,-133.2,92.5)]
    return [Curve(*[(row[0],row[k]) for row in table]) for k in range(1,5)]


INNER,OUTER,FRONT,BACK = _leg_tracks()
FLARE = Curve((600,182),(635,189.4),(670,194),(715,196),(738,195.2),
              (769,191),(800,183.2),(835,172),(865,159.7),
              (901,143),(934,124),(961,109.5),(975,106.4),
              (985,106),(1000,107.4),(1030,115),(1060,122))
POST = Curve((630,85),(670,92.5),(678,94),(682,96.5),(686,109),
             (690,117.8),(699,127.8),(714,137.8),(735,145.3),
             (758,148.2),(786,145.1),(812,137.7),(840,125.1),
             (871,108.1),(900,93.2),(934,78.3),(964,68.8),
             (985,66.1),(1000,66.1),(1030,75.3),(1070,86.3))
PEAK = Curve((630,102),(672,101),(691,79),(730,78),(758,78),(800,72),
             (839,59),(875,38),(905,24),(950,17),(1000,14))
ANT = Curve((605,-126),(642,-131.7),(670,-133.2),(697,-132.2),
            (728,-128.6),(757,-122.7),(786,-115.1),(828,-108.5),
            (861,-105),(901,-98.5),(933,-92.3),(965,-87.7),(985,-87),
            (1003,-89),(1030,-92))
QUAD = Curve((610,101),(675,103),(725,99),(755,87),(790,58),(827,14),
             (855,0),(990,0))


def _legs(x,y,z):
    # Deform the anterior and posterior diameters separately, while keeping
    # the inner thigh gap, oblique patella and staggered calf bellies.
    a,b = INNER(z),OUTER(z)
    f,h = FRONT(z),BACK(z)
    mid = (a+b)*.5
    u = (x-mid)/(.5*(b-a))
    base = (f+h)*.5
    v = (y-base)/(.5*(h-f))
    d = sqrt(u*u+v*v)
    mask = ease((z-131)/46)
    scale = blend(1,1/d,mask)
    x = mid + (x-mid)*scale
    y = base + (y-base)*scale
    if y<base:
        y += ease(-v*1.6)*(
              1.8*exp(-((z-440)/13)**2 - ((x-94)/25)**2)
            - 1.2*exp(-((z-462)/14)**2 - ((x-94)/22)**2)
            - 2.3*exp(-((z-502)/29)**2 - ((x-62)/21)**2)
            - 1.0*exp(-((z-318)/90)**2 - ((x-114)/14)**2))
    else:
        y -= 1.2*exp(-((z-459)/16)**2 - ((x-96)/23)**2)
        y += 2.2*exp(-((z-370)/43)**2 - ((x-88)/24)**2)
    return x,y


def _pelvis(x,y,z):
    width = FLARE(z)
    # The pole of each section moves from the thigh to the lumbar plane.
    axis = blend(-20.,-5.,ease((z-625)/163))
    if y>=axis:
        apex = PEAK(z)
        height = POST(z)
        if x<apex:
            u = max(0.,1.-x/apex)
            drop = (height-axis)*(apex/(width-apex))**2
            drop = blend(DROP(z),drop,ease((z-828)/57))
            inner = height-drop*(1-sqrt(max(0.,1-u*u)))
            # Keep the deeply recessed wall of the cleft on the source loops.
            weight = ease((x-1)/10)*ease((z-675)/36)
            if z>840:
                weight = blend(weight,1.,ease((z-840)/45))
            y = blend(y,inner,weight)
        else:
            u = (x-apex)/(width-apex)
            # Blend the folded medial section into the convex lateral hip.
            # This removes any abrupt falloff at the outside of the fold.
            soften = ease((u-.18)/.82)
            lateral_height = SIDE(z)
            h = blend(height,lateral_height,soften)
            v = (y-axis)/(h-axis)
            d = sqrt(u*u+v*v)
            x = apex+(x-apex)/d
            y = axis+(y-axis)/d
        y -= 3.5*exp(-(x/13)**2)*ease((z-856)/48)
    else:
        apex = QUAD(z)
        depth = ANT(z)
        if x<apex:
            u = (apex-x)/apex
            radius = RISE(z)
            aim = depth + radius*ease(u)
            weight = ease((x-11)/38)*ease((-y-23)/35)
            if z>701:
                weight = blend(weight,1.,ease((z-701)/22))
            y = blend(y,aim,weight)
        else:
            u = (x-apex)/(width-apex)
            v = (y-axis)/(depth-axis)
            d = sqrt(u*u + v*v)
            x = apex+(x-apex)/d
            y = axis+(y-axis)/d
        y += 4.0*exp(-((z-754-.58*(x-66))/12)**2-((x-71)/49)**2)
    return x,y


RISE = Curve((615,92),(680,87),(700,67),(715,41),(732,24),
             (755,11),(778,4),(805,1.3),(830,0))
DROP = Curve((680,58),(702,60),(728,68),(754,66),(786,55),(815,39),
             (839,26),(870,11),(897,4))
SIDE = Curve((630,85),(670,92.5),(706,104),(737,122),
                  (773,129),(819,123),(860,107),(901,93),
                  (932,79),(969,68),(990,66),(1030,75))


def silhouette(x,y,z):
    if z<130 or z>1040 or x>211 or (x>160 and z>955):
        return x,y,z
    if z<675:
        x,y = _legs(x,y,z)
    if z>620:
        k = ease((z-620)/48)*ease((1040-z)/41)
        px,py = _pelvis(x,y,z)
        x,y = blend(x,px,k),blend(y,py,k)
        if y>0 and z>895:
            y += .45*exp(-((z-973)/64)**2)*ease((y-40)/20)
        if y< -60:
            y += 6*exp(-(x/6)**2-((z-925)/10)**2)
    return x,y,z
