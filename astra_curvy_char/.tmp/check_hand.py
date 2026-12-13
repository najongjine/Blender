from math import *
import bpy,bmesh,sys,os
from mathutils import Vector, bvhtree
sys.path.insert(0,os.path.dirname(os.path.dirname(__file__)))
from hands import add_hand,sculpt_hand
from shared_spec import folded_quad_indices
class Cage:
    def __init__(self):
        self.verts=[]
        self.faces=[]
    def v(self,*vs):
        self.verts.append(tuple(vs))
        return len(self.verts)-1
    def f(self,*f):
        self.faces.append(tuple(f))
    def bridge(self,a,b):
        for j in range(len(a)): self.f(a[j-1],a[j],b[j],b[j-1])
c=Cage()
old=None
for x,y,z in ((306,4,880),(320,0,860),(332,-3,841),(342,-6,821),(350,-8,803),(362,-10,785)):
    wrist=[c.v(x+20*sin(i*pi/6),y-23*cos(i*pi/6),z+12*sin(i*pi/6)) for i in range(12)]
    if old: c.bridge(old,wrist)
    old=wrist
add_hand(c,wrist)
print("base",len(c.faces)-60)
bpy.ops.wm.read_factory_settings(use_empty=True)
me=bpy.data.meshes.new("test")
me.from_pydata(c.verts,[],c.faces)
ob=bpy.data.objects.new("test",me)
bpy.context.collection.objects.link(ob)
def check(bm):
    bm.normal_update()
    bm.verts.index_update()
    bm.faces.index_update()
    bm.faces.ensure_lookup_table()
    bvh=bvhtree.BVHTree.FromBMesh(bm)
    overlaps=[(i,j) for i,j in bvh.overlap(bvh) if i<j and not set(bm.faces[i].verts).intersection(bm.faces[j].verts)]
    def xyz(p): return tuple(round(x,1) for x in p)
    def fc(i): return xyz(bm.faces[i].calc_center_median())
    print("intersections",len(overlaps), [(i,j,fc(i),fc(j)) for i,j in overlaps[:8]])
    print("nonmanifold",sum(not e.is_manifold and not e.is_boundary for e in bm.edges))
    print("xmax",xyz(max(bm.verts,key=lambda v:v.co.x).co),"zmin",xyz(min(bm.verts,key=lambda v:v.co.z).co))
    aspects=[]
    for f in bm.faces:
        ee=[e.calc_length() for e in f.edges]
        aspects.append((max(ee)/min(ee),f.index))
    aspects.sort()
    print("aspects",round(sum(a for a,_ in aspects)/len(aspects),3),round(aspects[int(len(aspects)*0.95)][0],3),[(round(a,2),i,fc(i)) for a,i in aspects[-5:]])
    angles=sorted((degrees(e.calc_face_angle()),e.index,xyz((e.verts[0].co+e.verts[1].co)/2)) for e in bm.edges if e.is_manifold)
    print("angles",[(round(a,2),i,p) for a,i,p in angles[-5:]])
bm=bmesh.new()
bm.from_mesh(me)
bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
check(bm)
bm.to_mesh(me)
bm.free()
print("base folded",folded_quad_indices(ob))
bpy.context.view_layer.objects.active=ob
mod=ob.modifiers.new("sub","SUBSURF")
mod.levels=1
mod.use_limit_surface=False
bpy.ops.object.modifier_apply(modifier=mod.name)
bm=bmesh.new()
for v in me.vertices:
    if v.co.x>310 and v.co.z<835:
        v.co=sculpt_hand(*v.co)
bm.from_mesh(me)
print("sub folded",folded_quad_indices(ob))
check(bm)
wrists=[me.vertices[i].co.copy() for i in wrist]
print("wrist",sum(wrists,Vector())/len(wrists))
for _ in range(9):
    bm.normal_update()
    def dest(v):
        d=sum((e.other_vert(v).co - v.co for e in v.link_edges), Vector())/len(v.link_edges)
        return v.co + .45*(d-v.normal.dot(d)*v.normal)
    ds=[dest(v) for v in bm.verts]
    for v,p in zip(bm.verts,ds):
        if v.co.z>=700 and v.co.x<=450 and not (v.co.x<380 and v.co.z<717): v.co=p
bm.to_mesh(me)
print("smoothed folded",folded_quad_indices(ob))
check(bm)
bm.free()
for p in me.polygons: p.use_smooth=True
def ranges(z):
    points=[]
    for e in me.edges:
        a,b=[me.vertices[i].co for i in e.vertices]
        if (a.z<z)!=(b.z<z):
            points.append(a.lerp(b,(z-a.z)/(b.z-a.z)).x)
    points.sort()
    groups=[]
    for x in points:
        if not groups or groups[-1][-1]+6<x: groups.append([])
        groups[-1].append(x)
    print(z,[(round(a[0],2),round(a[-1],2)) for a in groups])
for z in range(820,689,-5): ranges(z)
wrists=[me.vertices[i].co.copy() for i in wrist]
print("wrist",sum(wrists,Vector())/len(wrists))
if "render" not in sys.argv: sys.exit(0)
scene=bpy.context.scene
scene.render.engine="CYCLES"
scene.cycles.samples=4
scene.cycles.use_denoising=True
scene.cycles.max_bounces=1
scene.render.resolution_x=780
scene.render.resolution_y=780
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new("test")
scene.world.color=(.3,.32,.38)
target=Vector((392,-8,754))
bpy.ops.object.camera_add(location=(0,0,0))
camera=bpy.context.object
camera.data.type='ORTHO'
camera.data.ortho_scale=166
camera.data.clip_end=3000
scene.camera=camera
for lightvec in ((-1,-1,1),(.5,1,1),(.25,.1,-1)):
    bpy.ops.object.light_add(type='SUN',location=(0,0,0))
    light=bpy.context.object
    light.rotation_euler=Vector(lightvec).to_track_quat('Z','Y').to_euler()
    light.data.energy=2.6 if lightvec[-1]>0 else .9
    light.data.angle=.3
for i,direction in enumerate(((0,-1,0),(.85,.53,.4),(-.85,-.53,-.4),(1,0,0))):
    camera.location=target+Vector(direction)*450
    camera.rotation_euler=(camera.location-target).to_track_quat('Z','Y').to_euler()
    scene.render.filepath=os.path.join(os.path.dirname(__file__),f"hand{i}.png")
    bpy.ops.render.render(write_still=True)
