import sys, bpy, bmesh, math
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import body_builder as build
from shared_spec import *
bpy.ops.wm.read_factory_settings(use_empty=True)
o=build.build_body()
for ob in [bpy.data.objects["Body.ControlCage"],o]:
    print(ob,mesh_topology_stats(ob))
    print('intersections',self_intersections(ob)[:15])
    def show(f):
        p=ob.data.polygons[f]
        return f, np.round(np.array([ob.data.vertices[j].co[:] for j in p.vertices])*1000,1)
    for i in folded_quad_indices(ob)[:10]:
        print('fold',show(i))
    for a,b in self_intersections(ob)[:3]:
        print(show(a),show(b))
m=o.data
p=np.array([v.co[:] for v in m.vertices])*1000
q=p[[list(f.vertices) for f in m.polygons]]
e=np.roll(q,-1,axis=1)-q
l=np.linalg.norm(e,axis=2)
ar=l.max(1)/l.min(1)
for i in np.argsort(-ar)[:24:2]:
    print('aspect',i,round(ar[i],2),q[i].mean(0).round(1),l[i].round(1))
for name in o.vertex_groups:
    print(name.name, np.array([p[v.index] for v in m.vertices if name.weight(v.index)>0] if False else [p[v.index] for v in m.vertices if any(g.group==name.index for g in v.groups)]).max(0))
a,b=p[[list(e.vertices) for e in m.edges]].transpose(1,0,2)
def sect(z):
    pick=(a[:,2]>=z) != (b[:,2]>=z)
    s,t=a[pick],b[pick]
    return s+(t-s)*((z-s[:,2])/(t-s)[:,2])[:,None]
for z in [1280,1270,1260,1250,1240,1235,1225,1210,1195,1180,1160,1140,1120,1100,1092,1080,1060,1046,1030,1000,985,965,925,901,880,860,840,835,820,800,780,769,758,745,730,715,700,690,686,680,670,650,620,600,560,525,500,475,465,445,400,375,345,300,255,200,165,145,130,115]:
    s=sect(z)
    s=s[(s[:,0]>=-.01)&(s[:,0]< (139 if 1000<=z<=1100 else 206))]
    print(z, np.array([s[:,0].min(),s[:,0].max(),s[:,1].min(),s[:,1].max(),s[s[:,1].argmin(),0],s[s[:,1].argmax(),0]]).round(2))
print('foot',p[p[:,2]<110].min(0),p[p[:,2]<110].max(0))
print('hand',p[p[:,0]>320].min(0),p[p[:,0]>320].max(0))
np.savez(str(Path(__file__).parent/'mesh.npz'),p=p,q=q,faces=np.array([list(f.vertices) for f in m.polygons]))
if 'preview' in sys.argv:
    exec(open(str(Path(__file__).parent/'render.py')).read())
from test_body_headless import verify
print("midline",p[(p[:,0]==0)&(p[:,2]<745)].round(1))
verify(o)
