import os,sys,math,bpy,bmesh,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from math import sin,cos,pi
root=os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0,root)
import feet

class C:
    def __init__(self):
        self.verts=[]
        self.faces=[]
    def v(self,*p):
        self.verts.append(p)
        return len(self.verts)-1
    def f(self,*f):
        self.faces.append(f)
    def bridge(self,l,r):
        for i in range(len(l)):
            self.f(l[i-1], l[i], r[i], r[i-1])
c=C()
def ankle(z): return [c.v(113+32.4*sin(i*2*pi/24),4-47*cos(i*2*pi/24),z) for i in range(24)]
row=ankle(130)
c.bridge(ankle(145),row)
feet.add_foot(c,row)
assert {i for face in c.faces for i in face} == set(range(len(c.verts)))
print('base verts',len(c.verts),'faces',len(c.faces)-24,flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
m=bpy.data.meshes.new('foot')
m.from_pydata([tuple(u*.001 for u in p) for p in c.verts],[],c.faces)
ob=bpy.data.objects.new('test',m)
bpy.context.scene.collection.objects.link(ob)
bpy.context.view_layer.objects.active=ob
def check(m):
    bm=bmesh.new()
    bm.from_mesh(m)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
    bm.normal_update(); bm.faces.ensure_lookup_table()
    tree=BVHTree.FromBMesh(bm)
    overlaps=[(a,b) for a,b in tree.overlap(tree) if a<b and not any(v in bm.faces[b].verts for v in bm.faces[a].verts)]
    print('Boundary len',len([e for e in bm.edges if e.is_boundary]),'Nonman',len([e for e in bm.edges if not e.is_manifold and not e.is_boundary]),'self intersections',len(overlaps),str(overlaps[:5]))
    print('xyz range',np.asarray([v.co for v in bm.verts]).min(axis=0)*1000,np.asarray([v.co for v in bm.verts]).max(axis=0)*1000)
    print('volume',bm.calc_volume()*1000,'worst angle',max(e.calc_face_angle(0) for e in bm.edges)*180/pi)
    metrics=[]
    for f in bm.faces:
        corner=[(v.vert.co-v.link_loop_prev.vert.co).cross(v.link_loop_next.vert.co-v.vert.co).normalized().dot(f.normal) for v in f.loops]
        e=[ed.calc_length() for ed in f.edges];ratio=max(e)/min(e)
        metrics.append((min(corner),ratio,f.index,tuple(round(x*1000,2) for x in f.calc_center_median())))
    print('inverted',len([k for k in metrics if k[0]<=0]),'lowest corner',sorted(metrics)[:3])
    print('aspects p50, p90, p99, max',np.percentile([x[1] for x in metrics],[50,90,99,100]),sorted(metrics,key=lambda k:-k[1])[:3])
    bm.to_mesh(m);bm.free()
check(m)
mod=ob.modifiers.new('smooth','SUBSURF')
mod.levels=1
mod.use_limit_surface=False
bpy.ops.object.modifier_apply(modifier=mod.name)
m=ob.data
for v in m.vertices:
    v.co=Vector(feet.sculpt_foot(*(v.co*1000)))*.001
for f in m.polygons:f.use_smooth=True
check(m)
pos=np.asarray([v.co for v in m.vertices])*1000
for f in m.polygons:
    coords=pos[list(f.vertices)]
    ll=np.linalg.norm(coords-np.roll(coords,1,axis=0),axis=1)
    if np.max(ll)/np.min(ll)>4:print('risk',f.index,'coords=',coords.round(2).tolist())
def section(axis,val):
    co=pos[np.asarray([e.vertices for e in m.edges])]
    a,b=co[:,0,:],co[:,1,:]
    sel=(a[:,axis]<val)^(b[:,axis]<val)
    a,b=a[sel],b[sel]
    p=a+((val-a[:,axis])/(b[:,axis]-a[:,axis]))[:,None]*(b-a)
    if len(p):
        u,v=p.min(axis=0),p.max(axis=0)
        print('xyz'[axis],val,'limits',u.round(2),v.round(2),'width',round(v[0]-u[0],2))
for z in [130,120,115,100,90,80,70,60,50,40,30,25,20,15,10,5,1]:section(2,z)
for y in [42,32,10,0,-15,-30,-45,-60,-75,-85,-90,-95,-100,-110,-120,-130]:section(1,y)
for i in range(3):
    k=pos[:,i].argmax()
    j=pos[:,i].argmin()
    print('axis',i,'max',pos[k],'min',pos[j])
print('floor verts',len(pos[pos[:,2]<.001]),flush=True)
if '--show' in sys.argv:
    sc=bpy.context.scene
    sc.render.engine='BLENDER_WORKBENCH'
    sc.display.shading.light='STUDIO'
    sc.display.shading.show_cavity=True
    sc.display.shading.cavity_type='BOTH'
    sc.display.shading.color_type='SINGLE'
    sc.display.shading.single_color=(.85,.63,.50)
    sc.display.shading.show_specular_highlight=True
    sc.render.resolution_x=680
    sc.render.resolution_y=600
    sc.render.resolution_percentage=100
    bpy.ops.object.camera_add(location=(0,0,0))
    cam=bpy.context.object
    sc.camera=cam
    cam.data.type='ORTHO'
    cam.data.ortho_scale=.24
    for i,d in enumerate(((.45,-.9,.39),(-1,-.1,.12),(.08,-.45,1),(.55,-.8,-.50))):
        cam.location=Vector((.113,-.045,.062))+Vector(d)
        cam.rotation_euler=(-Vector(d)).to_track_quat('-Z','Y').to_euler()
        sc.render.filepath=os.path.join(root,'.tmp','feet'+str(i)+'.png')
        bpy.ops.render.render(write_still=True)
