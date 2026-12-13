"""Optional non-overwriting delivery of the verified phase 1 scene."""
import math
from pathlib import Path
import bpy
from mathutils import Vector, Quaternion

ROOT = Path(__file__).resolve().parent


def prepare_view(body):
    scene = bpy.context.scene
    scene.unit_settings.system='METRIC'
    scene.unit_settings.length_unit='METERS'
    bpy.context.view_layer.objects.active=body
    body.select_set(True)
    for screen in bpy.data.screens:
        if screen.name!='Layout':
            continue
        for area in screen.areas:
            if area.type!='VIEW_3D':
                continue
            space=area.spaces.active
            space.clip_start=.001
            space.overlay.show_overlays=False
            space.shading.type='SOLID'
            space.shading.light='STUDIO'
            space.shading.color_type='MATERIAL'
            space.shading.studio_light='paint.sl'
            space.shading.show_specular_highlight=False
            space.region_3d.view_perspective='ORTHO'
            space.region_3d.view_location=(0,0,.656)
            space.region_3d.view_distance=1.5
            space.region_3d.view_rotation=Quaternion((1,0,0),math.pi/2)


def orthos(body, path):
    scene = bpy.context.scene
    scene.render.engine='BLENDER_WORKBENCH'
    scene.world = bpy.data.worlds.new('Clay studio')
    scene.world.color=(.055,.064,.084)
    scene.display.render_aa='8'
    sh = scene.display.shading
    sh.light='STUDIO'
    sh.studio_light='paint.sl'
    sh.color_type='SINGLE'
    sh.single_color=(.80,.615,.50)
    sh.show_cavity=True
    sh.cavity_type='BOTH'
    sh.curvature_ridge_factor=.40
    sh.curvature_valley_factor=.75
    sh.cavity_ridge_factor=.55
    sh.cavity_valley_factor=1.3
    sh.show_specular_highlight=False
    sh.show_object_outline=False
    cam = bpy.data.objects.new('Orthographic',bpy.data.cameras.new('Review'))
    scene.collection.objects.link(cam)
    scene.camera=cam
    cam.location=(0,-4,.656)
    cam.rotation_euler=(math.pi/2,0,0)
    cam.data.type='ORTHO'
    cam.data.ortho_scale=2.55
    scene.render.resolution_x=3060
    scene.render.resolution_y=1740
    scene.render.resolution_percentage=100
    for x,angle in [(-.725,0),(0,math.pi/2),(.725,math.pi)]:
        copy=body.copy()
        scene.collection.objects.link(copy)
        copy.location.x=x
        copy.rotation_euler.z=angle
    body.hide_render=True
    scene.render.filepath=str(path)
    bpy.ops.render.render(write_still=True)


def save_new(body):
    """Called only by the optional export action in the background test."""
    assert bpy.app.background
    prepare_view(body)
    (ROOT/'renders').mkdir(exist_ok=True)
    for i in range(1,1000):
        suffix = '' if i==1 else '_v%03d'%i
        name = 'Astra_Body_Phase1'+suffix
        scene_file = ROOT/(name+'.blend')
        review_file = ROOT/'renders'/(name+'.png')
        if not scene_file.exists() and not review_file.exists():
            break
    else:
        raise FileExistsError('No free version available')
    bpy.ops.wm.save_as_mainfile(filepath=str(scene_file),compress=True,copy=True)
    # Review duplicates and camera live only in the throwaway process.
    orthos(body,review_file)
