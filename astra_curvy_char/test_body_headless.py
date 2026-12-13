"""Run blender --background --factory-startup --python test_body_headless.py.

The default invocation only builds and verifies in memory. An optional
'-- --save-new' writes a new versioned blend and an orthographic review.
"""
import bpy
import bmesh
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from body_builder import build_body
from shared_spec import (get_neck_seam_ring, get_neck_support_ring,
                         self_intersections, validate_mesh_topology, NECK_VERTS)
from sections import Sections,read_reference


def seam_check(obj):
    bm = bmesh.new()
    try:
        bm.from_mesh(obj.data)
        boundary = {v.co.to_tuple():v for v in bm.verts if v.is_boundary}
        ring = get_neck_seam_ring(NECK_VERTS)
        support = get_neck_support_ring(-.008,NECK_VERTS)
        assert set(boundary) == {p.to_tuple() for p in ring}
        for i,p in enumerate(ring):
            edges = boundary[p.to_tuple()].link_edges
            adjacent = {e.other_vert(boundary[p.to_tuple()]).co.to_tuple() for e in edges}
            assert adjacent == {ring[i-1].to_tuple(),ring[(i+1)%len(ring)].to_tuple(),
                                support[i].to_tuple()}
        print(f"Neck interface {len(ring)} ordered points, max gap to shared ring 0.000000 m")
        return np.array([p[:] for p in ring])*1000
    finally:
        bm.free()


