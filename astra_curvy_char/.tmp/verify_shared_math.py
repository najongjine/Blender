from pathlib import Path
import sys, time
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shared_spec import *
import bpy

for n in [4, 8, 12, 54, 64, 128]:
    seam = get_neck_seam_ring(n)
    assert len(seam) == n
    assert all(v.x == -seam[-i].x and v.y == seam[-i].y and v.z == seam[-i].z for i,v in enumerate(seam))
    assert abs(min(v.y for v in seam) - NECK_FRONT) < 1e-8
    assert abs(max(v.y for v in seam) - NECK_BACK) < 1e-8
    lower = get_neck_support_ring(-0.006, n)
    upper = get_neck_support_ring(+0.006, n)
    assert max((u + l - 2*s).length for s,l,u in zip(seam,lower,upper)) < 3e-7
print("Seam OK", seam[0], seam[32], seam[64])

bm = bmesh.new()
bmesh.ops.create_cube(bm, size=0.09)
top = max(bm.faces, key=lambda f: f.calc_center_median().z)
bm.faces.remove(top)
obj = bpy.data.objects.new("SpecTest", bpy.data.meshes.new("SpecTest"))
bm.to_mesh(obj.data)
print("Basic cube", validate_mesh_topology(obj))
assert self_intersections(obj) == []
bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
bm.to_mesh(obj.data)
try:
    validate_mesh_topology(obj)
    raise RuntimeError("Failure at negative volume")
except AssertionError as ex:
    print("Reversed faces OK", ex)
bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
bmesh.ops.subdivide_edges(bm,edges=list(bm.edges),cuts=55,use_grid_fill=True)
bm.normal_update()
for v in bm.verts:
    if v.co.x > 0.01 and v.co.x < 0.02 and not v.is_boundary:
        v.co.x += 0.0004
    elif -0.02 < v.co.x < -0.01 and not v.is_boundary:
        v.co.x -= 0.0004
relax_quads_tangential(bm, iterations=0)
bm.to_mesh(obj.data)
start = time.perf_counter()
stats = validate_mesh_topology(obj)
print("Full-scale initial",stats, "time",time.perf_counter()-start)
pin = min(bm.verts, key=lambda v:(v.co - Vector((-0.02,0,-0.045))).length)
was = pin.co.copy()
old = [v.co.copy() for v in bm.verts]
oldn = [v.normal.copy() for v in bm.verts]
start = time.perf_counter()
relax_quads_tangential(bm, iterations=1, factor=.5, pinned_verts=[pin])
project_error = max(abs((v.co-p).dot(n)) for v,p,n in zip(bm.verts,old,oldn))
print('Projection error',project_error)
assert project_error < 1e-7
relax_quads_tangential(bm, iterations=4, factor=.5, pinned_verts=[pin])
print("Relax time", time.perf_counter()-start)
assert pin.co == was
bm.to_mesh(obj.data)
print("Full-scale relaxed",validate_mesh_topology(obj))
assert folded_quad_indices(obj) == []
assert self_intersections(obj) == []
bmesh.ops.create_cube(bm,size=0.094)
bm.to_mesh(obj.data)
print("Second cube", mesh_topology_stats(obj))
assert self_intersections(obj) == []
for v in bm.verts:
    if v.co.x > .046:
        v.co.x -= 0.004
bm.to_mesh(obj.data)
print("Intended intersection", len(self_intersections(obj)))
assert self_intersections(obj)
bm.free()
fold = bpy.data.objects.new("Fold", bpy.data.meshes.new("Fold"))
fold.data.from_pydata([(0,0,0), (1,0,0), (.2,.2,0), (0,1,0)],[],[(0,1,2,3)])
assert folded_quad_indices(fold)==[0]
assert mesh_topology_stats(fold)["folded_quads"] == 1
print("Tests PASS")
