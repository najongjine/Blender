import bpy,bmesh,sys,os
from mathutils import Vector
sys.path.insert(0,os.path.dirname(os.path.dirname(__file__)))
from hands import add_hand,sculpt_hand
from cage import Cage,subdivide
from limbs import arm
from shared_spec import mesh_topology_stats,self_intersections,relax_quads_tangential
from math import *
c=Cage()
socket=c.ring([(120,5-53*cos(i*pi/6),1168+60*sin(i*pi/6)) for i in range(12)])
arm(c,socket)
cage,mir=c.full_mesh("test")
mesh,ee,offset=subdivide(cage)
bm=bmesh.new()
bm.from_mesh(mesh)
pins=set()
for v in bm.verts:
    x,y,z=v.co*1000
    if abs(x)>310 and z<835:
        p,q,r=sculpt_hand(abs(x),y,z)
        v.co=(copysign(p*.001,x),q*.001,r*.001)
        if p>450 or r<700 or (p<380 and r<717): pins.add(v)
relax_quads_tangential(bm,6,.47,pins)
bm.to_mesh(mesh)
bm.free()
ob=bpy.data.objects.new("test",mesh)
group=c.groups['Wrist']
expanded=group|{i for (a,b),i in ee.items() if a in group and b in group}
for ids in [group,expanded]:
    vs=[mesh.vertices[i].co*1000 for i in ids]
    print("wrist",len(ids),sum(vs,Vector())/len(ids))
print("xmax",max(v.co.x for v in mesh.vertices)*1000,"zmin",min(v.co.z for v in mesh.vertices)*1000)
print(mesh_topology_stats(ob))
print("intersections",self_intersections(ob))
