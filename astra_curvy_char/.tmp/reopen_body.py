import bpy, sys, math
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from test_body_headless import verify
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath=str(root/'Astra_Body_Phase1.blend'))
o=bpy.data.objects['Body']
verify(o)
assert bpy.data.objects['Body.ControlCage'].hide_viewport
assert len(bpy.data.objects)==2
print('Verified a fresh load of the published scene')
def wire(obj):
    md=bpy.data.curves.new('Review lines','CURVE')
    md.dimensions='3D'
    md.bevel_resolution=0
    md.bevel_depth=.00027
    md.resolution_u=1
    v=obj.data.vertices
    for e in obj.data.edges:
        a,b=e.vertices
        spline=md.splines.new('POLY')
        spline.points.add(1)
        spline.points[0].co=(*v[a].co,1.)
        spline.points[1].co=(*v[b].co,1.)
    return bpy.data.objects.new('Quad flow',md)
scene=bpy.context.scene
lines=wire(o)
scene.collection.objects.link(lines)
scene.render.engine='BLENDER_WORKBENCH'
scene.world=bpy.data.worlds.new("Background")
scene.world.color=(.045,.055,.075)
scene.display.render_aa='8'
sh=scene.display.shading
sh.light='STUDIO'
sh.studio_light='paint.sl'
sh.color_type='OBJECT'
sh.show_specular_highlight=False
o.color=(.68,.80,.88,1)
lines.color=(.004,.011,.018,1)
for obj in (o,lines):
    for x,angle in [(0,math.pi/2),(.72,math.pi)]:
        dupe=obj.copy()
        scene.collection.objects.link(dupe)
        dupe.location.x=x
        dupe.rotation_euler.z=angle
    obj.location.x=-.72
cam = bpy.data.objects.new('Review',bpy.data.cameras.new('Review'))
scene.collection.objects.link(cam)
scene.camera=cam
cam.location=(0,-3,.655)
cam.rotation_euler=(math.pi/2,0,0)
cam.data.type='ORTHO'
cam.data.ortho_scale=2.5
scene.render.resolution_percentage=100
scene.render.resolution_x=4000
scene.render.resolution_y=2280
scene.render.filepath=str(root/'renders'/'Body_Quad_Flow.png')
bpy.ops.render.render(write_still=True)
