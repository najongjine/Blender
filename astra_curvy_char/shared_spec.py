"""World coordinates, shared neck interface and non-destructive cage checks.

All positions are in metres in object space. Character meshes are built with
identity object transforms, facing -Y, with +X on the character's left.
"""

from collections import Counter
from math import cos, sin, tau

import bmesh
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree


FLOOR_Z = 0.0
CROWN_Z = 1.600
NECK_VERTS = 64
NECK_Z = 1.300
NECK_RX = 0.0390
NECK_CENTER_Y = 0.0030
NECK_FRONT = -0.0405
NECK_BACK = +0.0455
NECK_TILT = 0.010 / 0.044
MIRROR_EPS = 1e-5


def get_neck_support_ring(dz, num_verts=NECK_VERTS):
    """One shared tangent on both sides. Use negative dz below the join.

    The half ring is sampled only once, then reflected exactly. A small
    quadratic term in cos(t) accommodates the slightly asymmetric Y radii.
    """
    if num_verts < 4 or num_verts % 2:
        raise ValueError("The quad seam requires an even count of at least 4")
    half = num_verts // 2
    front = NECK_CENTER_Y - NECK_FRONT
    back = NECK_BACK - NECK_CENTER_Y
    ring = []
    for i in range(half + 1):
        t = tau * i / num_verts
        c = cos(t)
        y = NECK_CENTER_Y - 0.5 * c * ((front + back) + c * (front - back))
        x = 0.0 if i in (0, half) else (NECK_RX - 0.18 * dz) * sin(t)
        ring.append(Vector((x, y + 0.10 * c * dz, NECK_Z + NECK_TILT * y + dz)))
    return ring + [Vector((-x, y, z)) for x, y, z in ring[-2:0:-1]]


def get_neck_seam_ring(num_verts: int = NECK_VERTS):
    """Start on -Y and proceed through +X, counterclockwise from above."""
    return get_neck_support_ring(0.0, num_verts)


def _mirror_pairs(verts):
    """Bind once before relaxation so vertices can never swap partners."""
    pos, neg, mid = [], [], []
    for v in verts:
        if abs(v.co.x) < MIRROR_EPS:
            mid.append(v.index)
        elif v.co.x > 0.0:
            pos.append(v.index)
        else:
            neg.append(v.index)
    if len(pos) != len(neg):
        raise ValueError("Unbalanced X halves in the input cage")
    tree = KDTree(len(neg))
    for i in neg:
        tree.insert(verts[i].co, i)
    tree.balance()
    pairs = []
    for i in pos:
        x, y, z = verts[i].co
        _, j, error = tree.find((-x, y, z))
        if error > MIRROR_EPS:
            raise ValueError(f"Missing reflected partner at vertex {i}, error {error:g} m")
        pairs.append(j)
    if len(set(pairs)) != len(pos):
        raise ValueError("Ambiguous mirror partners in the input cage")
    return pos, pairs, mid


def relax_quads_tangential(bm, iterations=5, factor=0.45, pinned_verts=None):
    """Simultaneous Laplacian updates projected onto current tangent planes.

    Pins can be BMVerts or indices and apply to both sides. The boundary
    stays fixed. Each move is capped relative to the local shortest edge to
    keep small patches stable next to areas with coarser geometry.
    """
    if iterations < 0 or not 0.0 <= factor <= 1.0:
        raise ValueError("Expected iterations >= 0 and 0 <= factor <= 1")
    bm.verts.index_update()
    verts = list(bm.verts)
    pos, neg, mid = _mirror_pairs(verts)
    pins = {v.index if isinstance(v, bmesh.types.BMVert) else int(v)
            for v in (() if pinned_verts is None else pinned_verts)}
    pins.update(v.index for v in verts if v.is_boundary or not v.link_edges)
    pins.update(i for i, j in zip(pos, neg) if j in pins)
    active = [i for i in pos + mid if i not in pins]
    neighbors = [[e.other_vert(verts[i]).index for e in verts[i].link_edges]
                 for i in active]
    co = np.array([tuple(v.co) for v in verts], dtype=np.float64)
    co[mid, 0] = 0.0
    co[neg] = co[pos] * (-1, 1, 1)
    for i in mid + neg:
        verts[i].co = co[i]
    bm.normal_update()
    if not active:
        return

    # Flatten the adjacency lists once. reduceat also handles 3/5-poles.
    starts = np.cumsum([0] + [len(row) for row in neighbors])
    columns = np.concatenate(neighbors)
    count = np.diff(starts)[:, None]
    starts = starts[:-1]
    positive = np.flatnonzero(co[active, 0] > 0.0)
    for _ in range(iterations):
        p = co[active]
        n = np.asarray([tuple(verts[i].normal) for i in active])
        delta = np.add.reduceat(co[columns], starts, axis=0) / count - p
        delta -= (delta * n).sum(axis=1, keepdims=True) * n
        lengths = np.linalg.norm(co[columns] - np.repeat(p, count[:, 0], axis=0), axis=1)
        limit = 0.22 * np.minimum.reduceat(lengths, starts)
        limit[positive] = np.minimum(limit[positive], 0.5 * (p[positive, 0] - MIRROR_EPS))
        scale = np.minimum(factor, limit / np.maximum(np.linalg.norm(delta, axis=1), 1e-20))
        co[active] = p + delta * scale[:, None]
        co[mid, 0] = 0.0
        co[neg] = co[pos] * (-1, 1, 1)
        for i in active + neg:
            verts[i].co = co[i]
        bm.normal_update()


