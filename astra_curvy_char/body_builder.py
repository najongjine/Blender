"""Phase 1, Blender 5.3. Build from an empty scene or supply a collection."""
import sys
from pathlib import Path
from math import exp, atan2, tau
import bpy
import bmesh
import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0,str(HERE))
from cage import Cage, subdivide
from anatomy import torso
from limbs import arm, leg
from feet import sculpt_foot
from hands import sculpt_hand
import shared_spec as spec
from sculpt import silhouette, ease
from quality import refine


def _neck(bm):
    rim = [v for v in bm.verts if v.is_boundary]
    assert len(rim) == spec.NECK_VERTS
    def phase(v):
        return round(atan2(v.co.x/0.039,(.0025-v.co.y)/.043)*spec.NECK_VERTS/tau)%spec.NECK_VERTS
    rim.sort(key=phase)
    assert list(map(phase,rim)) == list(range(len(rim)))
    seam = spec.get_neck_seam_ring()
    support = spec.get_neck_support_ring(-.008)
    guard = set(rim)
    for i,v in enumerate(rim):
        v.co = seam[i]
        w, = [e.other_vert(v) for e in v.link_edges if not e.is_boundary]
        w.co = support[i]
        guard.add(w)
    return guard


def _fair_transitions(bm, guard):
    """Biharmonic fairing of patch junctions in the sculpt pass.

    High-frequency ripples are removed before the strictly tangential pass.
    Short edges have more influence, independent of local patch resolution.
    """
    verts = list(bm.verts)
    p = np.asarray([v.co[:] for v in verts],dtype=float)*1000
    x,y,z = p.T
    x = abs(x)
    w = np.where((z>638)&(z<1262)&(x<216),1.,0.)
    w[(z<710)&(z>675)&(y>80)] *= .33
    w[(z<847)&(y>70)&(x<6)] *= .20
    w[(z>1035)&(z<1055)&(y<-61)] *= .4
    w[(z>906)&(z<949)&(y<-76)&(x<16)] = 0
    w[[v.index for v in guard if v.co.z>1.245]] = 0.
    edges = np.array([[u.index,v.index] for u,v in (e.verts for e in bm.edges)])
    links = np.concatenate((edges,edges[:,::-1]))
    i,j = links[np.argsort(links[:,0])].T
    starts = np.flatnonzero(np.r_[True, i[:-1]!=i[1:]])
    weights = 1./np.linalg.norm(p[i]-p[j],axis=1)
    weights /= np.add.reduceat(weights,starts)[i]
    def delta(data):
        return np.add.reduceat(weights[:,None]*data[j],starts,axis=0)-data
    for _ in range(16):
        p -= .38*w[:,None]*delta(delta(p))
    for v,co in zip(verts,p):
        v.co = co*.001


def _shape(bm, landmarks):
    guard = _neck(bm)
    for v in bm.verts:
        if v in guard:
            continue
        x,y,z = v.co*1000
        side = -1 if x < 0 else 1
        x = abs(x)
        def g(a, b):
            return exp(-a*a-b*b)
        if z<130:
            x,y,z = sculpt_foot(x,y,z)
            if y < -95 or z<1.5:
                guard.add(v)
        elif x>320 and z<810:
            x,y,z = sculpt_hand(x,y,z)
            if x>450 or z<700 or (z<717 and x<380):
                guard.add(v)
        elif z>1010 and x<148:
            if y< -30:
                y -= 4.5*g((z-1228-.10*x)/9,(x-59)/45)
                y += 3*g((z-1232)/9,x/12)
                y += 2.4*g((z-1041)/6,(x-77)/45)
                if abs(z-1045)<9 and 27<x<119:
                    guard.add(v)
            if y>38:
                y += 2.8*g((x-59-.28*(z-1130))/24,(z-1147)/54)
                y -= 4*g(x/15,(z-1090)/120)
        x,y,z = silhouette(x,y,z)
        if y>56 and ((x<2.5 and 737<z<787) or (53<x<99 and abs(z-685)<3)):
            guard.add(v)
        if x<1 and y < -70 and 921 < z < 929:
            guard.add(v)
        if x>135 and 1200<z<1250:
            x -= 2.23*g((z-1225)/14,(x-164)/19)
        v.co = (side*x*.001,y*.001,z*.001)
    _fair_transitions(bm,guard)
    _relief(bm,guard)
    # The crotch-to-cleft flow turns by nearly 90 degrees. Keep both
    # five-poles off the bend and preserve the inside of the fold.
    bm.verts.ensure_lookup_table()
    for i,xyz in landmarks.items():
        bm.verts[i].co=tuple(v*.001 for v in xyz)
        guard.add(bm.verts[i])
    spec.relax_quads_tangential(bm,iterations=6,factor=.47,pinned_verts=guard)
    guard.update(v for v in bm.verts if abs(v.co.x)>.32 or v.co.z<.13)
    spec.relax_quads_tangential(bm,iterations=15,factor=.47,pinned_verts=guard)
    locked = {v for v in guard if abs(v.co.x)<.31 and v.co.z>.13}
    for v in bm.verts:
        x,y,z = v.co*1000
        x=abs(x)
        if (x>320 and z<810) or z<2 or (z<90 and (y>47 or y<-116 or x>154 or x<80)):
            locked.add(v)
    refine(bm,locked)
    spec.relax_quads_tangential(bm,iterations=1,factor=.18,pinned_verts=locked)


