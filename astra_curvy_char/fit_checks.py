"""Independent numerical audit of the assembled character. Meshes are read only."""

from math import ceil
import json
import bmesh
import numpy as np
from mathutils.bvhtree import BVHTree
from shared_spec import NECK_VERTS, get_neck_seam_ring, get_neck_support_ring


class _Surface:
    """Use Blender's actual tessellation, including its choice of quad diagonal."""

    def __init__(self, obj):
        self.obj = obj
        mesh = obj.data
        mesh.calc_loop_triangles()
        self.xyz = np.array([v.co[:] for v in mesh.vertices], dtype=float)
        self.triangles = [tuple(t.vertices) for t in mesh.loop_triangles]
        self.owners = [t.polygon_index for t in mesh.loop_triangles]
        self.bvh = BVHTree.FromPolygons(self.xyz, self.triangles, all_triangles=True)

    def group(self, name):
        group = self.obj.vertex_groups.get(name)
        if group is None:
            return set()
        return {v.index for v in self.obj.data.vertices
                if any(g.group == group.index and g.weight > .5 for g in v.groups)}

    def loops(self, name):
        """Order group vertices by mesh adjacency. No angular sorting assumptions."""
        graph = {i: set() for i in self.group(name)}
        for e in self.obj.data.edges:
            a, b = e.vertices
            if a in graph and b in graph:
                graph[a].add(b)
                graph[b].add(a)
        if any(len(adj) != 2 for adj in graph.values()):
            return []
        result = []
        while graph:
            current = min(graph)
            path = []
            while current in graph:
                path.append(current)
                adj = graph.pop(current)
                current = min(adj) if len(path) == 1 else next(i for i in adj if i != path[-2])
            result.append(self.xyz[path])
        return result

    def collisions(self, other, shared=None):
        pairs = set()
        for a, b in self.bvh.overlap(other.bvh):
            if shared:
                # Only a triangle pair actually sharing the authorized rim
                # vertex/edge may touch. Nearby geometry is still tested.
                if any(shared.get(i) in other.triangles[b] for i in self.triangles[a]):
                    continue
            pairs.add((self.owners[a], other.owners[b]))
        return sorted(pairs)


def _neck(surface, dz):
    bm = bmesh.new()
    try:
        bm.from_mesh(surface.obj.data)
        bm.verts.index_update()
        verts = [v for v in bm.verts if v.is_boundary]
        expected = np.asarray([v[:] for v in get_neck_seam_ring()])
        if len(verts) != NECK_VERTS:
            return None
        indices = np.array([v.index for v in verts])
        err = np.linalg.norm(surface.xyz[indices, None, :]-expected[None, :, :], axis=2)
        order = err.argmin(axis=0)
        if len(set(order)) != NECK_VERTS:
            return None
        ring = [verts[i] for i in order]
        supports = []
        for i, v in enumerate(ring):
            if {e.other_vert(v) for e in v.link_edges if e.is_boundary} != {
                    ring[i-1], ring[(i+1) % NECK_VERTS]}:
                return None
            inside = [e.other_vert(v) for e in v.link_edges if not e.is_boundary]
            if len(inside) != 1:
                return None
            supports.append(inside[0].index)
        edge = next(e for e in ring[0].link_edges if e.other_vert(ring[0]) == ring[1])
        direction = 1 if edge.link_loops[0].vert == ring[0] else -1
        target = np.asarray([v[:] for v in get_neck_support_ring(dz)])
        seam_error = np.linalg.norm(surface.xyz[indices[order]]-expected, axis=1)
        support_error = np.linalg.norm(surface.xyz[supports]-target, axis=1)
        return indices[order].tolist(), direction, float(seam_error.max()), float(support_error.max())
    finally:
        bm.free()


def _seam_checks(body, head, stats, failures):
    bottom = _neck(body, -.008)
    top = _neck(head, .008)
    shared = {}
    if bottom is None or top is None:
        failures.append("Expected the ordered 64-point neck rim and its single support row")
    else:
        a, b = bottom[0], top[0]
        gap = np.linalg.norm(body.xyz[a]-head.xyz[b], axis=1)
        stats.update(neck_count=len(a), neck_gap_m=float(gap.max()),
                     seam_template_error_m=max(bottom[2], top[2]),
                     support_template_error_m=max(bottom[3], top[3]),
                     opposite_boundary_winding=bottom[1] != top[1])
        if bottom[1] == top[1] or gap.max() != 0 or max(*bottom[2:], *top[2:]) >= 1.e-6:
            failures.append("Neck coordinates, support row, or directed seam do not match")
        shared = dict(zip(a, b))
    collisions = body.collisions(head, shared)
    stats["body_head_intersections"] = len(collisions)
    if collisions:
        failures.append(f"Body/Head intersect at face pairs {collisions[:6]}")