def self_intersections(obj):
    """Sorted pairs of intersecting nonadjacent polygon indices.

    Use Blender's own tessellation for non-planar quads. Neither this check
    nor the topology audit modifies the source mesh.
    """
    mesh = obj.data
    mesh.calc_loop_triangles()
    tris = [tuple(t.vertices) for t in mesh.loop_triangles]
    owner = [t.polygon_index for t in mesh.loop_triangles]
    verts = [set(f.vertices) for f in mesh.polygons]
    tree = BVHTree.FromPolygons([v.co for v in mesh.vertices], tris, all_triangles=True)
    pairs = set()
    for i, j in tree.overlap(tree):
        a, b = owner[i], owner[j]
        if a != b and verts[a].isdisjoint(verts[b]):
            pairs.add((min(a, b), max(a, b)))
    return sorted(pairs)


def _components(graph):
    remaining = set(graph)
    while remaining:
        pending = [remaining.pop()]
        group = []
        while pending:
            i = pending.pop()
            group.append(i)
            for j in graph[i]:
                if j in remaining:
                    remaining.remove(j)
                    pending.append(j)
        yield group


def _orientation(bm, co):
    """Check every surface separately, including the two future eyeballs.

    Adjacent loops must traverse their common edge in opposite directions.
    A virtual cap per rim closes the signed-volume integral. This removes
    the origin dependence of signed volume on an open surface.
    """
    neighbors = {v.index: [] for v in bm.verts}
    rim = {}
    bad_winding = set()
    for e in bm.edges:
        a, b = (v.index for v in e.verts)
        neighbors[a].append(b)
        neighbors[b].append(a)
        if e.is_boundary:
            loop = e.link_loops[0]
            u, v = loop.vert.index, loop.link_loop_next.vert.index
            rim.setdefault(u, []).append(v)
            rim.setdefault(v, []).append(u)
        elif e.is_manifold and not e.is_contiguous:
            bad_winding.update(f.index for f in e.link_faces)

    groups = list(_components(neighbors))
    ids = np.empty(len(co), dtype=int)
    for g, vertices in enumerate(groups):
        ids[vertices] = g
    loops = list(_components(rim))
    centers = {}
    for loop in loops:
        center = np.mean(co[loop], axis=0)
        centers.update(dict.fromkeys(loop, center))

    # Each local tetrahedron contributes six times its signed volume.
    tetrahedra, owners, face_groups = [], [], []
    for f in bm.faces:
        indices = [v.index for v in f.verts]
        first = indices[0]
        face_groups.append(ids[first])
        for a, b in zip(indices[1:], indices[2:]):
            tetrahedra.append((co[first], co[a], co[b]))
            owners.append(ids[first])
    for e in bm.edges:
        if e.is_boundary:
            loop = e.link_loops[0]
            a, b = loop.vert.index, loop.link_loop_next.vert.index
            tetrahedra.append((co[b], co[a], centers[a]))
            owners.append(ids[a])
    volume = np.zeros(len(groups))
    if tetrahedra:
        a, b, c = np.asarray(tetrahedra).transpose(1, 0, 2)
        np.add.at(volume, owners, np.einsum("ij,ij->i", a, np.cross(b, c)) / 6.0)
    bad_winding.update(i for i, g in enumerate(face_groups) if volume[g] <= 0.0)
    return {
        "components": len(groups),
        "boundary_loops": len(loops),
        "broken_boundary": sum(len(n) != 2 for n in rim.values()),
        "inverted_normals": len(bad_winding),
        "volume_m3": float(volume.sum()),
    }


def _face_signature(indices):
    # Cyclic rotations represent the same oriented polygon.
    start = indices.index(min(indices))
    return tuple(indices[start:] + indices[:start])


def _symmetry(co, faces):
    coords = {tuple(p): i for i, p in enumerate(co)}
    mirror = [coords.get((-x, y, z), -1) for x, y, z in co]
    originals = Counter(_face_signature(f) for f in faces)
    reflected = Counter(_face_signature([mirror[i] for i in reversed(f)]) for f in faces)
    return {
        "duplicate_verts": len(co) - len(coords),
        "asymmetric_verts": mirror.count(-1),
        "asymmetric_faces": sum((originals - reflected).values()),
    }


