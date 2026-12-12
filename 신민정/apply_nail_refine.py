# Natural Feminine Fingernail Refinement for hipoly_girl (object "Cube", 2792 verts, 100% Pure Quads)
# Run in Blender: Scripting tab > Open > apply_nail_refine.py > Run Script (Alt+P)
# - Preserves 100% Pure Quads (2730 quads) and exact vertex count (2792 verts).
# - Creates a hidden in-scene backup object "Cube_before_nail_refine" before modifying vertices.
# - Does NOT overwrite the .blend file on disk (save manually with Ctrl+S after reviewing).

import bpy
from mathutils import Vector

OBJ_NAME = "Cube"
BACKUP_NAME = "Cube_before_nail_refine"
EXPECTED_VERTS = 2792

# Target world coordinates for the 38 index-fingernail & distal-phalanx vertices (+X hand; -X updates via Mirror)
NAIL_REFINED_COORDS = {
    365:  (1.833156, -0.050801, -3.247089),
    366:  (1.823838, -0.097354, -3.237680),
    367:  (1.781558, -0.092139, -3.257348),
    368:  (1.790606, -0.046932, -3.266485),
    1409: (1.834693, -0.078084, -3.256069),
    1410: (1.808436, -0.105300, -3.249038),
    1411: (1.785102, -0.071481, -3.272512),
    1412: (1.820988, -0.042588, -3.261714),
    1413: (1.770937, -0.070748, -3.122426),
    1415: (1.711537, -0.066141, -3.146627),
    1416: (1.726325, -0.002237, -3.161993),
    1450: (1.784229, -0.011286, -3.136045),
    2425: (1.833011, -0.083799, -3.286011),
    2426: (1.788063, -0.042114, -3.124285),
    2427: (1.740765, -0.080387, -3.133125),
    2428: (1.710054, -0.033597, -3.159402),
    2429: (1.760079,  0.003954, -3.152974),
    2766: (1.812639, -0.085246, -3.207380),
    2767: (1.743801, -0.079395, -3.199280),
    2768: (1.755509, -0.022201, -3.211288),
    2769: (1.788629, -0.015610, -3.204521),
    2770: (1.741148, -0.050484, -3.212157),
    2771: (1.772532, -0.094734, -3.188080),
    2772: (1.818982, -0.062026, -3.192183),
    2773: (1.820571, -0.045618, -3.215390),
    2774: (1.836570, -0.080604, -3.266681),
    2775: (1.836430, -0.042409, -3.245535),
    2776: (1.823878, -0.105121, -3.232860),
    2777: (1.823501, -0.040350, -3.210087),
    2778: (1.813798, -0.088827, -3.200289),
    2779: (1.817152, -0.063158, -3.199593),
    2780: (1.819660, -0.063952, -3.201038),
    2781: (1.836827, -0.074208, -3.234779),
    2782: (1.834739, -0.050346, -3.246357),
    2783: (1.825190, -0.098053, -3.236714),
    2784: (1.822691, -0.045936, -3.215896),
    2785: (1.814682, -0.085949, -3.207808),
    2786: (1.841939, -0.081434, -3.265468),
    2787: (1.835785, -0.061076, -3.262917),
    2788: (1.828892, -0.095510, -3.255957),
    2789: (1.843693, -0.081760, -3.265344),
    2790: (1.837502, -0.060888, -3.262856),
    2791: (1.830418, -0.096284, -3.255701),
}


def main():
    ob = bpy.data.objects.get(OBJ_NAME)
    if ob is None or ob.type != "MESH":
        raise RuntimeError(f'Mesh object "{OBJ_NAME}" not found in scene.')

    bpy.context.view_layer.objects.active = ob
    was_edit = (ob.mode == "EDIT")
    if was_edit:
        bpy.ops.object.mode_set(mode="OBJECT")

    try:
        me = ob.data
        if len(me.vertices) != EXPECTED_VERTS:
            raise RuntimeError(
                f"Vertex count is {len(me.vertices)}, expected {EXPECTED_VERTS}. "
                "Mesh topology changed — aborting safely without modifying anything."
            )

        # Create hidden backup object inside the scene before editing
        if BACKUP_NAME not in bpy.data.objects:
            bk = ob.copy()
            bk.data = me.copy()
            bk.name = BACKUP_NAME
            for col in ob.users_collection:
                col.objects.link(bk)
            bk.hide_viewport = True
            bk.hide_render = True
            print(f'Created hidden backup object: "{BACKUP_NAME}"')

        for v_idx, target_co in NAIL_REFINED_COORDS.items():
            me.vertices[v_idx].co = Vector(target_co)

        me.update()
        print(f"Fingernail refinement applied cleanly ({len(NAIL_REFINED_COORDS)} vertices updated, 100% pure quads).")
    finally:
        if was_edit:
            bpy.ops.object.mode_set(mode="EDIT")


if __name__ == "__main__":
    main()
