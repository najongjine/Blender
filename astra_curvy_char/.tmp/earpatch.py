from pathlib import Path
import sys,json,bpy,bmesh,math,numpy as np
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from shared_spec import *
from cage import Cage, perimeter
from ears import add_ear
from quality import refine
bpy.ops.wm.read_factory_settings(use_empty=True)
c=Cage()
def skull(u,v):
    from cranial import section
    return section(34+u,1440-v*4.8)
grid = {(i,j):c.v(*skull(i,j)) for i in range(-10,17) for j in range(-8,19) if not (0<i<6 and 0<j<10)}
for i in range(-10,16):
    for j in range(-8,18):
        if 0<=i<6 and 0<=j<10:
            continue
        c.f(grid[i,j],grid[i+1,j],grid[i+1,j+1],grid[i,j+1])
rim = [grid[key] for key in perimeter(6,10)]
if (root/'.tmp/earrim.json').exists():
    coords = json.loads((root/'.tmp/earrim.json').read_text())
    for i,p in zip(rim,coords):
        c.verts[i]=p
base=len(c.verts)
count=len(c.faces)
add_ear(c,rim)
end=len(c.faces)
mesh,mir=c.full_mesh('test')
obj=bpy.data.objects.new("Ear",mesh)
bpy.context.collection.objects.link(obj)
def report():
    hits=self_intersections(obj)
    folds=folded_quad_indices(obj)
    print('issues',len(hits),len(folds),hits[:3],folds[:6])
    print(mesh_topology_stats(obj))
    verts=np.array([v.co[:] for v in mesh.vertices])*1000
    ear=verts[base:len(c.verts)]
    print('ranges',ear.min(0),ear.max(0),ear[ear[:,0].argmax()])
    q=verts[np.array([f.vertices[:] for f in mesh.polygons])[count:end]]
    e=np.roll(q,-1,1)-q
    l=np.linalg.norm(e,axis=2)
    ar=l.max(1)/l.min(1)
    unit=e/l[:,:,None]
    ang=np.max(abs(np.sum(unit*np.roll(unit,1,axis=1),axis=2)),axis=1)
    for i in np.argsort(-ang)[:3]:
        print('angle',i,np.degrees(np.arcsin(ang[i])).round(1), q[i].round(1))
    print('aspect',np.percentile(ar,[50,95,100]))
    for i in np.argsort(-ar)[:4]:
        print('ar',i,ar[i].round(1), q[i].mean(0).round(1),l[i].round(1))
    for i in folds[:4]:
        print('fold',i-count,verts[list(mesh.polygons[i].vertices)].round(1))
report()
bm=bmesh.new()
bm.from_mesh(mesh)
bm.verts.ensure_lookup_table()
locked={bm.verts[i] for i in c.groups['Ear detail']}
relax_quads_tangential(bm,iterations=6,factor=.47,pinned_verts=locked)
refine(bm,locked,18)
bm.to_mesh(mesh)
bm.free()
mesh.update()
report()
for f in mesh.polygons:
    f.use_smooth=True
if "preview" in sys.argv:
    s=bpy.context.scene
    s.render.engine='BLENDER_WORKBENCH'
    s.world=bpy.data.worlds.new('studio')
    s.world.color=(.05,.075,.1)
    s.display.render_aa='8'
    sh=s.display.shading
    sh.light='STUDIO'
    sh.studio_light='paint.sl'
    sh.color_type='SINGLE'
    sh.single_color=(.8,.615,.50)
    sh.show_cavity=True
    sh.cavity_type='BOTH'
    sh.curvature_ridge_factor=.4
    sh.curvature_valley_factor=.75
    sh.cavity_ridge_factor=.55
    sh.cavity_valley_factor=1.3
    sh.show_specular_highlight=False
    sh.show_object_outline=False
    camera=bpy.data.objects.new('camera',bpy.data.cameras.new('ear'))
    s.collection.objects.link(camera)
    s.camera=camera
    camera.data.type='ORTHO'
    camera.data.ortho_scale=.075
    s.render.resolution_x=400
    s.render.resolution_y=550
    s.render.resolution_percentage=100
    for i,direction in enumerate([(1,0,0),(1,-1,0),(.1,-1,0),(.2,1,0)]):
        target=Vector((.112,.01,1.416))
        camera.location=Vector(direction)*.5+target
        camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler()
        s.render.filepath=str(root/'.tmp'/('ear_demo%d.png'%i))
        bpy.ops.render.render(write_still=True)