def _corner_signs(edges):
    """Four local Jacobians projected onto each quad's mean normal."""
    corners = np.cross(edges, np.roll(edges, -1, axis=1))
    normal = corners.sum(axis=1)
    return np.einsum("ijk,ik->ij", corners, normal)


def folded_quad_indices(obj):
    """Localize degenerate, folded or concave quads when debugging a patch."""
    faces = [f for f in obj.data.polygons if len(f.vertices) == 4]
    if not faces:
        return []
    co = np.asarray([tuple(v.co) for v in obj.data.vertices])
    quads = co[[tuple(f.vertices) for f in faces]]
    edges = np.roll(quads, -1, axis=1) - quads
    return [faces[i].index for i in np.flatnonzero(_corner_signs(edges).min(axis=1) <= 0.0)]


def _quad_stats(quads):
    """Report edge ratios plus angles to distinguish squares from rhombi."""
    if not len(quads):
        return {}
    edges = np.roll(quads, -1, axis=1) - quads
    lengths = np.linalg.norm(edges, axis=2)
    aspect = lengths.max(axis=1) / np.maximum(lengths.min(axis=1), 1e-20)
    med, p95, p99 = np.percentile(aspect, (50, 95, 99))
    unit = edges / np.maximum(lengths[:, :, None], 1e-20)
    cosine = np.einsum("ijk,ijk->ij", -unit, np.roll(unit, -1, axis=1))
    angle_error = np.degrees(np.arcsin(np.abs(cosine).clip(0, 1)))
    return {
        "aspect_mean": float(aspect.mean()),
        "aspect_median": float(med),
        "aspect_p95": float(p95),
        "aspect_p99": float(p99),
        "aspect_max": float(aspect.max()),
        "angle_error_p95_deg": float(np.percentile(angle_error, 95)),
        "angle_error_max_deg": float(angle_error.max()),
        "folded_quads": int(np.count_nonzero(_corner_signs(edges).min(axis=1) <= 0.0)),
    }


def mesh_topology_stats(obj):
    """Return diagnostics even for an unfinished mesh without fixing it."""
    bm = bmesh.new()
    try:
        bm.from_mesh(obj.data)
        bm.verts.index_update()
        bm.faces.index_update()
        co = np.asarray([tuple(v.co) for v in bm.verts], dtype=float).reshape(-1, 3)
        faces = [[v.index for v in f.verts] for f in bm.faces]
        quads = [f for f in faces if len(f) == 4]
        stats = {
            "vertices": len(co),
            "edges": len(bm.edges),
            "polygons": len(faces),
            "euler": len(co) - len(bm.edges) + len(faces),
            "quads": len(quads),
            "tris": sum(len(f) == 3 for f in faces),
            "ngons": sum(len(f) > 4 for f in faces),
            "loose_verts": sum(not v.link_edges for v in bm.verts),
            "loose_edges": sum(e.is_wire for e in bm.edges),
            "boundary_edges": sum(e.is_boundary for e in bm.edges),
            # The intentional seam has one incident face per boundary edge.
            "non_manifold": sum(not (e.is_manifold or e.is_boundary) for e in bm.edges),
            "non_manifold_verts": sum(not v.is_manifold for v in bm.verts),
            "zero_area": sum(f.calc_area() <= 1e-14 for f in bm.faces),
            "zero_length": sum(e.calc_length() <= 1e-9 for e in bm.edges),
            "nonfinite": int(np.count_nonzero(~np.isfinite(co))),
        }
        stats.update(_orientation(bm, co))
        stats.update(_symmetry(co, faces))
        stats.update(_quad_stats(co[quads]))
        return stats
    finally:
        bm.free()


def validate_mesh_topology(obj, expected_boundary_loops=1):
    """Assert the character topology contract and return the measured stats."""
    stats = mesh_topology_stats(obj)
    faults = {name: stats[name] for name in (
        "tris", "ngons", "non_manifold", "non_manifold_verts", "loose_verts",
        "loose_edges", "inverted_normals", "zero_area", "zero_length",
        "nonfinite", "broken_boundary", "duplicate_verts", "asymmetric_verts",
        "asymmetric_faces", "folded_quads",
    ) if stats.get(name)}
    if not stats["quads"]:
        faults["quads"] = 0
    if stats["boundary_loops"] != expected_boundary_loops:
        faults["boundary_loops"] = stats["boundary_loops"]
    expected_components = 2 if obj.name.split(".")[0] == "Eyeball" else 1
    if stats["components"] != expected_components:
        faults["components"] = stats["components"]
    if faults:
        raise AssertionError(f"{obj.name} topology violations {faults}")
    return stats