def _relief(bm,guard):
    """Place soft landmarks on the faired surface, before final relaxation."""
    def field(a,b):
        return exp(-a*a-b*b)
    for v in bm.verts:
        if v.co.z<.12 or v.co.z>1.26:
            continue
        x,y,z = v.co*1000
        sign = -1 if x<0 else 1 if x>0 else 0
        x = abs(x)
        if x<67 and 652<z<719:
            if x<.01:
                z += (700 + 1.2*(y/60)**4-z)*ease((713-z)/13)
                if abs(y)<21:
                    guard.add(v)
            else:
                z += 4.9*field(x/20,(z-696)/18)
        if x<201 and 633<z<944:
            x += .36*field((x-195)/39,(z-733)/95)
            x += .41*field((x-144)/37,(z-901)/50)
            if y>41:
                z += 8.0*field((x-150)/41,(z-688)/39)
                z += 3.0*field((x-33)/18,(z-689)/27)
                y += .6*field((z-900)/38,(x-34)/58)
                z -= .9*field((x-78)/45,(z-759)/43)
                r2=(x-78)**2+(z-758)**2
                if r2<34**2:
                    y += (148.18-.0053*r2-y)*ease(1-r2/(34**2))
            if y < -50:
                y -= 1.2*field((x-100)/54,(z-663)/52)
                y += 2.3*field((z-746-.56*(x-72))/12,(x-73)/48)
        if y>0 and x<105 and 905<z<1120:
            y += .88*field((x-21)/44,(z-981)/34)
        if 1130<z<1258 and x<124 and y< -25:
            y -= 2.4*field((z-1227-.13*x)/9,(x-53)/44)
            y += 2.8*field(x/16,(z-1233)/14)
        if 1030<z<1170 and y < -65:
            z -= .85*field((x-76)/55,(z-1092)/30)
            x -= .6*field((x-76)/32,(z-1092)/33)
            y += .9*field(x/13,(z-1092)/32)
            y -= .2*field((x-76)/39,(z-1092)/38)
        if 655<z<1170 and x<124 and y>60:
            y -= 1.4*field((x-55-.34*(z-1105))/11,(z-1115)/44)
        if 416<z<540 and y<0:
            y += 2.4*field((abs(x-94)-29)/9,(z-462)/22)
            y += 1.2*field((x-95)/14,(z-459)/30)
        if 905<z<1017 and x>194:
            x -= .7*field((x-248)/77,(z-968)/37)
            y += .7*field((x-248)/77,(z-968)/37)
            z += .55*field((x-248)/77,(z-968)/37)
            y += 2.0*field((x-244)/17,(z-971)/10) if y<0 else 0.
        v.co = (sign*x*.001,y*.001,z*.001)
    spec.relax_quads_tangential(bm,iterations=0,pinned_verts=guard)


def _skin():
    mat = bpy.data.materials.new("Body | Apricot")
    mat.use_nodes = True
    mat.diffuse_color=(.93,.55,.40,1.)
    shader = next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value=mat.diffuse_color
    shader.inputs['Roughness'].default_value=.54
    shader.inputs['Specular IOR Level'].default_value=.27
    return mat


def build_body(collection=None) -> bpy.types.Object:
    """Create Body and a hidden, editable pre-subdivision control cage."""
    if collection is None:
        collection = bpy.context.scene.collection
    c = Cage()
    socket,pelvis,cleft = torso(c)
    arm(c,socket)
    leg(c,pelvis,cleft)
    cage, mirror = c.full_mesh("Body.Cage")
    backup = bpy.data.objects.new("Body.ControlCage",cage)
    collection.objects.link(backup)
    backup.hide_viewport=True
    backup.hide_render=True
    mesh, edges, offset = subdivide(cage)
    high,side,low = c.diamonds[0]
    saddle = {high:(0,76,718),low:(0,51,700.7),
              offset+2*len(c.faces):(0,68,704)}
    for i,s in ((side,1),(mirror[side],-1)):
        saddle[tuple(sorted((high,i)))] = (10*s,76.5,705.5)
        saddle[tuple(sorted((low,i)))] = (11*s,61,696)
        saddle[i] = (22*s,75.5,692)
    anchors = {edges[k] if isinstance(k,tuple) else k:xyz for k,xyz in saddle.items()}
    # Preserve the designed extrema of both concentric grid caps.
    for name,(x,y,z) in [('Bust apex',(76,-148,1092)),('Glute apex',(78,148.2,758))]:
        i, = c.groups[name]
        anchors[i],anchors[mirror[i]] = (x,y,z),(-x,y,z)
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        _shape(bm,anchors)
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()
    obj=bpy.data.objects.new("Body",mesh)
    collection.objects.link(obj)
    obj.data.materials.append(_skin())
    for f in mesh.polygons:
        f.use_smooth=True
    for name,ids in c.groups.items():
        full=ids | {mirror[i] for i in ids}
        group = obj.vertex_groups.new(name=name)
        full.update(idx for (a,b),idx in edges.items() if a in full and b in full)
        group.add(sorted(full),1.,'REPLACE')
    return obj
