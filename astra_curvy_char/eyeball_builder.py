"""Paired anime eyes on an analytic surface shared with the eyelid builder.

Dimensions in this module are millimetres until Cage.full_mesh converts to
metres. Each pole is a 4 x 4 tensor grid. Quad-only transitions double the
circular sampling towards the rim, where lid clearance is most sensitive.
"""
from math import asin, atan2, cos, pi, sin, sqrt, tau
from pathlib import Path
import sys

import bpy
import bmesh
import numpy as np

ROOT = str(Path(__file__).resolve().parent)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from cage import Cage, perimeter
from quality import refine
from shared_spec import relax_quads_tangential

CX, CY, CZ = 53., -79., 1421.7
RX, RY, RZ = 29.5, 34., 28.
IRIS = (16.4,18.25)
PUPIL = (6.35,7.55)
PALETTE = (
    ('Eyeball_Sclera', (.96,.95,.97), .14),
    ('Eyeball_Iris',   (.44,.20,.64), .12),
    ('Eyeball_Pupil',  (.06,.02,.10), .08),
)


def eye_point(u, v, d):
    """Map a point on the normalized sphere to the +X ocular surface."""
    x, z = RX*u, RZ*v
    return CX+x, CY + .30*x - .094*z + RY*d, CZ+z


def eye_front(x, z):
    """Front Y in mm at absolute eye coordinates. Both sides are identical."""
    u, v = (abs(x)-CX)/RX, (z-CZ)/RZ
    return eye_point(u,v,-sqrt(max(0.,1.-u*u-v*v)))[1]


def _oval(xr, zr, back=False):
    def point(t):
        u, v = xr*cos(t)/RX, zr*sin(t)/RZ
        return eye_point(u,v,(1 if back else -1)*sqrt(1-u*u-v*v))
    return point


def _start(c, radius, back):
    """Round the 16 grid boundary points into a regular circle."""
    def grid_point(i,j):
        x,z = (i-2)/2, (j-2)/2
        if x==z==0:
            return eye_point(0.,0.,1. if back else -1.)
        if abs(x)>=abs(z):
            r,t = x, pi*z/(4*x)
        else:
            r,t = z, pi/2-pi*x/(4*z)
        return _oval(radius*r,radius*r,back)(t)

    ids = {(i,j):c.v(*grid_point(i,j)) for i in range(5) for j in range(5)}
    for i in range(4):
        for j in range(4):
            c.f(ids[i,j],ids[i+1,j],ids[i+1,j+1],ids[i,j+1])
    loop = [ids[p] for p in perimeter(4,4)]
    return loop[6:] + loop[:6]


def _extend(c, ring, surface):
    new = c.ring(surface(tau*i/len(ring)) for i in range(len(ring)))
    c.bridge(ring,new)
    return new


