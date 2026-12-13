from mathutils.bvhtree import BVHTree
from mathutils import Vector
def triangle(xyz):
    return BVHTree.FromPolygons(xyz,[(0,1,2)],all_triangles=True)
for length in [.0005,.002,.005,.02]:
    for scale in [1,1000]:
        d=scale*length
        x=.042*scale
        y=-.080*scale
        z=1.42*scale
        a=triangle([(x,y,z),(x+d,y,z),(x,y,z+d)])
        results=[]
        for offset in [.0003,.0001,.00001,.000001,.0000001,0,-.0000001,-.000001,-.00001,-.0001,-.0003]:
            b=triangle([(x+.25*d,y+offset*scale,z+.25*d),(x+.75*d,y+d,z+.25*d),(x+.25*d,y+d,z+.75*d)])
            results.append(int(len(a.overlap(b))>0))
        print(length,scale,results)
