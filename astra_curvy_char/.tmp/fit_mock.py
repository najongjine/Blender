from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fit_checks import *
import bpy
from math import cos,sin,tau,pi,sqrt
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)


class Mock:
    def __init__(self):
        self.xyz=[]
        self.quads=[]
        self.group={}
    def ring(self,coords,name=None):
        pts=list(coords)
        ids=list(range(len(self.xyz), len(self.xyz)+len(pts)))
        self.xyz.extend(pts)
        if name:
            self.group.setdefault(name,[]).extend(ids)
        return ids
    def bridge(self,a,b):
        for i in range(len(a)):
            self.quads.append((a[i-1],a[i],b[i],b[i-1]))
    def object(self,name):
        data=bpy.data.meshes.new(name)
        data.from_pydata(self.xyz,[],self.quads)
        obj=bpy.data.objects.new(name,data)
        bpy.context.scene.collection.objects.link(obj)
        for name,indices in self.group.items():
            obj.vertex_groups.new(name=name).add(indices,1,'REPLACE')
        return obj

rim=get_neck_seam_ring()
h,b,e=Mock(),Mock(),Mock()
h.bridge(h.ring(rim),h.ring(get_neck_support_ring(.008)))
b.bridge(b.ring(get_neck_support_ring(-.008)),b.ring(rim))
h.quads.append(list(reversed(range(64,128))))
b.quads.append(list(range(64)))
for s in (-1,1):
    def ring(r,y):
        return [Vector((s*53 + r*cos(i*tau/96),y,1421.7+r*sin(i*tau/96)))*.001 for i in range(96)]
    shell=h.ring(ring(35,-110))
    skull=h.ring(ring(35,20))
    h.bridge(skull,shell)
    h.quads.append(list(reversed(skull)))
    opening=h.ring(ring(13,-110),'Aperture')
    lid=h.ring(ring(13,-75-sqrt(20.14**2-13**2)),'Lid margin')
    h.group.setdefault("Socket lining",[]).extend(lid)
    cup=h.ring(ring(24,-91),'Socket lining')
    back=h.ring(ring(24,-30),'Socket lining')
    h.bridge(shell,opening)
    h.bridge(opening,lid)
    h.bridge(lid,cup)
    h.bridge(cup,back)
    h.quads.append(back)
    last=None
    for j in range(1,48):
        layer=e.ring(ring(20*sin(j*pi/48), -75-20*cos(j*pi/48)))
        if last:
            e.bridge(last,layer)
        else:
            e.quads.append(list(reversed(layer)))
        last=layer
    e.quads.append(last)
body=b.object('Body')
head=h.object('Head')
eye=e.object('Eyeball')
good=verify_fit(body,head,eye)
assert good['protruding_vertices']==0 and good['lid_gap_max_mm']<.22
head.data.vertices[15].co.y+=.0001
assert verify_fit(body,head,eye,False)['neck_gap_m']>.00009
head.data.vertices[15].co=rim[15]
head.data.vertices[90].co.x+=.0004
assert verify_fit(body,head,eye,False)['support_template_error_m']>.00039
head.data.vertices[90].co=get_neck_support_ring(.008)[26]
head.data.vertices[90].co.z-=.021
head.data.update()
assert verify_fit(body,head,eye,False)['body_head_intersections']
head.data.vertices[90].co=get_neck_support_ring(.008)[26]
eye.location.x=.001
assert verify_fit(body,head,eye,False)['failures']
eye.location.x=0.
for v in eye.data.vertices:
    v.co.y+=.001
assert verify_fit(body,head,eye,False)['lid_gap_max_mm']>.4
for v in eye.data.vertices:
    v.co.y-=.024
bad=verify_fit(body,head,eye,False)
assert bad['head_eye_intersections'] and bad['protruding_vertices']
print('Synthetic fit and negative cases pass')