def _expand(c, ring, first, last):
    """Bridge two coarse edges to four fine edges using seven quads.

    Opposite 3- and 5-valence redirects are separated by a diamond. This
    avoids the long, thin faces of a dense latitude grid near either pole.
    """
    n = len(ring)
    step = pi/n
    outer = c.ring(last(step*i) for i in range(2*n))
    middle = []
    for i in range(2*n):
        t = step*(i+(.11 if i%4==1 else -.11 if i%4==3 else 0))
        k = .60 if i%4==2 else .43
        # Interpolate in normalized sphere space, then project analytically.
        x,_,z = (a+k*(b-a) for a,b in zip(first(t),last(t)))
        u,v = (x-CX)/RX,(z-CZ)/RZ
        d = sqrt(1.-u*u-v*v)
        if first(t)[1] < eye_point(u,v,0)[1]:
            d = -d
        middle.append(c.v(*eye_point(u,v,d)))
    for i in range(0,2*n,4):
        a,b,e = [ring[(i//2+j)%n] for j in range(3)]
        left,p,q,r,right = [middle[(i+j)%(2*n)] for j in range(5)]
        c.f(a,b,p,left)
        c.f(b,e,right,r)
        c.f(p,b,r,q)
    c.bridge(middle,outer)
    return outer


def _single_eye(c):
    def radius(r):
        return _oval(r,r)

    front = _start(c,1.25,False)
    front = _extend(c,front,radius(1.75))
    front = _expand(c,front,radius(1.75),_oval(2.65,3.05))
    front = _expand(c,front,_oval(2.65,3.05),_oval(3.90,4.6))
    for i in range(1,6):
        k = i/5
        front = _extend(c,front,_oval(3.90+2.45*k,4.6+2.95*k))
    pupil_end = len(c.faces)
    c.groups['Pupil contour'].update(front)

    front = _expand(c,front,_oval(*PUPIL),_oval(7.6,8.85))
    for i in range(1,16):
        t = i/15
        k = t*(.7+.3*t)
        front = _extend(c,front,_oval(7.6+8.8*k,8.85+9.4*k))
    iris_end = len(c.faces)
    c.groups['Iris contour'].update(front)

    # The front projection is elliptical at the iris. Ease into a true
    # constant-latitude section at the equator without a curvature seam.
    def band(k):
        def point(t):
            u = IRIS[0]*cos(t)/RX
            v = IRIS[1]*sin(t)/RZ
            r = sqrt(u*u+v*v)
            lat = asin(r)*(1-k) + k*pi/2
            a = t+(1-k)*atan2(v*cos(t)-u*sin(t),u*cos(t)+v*sin(t))
            return eye_point(cos(a)*sin(lat),sin(a)*sin(lat),-cos(lat))
        return point

    front = _extend(c,front,band(.036))
    front = _extend(c,front,band(.075))
    for i in range(1,25):
        front = _extend(c,front,band(.075+.925*i/24))

    # The posterior grid samples the hidden cavity at a coarser spacing.
    rear = _start(c,5.65,True)
    rear = _extend(c,rear,_oval(7.9,7.9,True))
    rear = _expand(c,rear,_oval(7.9,7.9,True),_oval(12.4,12.4,True))
    rear = _extend(c,rear,_oval(14.7,14.7,True))
    rear = _expand(c,rear,_oval(14.7,14.7,True),_oval(19.4,19.4,True))

    def rear_band(k):
        def point(t):
            u,v = 19.4*cos(t)/RX, 19.4*sin(t)/RZ
            r = sqrt(u*u+v*v)
            lat = asin(r)*(1-k) + k*pi/2
            a = t+(1-k)*atan2(v*cos(t)-u*sin(t),u*cos(t)+v*sin(t))
            return eye_point(cos(a)*sin(lat),sin(a)*sin(lat),cos(lat))
        return point
    for i in range(1,9):
        rear = _extend(c,rear,rear_band(.09*i))
    rear = _expand(c,rear,rear_band(.72),rear_band(.91))
    rear = _extend(c,rear,rear_band(.955))
    c.bridge(rear,front)
    return pupil_end,iris_end


def _relax(mesh, contour):
    """Distribute the transition faces without deforming the analytic lens."""
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        fixed = {v for v in bm.verts if v.index in contour}
        relax_quads_tangential(bm,iterations=4,factor=.40,pinned_verts=fixed)
        refine(bm,fixed,steps=10)
        for vert in bm.verts:
            if vert in fixed:
                continue
            px,py,pz = vert.co*1000
            x,z = abs(px)-CX,pz-CZ
            u,v,d = x/RX,z/RZ,(py-CY-.30*x+.094*z)/RY
            radius = sqrt(u*u+v*v+d*d)
            x,y,z = eye_point(u/radius,v/radius,d/radius)
            vert.co = (x*.001 if px>0 else -x*.001,y*.001,z*.001)
        bm.normal_update()
        bm.to_mesh(mesh)
    finally:
        bm.free()


def _paint(mesh):
    """Paint the iris gradient and glints in local eye coordinates.

    The corner domain retains the sharp outlines on both material boundaries.
    A shared, upper-left light direction gives both eyes consistent highlights.
    """
    points = np.asarray([v.co[:] for v in mesh.vertices])*1000.
    indices = np.asarray([p.vertices[:] for p in mesh.polygons]).ravel()
    material = np.repeat([p.material_index for p in mesh.polygons],4)
    px,_,pz = points[indices].T
    x,z = px-np.sign(px)*CX,pz-CZ
    u,v = x/IRIS[0],z/IRIS[1]
    r = np.hypot(u,v)

    def soft(a,b,t):
        k = np.clip((t-a)/(b-a),0.,1.)
        return k*k*(3.-2.*k)

    def mix(a,b,f):
        return np.asarray(a)+(np.asarray(b)-a)*f[:,None]

    def spot(dx,dz,rx,rz,slant=0.):
        return np.hypot((x-dx-slant*(z-dz))/rx,(z-dz)/rz)

    # Cool lavender above the iris, rose light gathered near the lower arc.
    paint = mix((.045,.018,.095),(.24,.068,.38),soft(.93,-.10,v))
    paint = mix(paint,(.96,.28,.55),soft(.05,-.76,v))
    paint *= (1.-.24*soft(.55,.97,r))[:,None]
    paint = mix(paint,(.061,.018,.101),soft(.845,.935,r))
    paint = mix(paint,(.145,.04,.225),.66*soft(.62,.26,r))
    glow = soft(1.,.27,spot(0.,-12.,11.5,6.))
    paint = mix(paint,(1.28,.61,.49),.86*glow)
    for dx,dz in ((-4.,-12.3),(-1.3,-13.2),(2.1,-13.0),(5.3,-12.1)):
        paint = mix(paint,(1.37,.98,.66),.71*soft(1.,.15,spot(dx,dz,1.7,2.)))

    pupil = mix((.043,.014,.081),(.20,.044,.213),soft(.12,-.47,v))
    pupil = mix(pupil,(.47,.148,.46),.64*soft(1.0,.32,spot(.15,-1.4,4.7,6.)))
    paint[material==2] = pupil[material==2]

    # Small reflected flecks plus an oval key light and two catchlights.
    for dx,dz,rx,rz in ((8.,8.,4.,3.1),(.2,12.1,3.9,1.8),(-8.5,-7.3,1.6,2.)):
        paint = mix(paint,(.68,.52,1.),.38*soft(1.10,.54,spot(dx,dz,rx,rz,.11)))
    for dx,dz,rx,rz in ((-7.3,8.7,4.35,5.10),(-1.9,4.5,1.25,1.40),(10.6,-9.65,1.92,1.92)):
        key = soft(1.09,.88,spot(dx,dz,rx,rz,.29 if rx>4 else 0.))
        paint = mix(paint,(2.6,2.54,2.85),key)

    sclera = mix((.96,.95,.97),(.55,.46,.71),soft(-.015,.7,v))
    paint[material==0] = sclera[material==0]
    data = np.column_stack((paint,np.ones(len(paint)))).astype('f')
    attr = mesh.color_attributes.new(name='AstraPaint',type='FLOAT_COLOR',domain='CORNER')
    attr.data.foreach_set('color',data.ravel())
    mesh.color_attributes.active_color = attr


def _material(name, rgb, roughness):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.diffuse_color = (*rgb,1.)
    material.roughness = roughness
    shader = next(n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value = (*rgb,1.)
    shader.inputs['Roughness'].default_value = roughness
    tint = material.node_tree.nodes.new('ShaderNodeVertexColor')
    tint.layer_name = 'AstraPaint'
    tint.location = (-545,245)
    material.node_tree.links.new(tint.outputs['Color'],shader.inputs['Base Color'])
    material.node_tree.links.new(tint.outputs['Color'],shader.inputs['Emission Color'])
    shader.inputs['Emission Strength'].default_value = .26 if name.endswith('Sclera') else .50
    shader.inputs['Specular IOR Level'].default_value = .18
    return material


def build_eyeball(collection=None) -> bpy.types.Object:
    """Create one mesh object with two closed, exactly mirrored components."""
    c = Cage()
    pupil_end, iris_end = _single_eye(c)
    mesh, mirror = c.full_mesh('Eyeball.Surface')
    contour = set().union(*c.groups.values())
    _relax(mesh,contour | {mirror[i] for i in contour})
    obj = bpy.data.objects.new('Eyeball',mesh)
    (collection if collection is not None else bpy.context.scene.collection).objects.link(obj)
    for data in PALETTE:
        mesh.materials.append(_material(*data))
    for f in mesh.polygons:
        i = f.index % len(c.faces)
        f.material_index = 2 if i<pupil_end else 1 if i<iris_end else 0
        f.use_smooth = True
    for key,indices in c.groups.items():
        obj.vertex_groups.new(name=key).add(
            sorted(indices | {mirror[i] for i in indices}),1.,'REPLACE')
    _paint(mesh)
    mesh.update()
    return obj