def _margin_checks(loops, eye, stats, failures):
    # For distance d to a fixed surface, |d(a)-d(b)| <= |a-b|. This
    # bounds the clearance between samples as well as at the measured points.
    samples = []
    bound = 0.
    for ring in loops:
        for a, b in zip(ring, np.roll(ring, -1, axis=0)):
            length = np.linalg.norm(b-a)
            count = max(8, ceil(length/.00005))
            while True:
                points = np.linspace(a, b, count+1)
                dist = np.array([eye.bvh.find_nearest(p)[3] for p in points])
                upper = float((dist[1:]+dist[:-1]+length/count).max()*.5)
                if upper < .0004 or dist.max() >= .0004 or count >= 4096:
                    break
                count *= 2
            bound = max(bound, upper)
            samples.extend(zip(dist[:-1], points[:-1]))
    mm = np.asarray([d for d, _ in samples])*1000
    stats.update(lid_samples=len(mm), lid_gap_min_mm=float(mm.min()),
                 lid_gap_mean_mm=float(mm.mean()), lid_gap_max_mm=float(mm.max()),
                 lid_gap_upper_bound_mm=bound*1000)
    if bound >= .0004:
        at = (1000*samples[mm.argmax()][1]).round(4)
        failures.append(f"Eyelid clearance exceeds tolerance near {at} mm")


def _outside_apertures(points, loops):
    """Even/odd test in the same XZ projection used in the frontal drawing."""
    x, z = points[:, 0], points[:, 2]
    inside = np.zeros(len(points), dtype=bool)
    for ring in loops:
        for a, b in zip(ring, np.roll(ring, -1, axis=0)):
            if a[2] != b[2]:
                inside ^= ((a[2] > z) != (b[2] > z)) & (
                    x < a[0]+(b[0]-a[0])*(z-a[2])/(b[2]-a[2]))
    return ~inside


def _coverage(head, eye, loops, stats, failures):
    """For each globe vertex outside the opening, require occluding skin.

    The first Head triangle in a frontal ray must be in front of that
    vertex and must belong to the exterior, even when the globe is tilted.
    Global triangle intersections check the other viewing directions.
    """
    lining = head.group("Socket lining")
    if not lining:
        failures.append("Missing Socket lining vertex group")
    outside = _outside_apertures(eye.xyz, loops)
    exposed = []
    min_depth = None
    for i in np.flatnonzero(outside):
        x, y, z = eye.xyz[i]
        point, _, tri, _ = head.bvh.ray_cast((x, -.3, z), (0, 1, 0))
        if point is None or point.y >= y or lining.issuperset(head.triangles[tri]):
            exposed.append(int(i))
        else:
            depth = float((y-point.y)*1000)
            min_depth = depth if min_depth is None else min(depth, min_depth)
    stats.update(eye_vertices=len(eye.xyz), outside_window_vertices=int(outside.sum()),
                 skin_depth_min_mm=min_depth, protruding_vertices=len(exposed))
    if exposed:
        failures.append(f"Globe vertices missing exterior cover {exposed[:8]}")
    if outside.all() or not outside.any():
        failures.append("Implausible coverage of eye windows")
    # Both intended lines of sight must encounter the globe before the
    # recessed cup. A buried or absent eyeball also fails the assembly.
    for sign in (-1, 1):
        origin = (sign*.053, -.3, 1.4217)
        skin = head.bvh.ray_cast(origin, (0, 1, 0))[0]
        globe = eye.bvh.ray_cast(origin, (0, 1, 0))[0]
        if globe is None or skin is None or skin.y <= globe.y:
            failures.append(f"No unobstructed cornea on {sign:+d}X")


def verify_fit(body, head, eye, strict=True):
    """Print and return JSON-compatible results. Distances use the indicated units."""
    stats = {}
    failures = []
    for obj in (body, head, eye):
        if not (obj.matrix_world.is_identity and obj.matrix_basis.is_identity):
            failures.append(f"{obj.name} has a nonidentity transform")
    body, head, eye = map(_Surface, (body, head, eye))
    _seam_checks(body, head, stats, failures)
    contacts = head.collisions(eye)
    stats["head_eye_intersections"] = len(contacts)
    if contacts:
        failures.append(f"Head/Eye intersect at face pairs {contacts[:8]}")
    for name, test in (("Aperture", _coverage), ("Lid margin", _margin_checks)):
        loops = head.loops(name)
        if len(loops) != 2 or {int(np.sign(r[:, 0].mean())) for r in loops} != {-1, 1}:
            failures.append(f"{name} must contain one complete loop on each side")
        elif name == "Aperture":
            test(head, eye, loops, stats, failures)
        else:
            test(loops, eye, stats, failures)
    stats["failures"] = failures
    print("Assembly fit", json.dumps(stats, indent=2))
    if strict and failures:
        raise AssertionError(" / ".join(failures))
    return stats
