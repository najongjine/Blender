import bpy,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import eyeball_builder as b
import shared_spec as s
bpy.ops.wm.read_factory_settings(use_empty=True)
o=b.build_eyeball()
print(s.mesh_topology_stats(o))
print('intersections',s.self_intersections(o)[:5])
print('folds',s.folded_quad_indices(o)[:5])
co=np.array([v.co[:] for v in o.data.vertices])*1000
faces=np.array([f.vertices[:] for f in o.data.polygons])
corners=co[faces]
ls=np.linalg.norm(np.roll(corners,1,axis=1)-corners,axis=2)
ar=ls.max(axis=1)/ls.min(axis=1)
for i in np.argsort(-ar)[:3]:
    print('worst',i,round(ar[i],2),corners[i].round(2).tolist())
for m in o.data.materials:
    pi=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    print(m.name,len(m.node_tree.nodes),pi.inputs["Roughness"].default_value,pi.inputs["Base Color"].default_value[:])
for j in range(3):
    f=[face.index for face in o.data.polygons if face.material_index==j and co[face.vertices[0],0]>0]
    print(j,len(f),corners[f].min(axis=(0,1)).round(3),corners[f].max(axis=(0,1)).round(3))
tree=BVHTree.FromPolygons(co.tolist(),faces.tolist())
def error(t,r):
    x=53+25.5*np.cos(t)*r
    z=1421.7+18.25*np.sin(t)*r
    y=b.eye_front(x,z)
    q=tree.find_nearest((x,y,z))
    return q[-1],tree.ray_cast((x,y-8,z),(0,1,0))[-1]-8
e=np.array([error(t,r) for t in np.arange(0,2*np.pi,.01) for r in np.arange(.84,1.04,.01)])
print('fit',np.percentile(e,[5,50,95,100],axis=0))
assert not s.self_intersections(o)
s.validate_mesh_topology(o,0)
if 'render' in sys.argv:
    sc=bpy.context.scene
    sc.render.engine='CYCLES'
    sc.cycles.samples=4
    sc.cycles.use_denoising=False
    sc.world=bpy.data.worlds.new('Study')
    sc.world.color=(.55,.55,.55)
    cam=bpy.data.objects.new('Test',bpy.data.cameras.new('Study'))
    sc.collection.objects.link(cam)
    cam.data.type='ORTHO'
    cam.data.ortho_scale=.189
    cam.data.clip_start=.001
    cam.location=(0,-.35,1.4217)
    cam.rotation_euler=(np.pi/2,0,0)
    sc.camera=cam
    sc.render.resolution_percentage=100
    sc.render.resolution_x=1200
    sc.render.resolution_y=450
    sc.render.filepath=str(Path(__file__).resolve().parent/'eye_study.png')
    sc.render.engine='BLENDER_WORKBENCH'
    sc.display.shading.light='STUDIO'
    sc.display.shading.studio_light='paint.sl'
    sc.display.shading.color_type='VERTEX'
    sc.display.shading.show_specular_highlight=False
    bpy.ops.render.render(write_still=True)