def verify(obj):
    assert obj.name=='Body' and not obj.modifiers
    assert tuple(obj.location)==tuple(obj.rotation_euler)==(0.,0.,0.)
    assert tuple(obj.scale)==(1.,1.,1.)
    assert all(f.use_smooth for f in obj.data.polygons)
    for mesh in (bpy.data.objects['Body.ControlCage'],obj):
        stats = validate_mesh_topology(mesh)
        hits = self_intersections(mesh)
        assert not hits, hits[:10]
        assert stats['euler']==1
        stats['self_intersections']=len(hits)
        print(mesh.name,json.dumps(stats, indent=2))
    assert 10000 <= stats['polygons'] <= 18000
    assert stats['aspect_median']<1.5 and stats['aspect_p95']<2.3
    neck = seam_check(obj)
    p = np.asarray([v.co[:] for v in obj.data.vertices])*1000
    e = np.asarray([tuple(edge.vertices) for edge in obj.data.edges])
    scanner = Sections(p,e)
    def parts(mask):
        graph={i:set() for i in np.flatnonzero(mask)}
        for a,b in e[mask[e].all(1)]:
            graph[a].add(b)
            graph[b].add(a)
        count=0
        while graph:
            pending=[next(iter(graph))]
            while pending:
                pending.extend(graph.pop(pending.pop(),set()))
            count+=1
        return count
    for sign in (1,-1):
        fingers=parts((p[:,0]*sign>320)&(p[:,2]<722))
        toes=parts((p[:,0]*sign>0)&(p[:,1]<-115)&(p[:,2]<40))
        print(f"Distal branches on {sign:+d}X  fingers={fingers} toes={toes}")
        assert fingers==toes==5
    front,side = read_reference()
    digest = hashlib.sha256(p.astype('<f4').tobytes()+e.astype('<i4').tobytes()).hexdigest()
    print("Shape and edge SHA256",digest)

    def group(name):
        idx = obj.vertex_groups[name].index
        return p[[v.index for v in obj.data.vertices
                  if p[v.index,0]>=0 and any(g.group==idx for g in v.groups)]]

    checks = []
    def check(label,measured,target,tol=1.0):
        error = float(measured-target)
        checks.append((label,float(measured),target,error,tol))
    def section(label,z,start=None,end=None,yf=None,yb=None):
        sub = scanner.torso(z)
        lo,hi = sub.min(0),sub.max(0)
        # Full bilateral width above the saddle. Measure a single leg below.
        width = 2*hi[0] if z>=700 else hi[0]-lo[0]
        near=min(side,key=lambda row: abs(row['z_m']*1000-z))
        print(f"{label:<17s} {z:6.1f} {lo[0]:7.2f} {hi[0]:7.2f} {width:7.2f} "
              f"{lo[1]:8.2f} {hi[1]:7.2f} {hi[1]-lo[1]:7.2f}  "
              f"{1000*near['y_front_m']:7.1f} {1000*near['y_back_m']:6.1f}")
        for key,value,target in [('inner X',lo[0],start),('outer X',hi[0],end),
                                 ('front Y',lo[1],yf),('back Y',hi[1],yb)]:
            if target is not None:
                check(label+' '+key,value,target)
        return sub
    print("Millimetres. Neck follows the tilted seam. Width excludes arms from bust to hips.")
    print("The final two columns are the raw side drawing, including overlapping limbs.")
    print("Landmark               Z    Xmin    Xmax   width   Yfront   Yback   depth  raw Ymin   Ymax")
    print(f"Neck seam         1300.0    0.00 {neck[:,0].max():7.2f} {np.ptp(neck[:,0]):7.2f} "
          f"{neck[:,1].min():8.2f} {neck[:,1].max():7.2f} {np.ptp(neck[:,1]):7.2f}")
    section('Shoulders',1225,end=163)
    bust=section('Bust',1092,yf=-148)
    section('Axilla',1080)
    section('Chest fold',1046)
    section('Lumbar',1000,yb=66)
    section('Waist',985,end=106,yf=-87,yb=66)
    section('Navel',925)
    section('High hip',901,end=143)
    section('Sacrum',900,yb=93)
    section('Upper glute',840,yb=125)
    section('Pelvis',835,end=172)
    section('Lower hip',769,end=191)
    section('Glute apex',758,yb=148)
    section('Widest hip',715,end=196)
    section('Crotch',700)
    section('Subgluteal fold',686)
    section('Upper thigh',670,11,194)
    section('Knee',465,38,149)
    section('Calf',345,57,168)
    for z in (145,130,115):
        section('Ankle '+str(z),z,81,145)

    check('Seam width',np.ptp(neck[:,0]),78)
    check('Seam depth',np.ptp(neck[:,1]),86)
    check('Shoulder width',2*scanner.xyz(1225)[1],326)
    check('Bust X at front',bust[bust[:,1].argmin(),0],76)
    check('Bust apex Z',p[p[:,1].argmin(),2],1092)
    check('Glute apex Z',p[p[:,1].argmax(),2],758)
    check('Sternum Y',bust[bust[:,0]==0,1].min(),-98)
    check('Waist width',2*scanner.xyz(985)[1],212)
    check('Hip width',2*scanner.xyz(715)[1],392)
    check('Crotch Z',p[p[:,0]==0,2].min(),700)
    check('Navel Z',group('Navel')[0,2],925)
    for label,target in [('Elbow',(248,16,968)),('Wrist',(362,-10,785))]:
        for key,v,t in zip('XYZ',group(label).mean(0),target):
            check(label+' center '+key,v,t)
    check('Fingertip X',p[:,0].max(),458)
    check('Hand span',np.ptp(p[:,0]),916)
    check('Fingertip Z',p[p[:,0]>320,2].min(),695)
    sole=p[(p[:,0]>0)&(p[:,2]<85)]
    toes=sole[sole[:,1]<-65]
    check('Plantar floor Z',p[:,2].min(),0,.001)
    check('Heel Y',sole[:,1].max(),52)
    check('Big toe Y',sole[:,1].min(),-142)
    check('Foot length',np.ptp(sole[:,1]),194)
    check('Forefoot width',np.ptp(toes[:,0]),78)
    # Compare clean single-limb rows to raster endpoints, separately from
    # the hard sculpt constraints. Pixel boundaries are quantized at 1.37 mm.
    residuals=[]
    for row in front:
        z=row['z_m']*1000
        if 170<z<671:
            inner,outer=row['segs_m'][-1]
            actual=scanner.xyz(z)
            residuals.extend([actual[0]-inner*1000,actual[1]-outer*1000])
        elif 725<z<1040:
            center=[b for a,b in row['segs_m'] if a<0<b]
            if center:
                residuals.append(scanner.xyz(z)[1]-1000*center[0])
    print("Raster front |error| (mm) median, p95, peak",np.percentile(abs(np.array(residuals)),[50,95,100]))
    print("Constraint                       measured    target     delta (mm)")
    for label,v,t,d,tol in checks:
        print(f"{label:31s} {v:9.3f} {t:9.3f} {d:+9.3f}"+("  REVIEW" if abs(d)>tol else ""))
    failures = [label for label,v,t,d,tol in checks if abs(d)>tol]
    assert not failures, failures
    print("PASS - topology, symmetry, seam, dimensions and intersection checks")


def main():
    if not bpy.app.background:
        raise RuntimeError("Run the test in a fresh background process")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    body = build_body()
    verify(body)
    if '--' in sys.argv and '--save-new' in sys.argv[sys.argv.index('--')+1:]:
        from review import save_new
        save_new(body)


if __name__ == '__main__':
    main()
