scene = bpy.context.scene
scene.render.engine='BLENDER_WORKBENCH'
scene.render.film_transparent=False
scene.world = scene.world or bpy.data.worlds.new("Studio")
scene.world.color=(.09,.10,.115)
scene.display.render_aa='8'
sh = scene.display.shading
sh.light='STUDIO'
sh.studio_light='paint.sl'
sh.color_type='SINGLE'
sh.single_color=(.75,.645,.535)
sh.show_cavity=True
sh.cavity_type='BOTH'
sh.curvature_ridge_factor=.42
sh.curvature_valley_factor=.6
sh.cavity_ridge_factor=.65
sh.cavity_valley_factor=1.1
sh.show_specular_highlight=False
sh.show_object_outline=False
cam = bpy.data.objects.new('Review',bpy.data.cameras.new('Review'))
scene.collection.objects.link(cam)
scene.camera=cam
cam.data.type='ORTHO'
scene.render.resolution_percentage=100
def view(name,dir,h=1.36,target=(0,0,.65),w=900,r=1280):
    cam.location=Vector(target)+Vector(dir).normalized()*3
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=h
    scene.render.resolution_x=w
    scene.render.resolution_y=r
    scene.render.filepath=str(Path(__file__).resolve().parent/(name+'.png'))
    bpy.ops.render.render(write_still=True)
view('front',(0,-1,0))
view('back',(0,1,0))
view('side',(1,0,0),w=430)
view('turn',(1,-1,.15),.74,(0,0,.965),850,1024)
view('hip',(0.55,1,-.22),.58,(0,0,.78),1000,900)
view('low',(.25,1,-1),.58,(0,0,.75),1000,1000)
