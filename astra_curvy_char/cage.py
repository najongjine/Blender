"""Small, index-based quad construction kit. Dimensions are mm until upload."""
from collections import defaultdict
from mathutils import Vector
import bmesh
import bpy


def mix(a, b, f):
    return tuple(x + f*(y-x) for x, y in zip(a, b))


class Cage:
    def __init__(self):
        self.verts = []
        self.faces = []
        self.groups = defaultdict(set)
        self.diamonds = []

    def v(self, x, y, z):
        i = len(self.verts)
        self.verts.append((x, y, z))
        return i

    def f(self, a, b, c, d):
        assert len({a, b, c, d}) == 4
        self.faces.append((a, b, c, d))

    def ring(self, points):
        return [self.v(*p) for p in points]

    def split_pole(self, pole, before, after, point):
        """Separate a high-valence midline pole across a mirrored diamond."""
        assert self.verts[pole][0] == 0 and point[0]>0
        self.verts[pole] = point
        self.diamonds.append((before,pole,after))

    def bridge(self, top, bottom, close=True):
        assert len(top) == len(bottom)
        for j in range(0 if close else 1, len(top)):
            self.f(top[j-1], top[j], bottom[j], bottom[j-1])

    def full_mesh(self, name):
        # All shared midline edges have a unique owner. No proximity welds.
        used = {i for face in self.faces for i in face}
        assert used == set(range(len(self.verts))), "Unreferenced control point"
        coords = [Vector(p)*.001 for p in self.verts]
        mirror = {}
        for i, (x,y,z) in enumerate(self.verts):
            if abs(x) < 1.e-6:
                coords[i].x = 0.
                mirror[i] = i
            else:
                assert x > 0., (i,x,y,z)
                mirror[i] = len(coords)
                coords.append(Vector((-x,y,z))*.001)
        faces = self.faces + [tuple(mirror[i] for i in reversed(f)) for f in self.faces]
        faces += [(a,b,d,mirror[b]) for a,b,d in self.diamonds]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(coords, [], faces)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        if bm.calc_volume(signed=True) < 0:
            bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        return mesh, mirror


def subdivide(mesh):
    """Bake one Catmull-Clark step. Preserve source indices for feature masks.

    Use the original rule, including the cubic B-spline boundary rule, without
    a second projection of the new control points onto the limit surface.
    """
    points = [v.co.copy() for v in mesh.vertices]
    nv = len(points)
    result = list(points)
    faces = [tuple(f.vertices) for f in mesh.polygons]
    face_points = [sum((points[i] for i in f), Vector())*.25 for f in faces]
    adjacent = defaultdict(list)
    neighbors = defaultdict(list)
    corners = defaultdict(list)
    edge_index = {}
    for j, f in enumerate(faces):
        for a,b in zip(f, f[1:]+f[:1]):
            corners[a].append(j)
            key = (min(a,b),max(a,b))
            if key not in edge_index:
                edge_index[key] = nv + len(edge_index)
                neighbors[a].append(b)
                neighbors[b].append(a)
            adjacent[key].append(j)
    boundary = defaultdict(list)
    for (a,b),fs in adjacent.items():
        if len(fs)==1:
            boundary[a].append(b)
            boundary[b].append(a)
            result.append((points[a]+points[b])*.5)
        else:
            assert len(fs)==2
            result.append((points[a]+points[b]+face_points[fs[0]]+face_points[fs[1]])*.25)
    for i,v in enumerate(points):
        if i in boundary:
            a,b = boundary[i]
            result[i] = (6*v + points[a] + points[b])*.125
        else:
            n = len(neighbors[i])
            assert n == len(corners[i]) and n>=3, (i, v)
            F = sum((face_points[j] for j in corners[i]), Vector())/n
            R2 = v + sum((points[k] for k in neighbors[i]), Vector())/n
            result[i] = (F + R2 + (n-3)*v)/n
    quads = []
    offset = len(result)
    for j,f in enumerate(faces):
        e = [edge_index[min(a,b),max(a,b)] for a,b in zip(f,f[1:]+f[:1])]
        for k,i in enumerate(f):
            quads.append((i, e[k], offset+j, e[k-1]))
    result.extend(face_points)
    surface = bpy.data.meshes.new("Body.Surface")
    surface.from_pydata(result, [], quads)
    surface.update()
    return surface, edge_index, offset


def perimeter(w,h):
    return ([(x,0) for x in range(w)] + [(w,y) for y in range(h)] +
            [(x,h) for x in range(w,0,-1)] + [(0,y) for y in range(h,0,-1)])


def disc(c, outer, size, rings, interior):
    """Annular quad strips, ending at a curved square grid, with no poles at the apex."""
    for points in rings:
        row = c.ring(points)
        c.bridge(outer, row)
        outer = row
    grid = dict(zip(perimeter(size,size), outer, strict=True))
    for j in range(1,size):
        for i in range(1,size):
            grid[i,j] = c.v(*interior(i*2/size-1, 1-j*2/size))
    for j in range(size):
        for i in range(size):
            c.f(grid[i,j], grid[i+1,j], grid[i+1,j+1], grid[i,j+1])
    return grid
