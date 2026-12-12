# All-5-Fingers Natural Feminine Fingernail Builder & Sculptor for hipoly_girl ("Cube")
# Builds 100% Pure-Quad anatomical fingernails on Thumb, Middle, Ring, and Pinky to match the refined Index nail.
# - Total mesh: 2792 -> 2896 vertices, 2730 -> 2834 faces (100% Pure Quads, zero non-manifold hand edges).
# - Creates hidden backup object "Cube_before_all5_nails" inside the scene before editing.

import bpy
import bmesh
import math
from mathutils import Vector, Matrix

OBJ_NAME = "Cube"
BACKUP_NAME = "Cube_before_all5_nails"
EXPECTED_VERTS_BEFORE = 2792

# Canonical ring topology of the 4 unedited fingers in hipoly_girl.blend (2792-vert state)
FINGER_TOPO = {
    "middle": {
        "tip_idx": 2430,
        "dorsal_k": 2,
        "ring0": [1420, 369, 1417, 370, 1418, 371, 1419, 372],
        "ring1": [2434, 1458, 2431, 1421, 2432, 1423, 2433, 1424],
        "ring2": [1461, 390, 1464, 389, 1463, 391, 1462, 392],
    },
    "ring": {
        "tip_idx": 2435,
        "dorsal_k": 2,
        "ring0": [1428, 373, 1425, 374, 1426, 375, 1427, 376],
        "ring1": [2439, 1466, 2436, 1429, 2437, 1431, 2438, 1432],
        "ring2": [1469, 394, 1472, 393, 1471, 395, 1470, 396],
    },
    "pinky": {
        "tip_idx": 2440,
        "dorsal_k": 2,
        "ring0": [1436, 377, 1433, 378, 1434, 379, 1435, 380],
        "ring1": [2444, 1474, 2441, 1437, 2442, 1439, 2443, 1440],
        "ring2": [1477, 398, 1480, 397, 1479, 399, 1478, 400],
    },
    "thumb": {
        "tip_idx": 2445,
        "dorsal_k": 4,
        "ring0": [1442, 383, 1444, 384, 1443, 381, 1441, 382],
        "ring1": [2413, 1445, 2446, 1447, 2447, 1448, 2448, 1482],
        "ring2": [1488, 401, 1487, 403, 1486, 404, 1485, 402],
    },
}


def measure_eval_distal_length(eval_me, c1, v_axis, radius_filter):
    max_v = 0.0
    for ev in eval_me.vertices:
        d = ev.co - c1
        proj_v = d.dot(v_axis)
        if proj_v > 0:
            perp = (d - proj_v * v_axis).length
            if perp < radius_filter and proj_v > max_v:
                max_v = proj_v
    return max_v


def build_all_nails():
    ob = bpy.data.objects.get(OBJ_NAME)
    if ob is None or ob.type != "MESH":
        raise RuntimeError(f'Mesh object "{OBJ_NAME}" not found.')

    bpy.context.view_layer.objects.active = ob
    was_edit = (ob.mode == "EDIT")
    if was_edit:
        bpy.ops.object.mode_set(mode="OBJECT")

    try:
        me = ob.data
        if len(me.vertices) != EXPECTED_VERTS_BEFORE:
            raise RuntimeError(
                f"Expected {EXPECTED_VERTS_BEFORE} vertices, found {len(me.vertices)}. Aborting safely."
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

        depsgraph = bpy.context.evaluated_depsgraph_get()
        eval_ob = ob.evaluated_get(depsgraph)
        eval_me = eval_ob.to_mesh()

        pre_info = {}
        for label, ft in FINGER_TOPO.items():
            dk = ft["dorsal_k"]
            slots = [(dk - s) % 8 for s in range(8)]
            R0_ids = [ft["ring0"][k] for k in slots]
            R1_ids = [ft["ring1"][k] for k in slots]
            R2_ids = [ft["ring2"][k] for k in slots]

            c2 = sum((me.vertices[i].co for i in R2_ids), Vector((0, 0, 0))) / 8.0
            c1 = sum((me.vertices[i].co for i in R1_ids), Vector((0, 0, 0))) / 8.0
            c0 = sum((me.vertices[i].co for i in R0_ids), Vector((0, 0, 0))) / 8.0

            v_axis = ((c1 - c2).normalized() * 0.55 + (c0 - c1).normalized() * 0.45).normalized()
            dorsal_raw = (
                (me.vertices[R2_ids[0]].co - me.vertices[R2_ids[4]].co)
                + (me.vertices[R1_ids[0]].co - me.vertices[R1_ids[4]].co)
            )
            if label == "thumb":
                rot_roll = Matrix.Rotation(math.radians(-8.0), 3, v_axis)
                dorsal_raw = rot_roll @ dorsal_raw

            w_axis = (dorsal_raw - dorsal_raw.dot(v_axis) * v_axis).normalized()
            u_axis = w_axis.cross(v_axis).normalized()

            if (me.vertices[R1_ids[2]].co - c1).dot(u_axis) < 0:
                slots = [(dk + s) % 8 for s in range(8)]
                R0_ids = [ft["ring0"][k] for k in slots]
                R1_ids = [ft["ring1"][k] for k in slots]

            eval_len = measure_eval_distal_length(
                eval_me, c1, v_axis, 0.085 if label == "thumb" else 0.065
            )
            ru1 = 0.5 * (
                (me.vertices[R1_ids[2]].co - c1).dot(u_axis)
                - (me.vertices[R1_ids[6]].co - c1).dot(u_axis)
            )
            rw1_top = (me.vertices[R1_ids[0]].co - c1).dot(w_axis)
            rw1_bot = -(me.vertices[R1_ids[4]].co - c1).dot(w_axis)

            pre_info[label] = {
                "tip_idx": ft["tip_idx"],
                "R0_ids": R0_ids,
                "R1_ids": R1_ids,
                "c1": c1,
                "u_axis": u_axis,
                "v_axis": v_axis,
                "w_axis": w_axis,
                "eval_len": eval_len,
                "ru1": ru1,
                "rw1_top": rw1_top,
                "rw1_bot": rw1_bot,
            }

        eval_ob.to_mesh_clear()

        configs = {
            "middle": {
                "L_tip":      pre_info["middle"]["eval_len"] * 1.075,
                "U_nail":     0.0256,
                "V_cuticle":  0.0915,
                "V_nail_tip": pre_info["middle"]["eval_len"] * 1.075 * 0.928,
                "thickness":  0.00160,
                "c_arch":     0.0094,
                "taper_prox": 0.840,
                "taper_dist": 0.742,
                "rw_eff":     0.0448,
                "r1_dorsal_scale": 1.00,
            },
            "ring": {
                "L_tip":      pre_info["ring"]["eval_len"] * 1.072,
                "U_nail":     0.0240,
                "V_cuticle":  0.0865,
                "V_nail_tip": pre_info["ring"]["eval_len"] * 1.072 * 0.928,
                "thickness":  0.00155,
                "c_arch":     0.0090,
                "taper_prox": 0.840,
                "taper_dist": 0.740,
                "rw_eff":     0.0432,
                "r1_dorsal_scale": 1.00,
            },
            "pinky": {
                "L_tip":      pre_info["pinky"]["eval_len"] * 1.080,
                "U_nail":     0.0194,
                "V_cuticle":  0.0500,
                "V_nail_tip": pre_info["pinky"]["eval_len"] * 1.080 * 0.928,
                "thickness":  0.00135,
                "c_arch":     0.0074,
                "taper_prox": 0.835,
                "taper_dist": 0.735,
                "rw_eff":     0.0350,
                "r1_dorsal_scale": 1.00,
            },
            "thumb": {
                "L_tip":      pre_info["thumb"]["eval_len"] * 1.088,
                "U_nail":     0.0298,
                "V_cuticle":  0.0355,
                "V_nail_tip": pre_info["thumb"]["eval_len"] * 1.088 * 0.926,
                "thickness":  0.00175,
                "c_arch":     0.0100,
                "taper_prox": 0.865,
                "taper_dist": 0.770,
                "rw_eff":     0.0545,
                "r1_dorsal_scale": 0.95,
            },
        }

        bm = bmesh.new()
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        orig_bmv = {v.index: v for v in bm.verts}

        for label in ["middle", "ring", "pinky", "thumb"]:
            info = pre_info[label]
            cfg = configs[label]
            c1, u_axis, v_axis, w_axis = info["c1"], info["u_axis"], info["v_axis"], info["w_axis"]
            ru1, rw1_top, rw1_bot = info["ru1"], info["rw1_top"], info["rw1_bot"]

            def P(u, v, w):
                return c1 + u_axis * u + v_axis * v + w_axis * w

            R1_verts = [orig_bmv[i] for i in info["R1_ids"]]
            R0_verts = [orig_bmv[i] for i in info["R0_ids"]]
            TIP      = orig_bmv[info["tip_idx"]]

            distal_set = set(R1_verts) | set(R0_verts) | {TIP}
            faces_to_del = [f for f in bm.faces if all(v in distal_set for v in f.verts)]
            if len(faces_to_del) != 12:
                raise RuntimeError(f"{label}: expected 12 distal faces, got {len(faces_to_del)}")
            bmesh.ops.delete(bm, geom=faces_to_del, context='FACES_ONLY')

            R1_D, R1_DR, R1_SR, R1_VR, R1_VM, R1_VL, R1_SL, R1_DL = R1_verts
            R0_D, R0_DR, R0_SR, R0_VR, R0_VM, R0_VL, R0_SL, R0_DL = R0_verts

            M_D, M_DR, M_SR, M_VR, M_VM, M_VL, M_SL, M_DL = [bm.verts.new(c1) for _ in range(8)]
            FOLD_R, FOLD_L, HYPO_SKIN                     = [bm.verts.new(c1) for _ in range(3)]
            GRV_PM, GRV_PR, GRV_PL                        = [bm.verts.new(c1) for _ in range(3)]
            TOP_PM, TOP_PR, TOP_PL                        = [bm.verts.new(c1) for _ in range(3)]
            TOP_MM, TOP_MR, TOP_ML                        = [bm.verts.new(c1) for _ in range(3)]
            TOP_DM, TOP_DR, TOP_DL                        = [bm.verts.new(c1) for _ in range(3)]
            BOT_DM, BOT_DR, BOT_DL                        = [bm.verts.new(c1) for _ in range(3)]

            L          = cfg["L_tip"]
            Un         = cfg["U_nail"]
            Vc         = cfg["V_cuticle"]
            Vn         = cfg["V_nail_tip"]
            th         = cfg["thickness"]
            arch       = cfg["c_arch"]
            taper_prox = cfg["taper_prox"]
            taper_dist = cfg["taper_dist"]
            rw_eff     = cfg["rw_eff"]
            r1_ds      = cfg["r1_dorsal_scale"]

            Vm        = Vc + 0.59 * (Vn - Vc)
            Vh        = Vc + 0.81 * (Vn - Vc)
            Vd_corner = Vn - 0.150 * (Vn - Vc)
            Vp_corner = Vc + 0.132 * (Vn - Vc)

            w_cut_ridge = rw_eff * 0.865
            w_groove_pm = w_cut_ridge - 0.0052 * (rw_eff / 0.0430)
            w_top_pm    = w_groove_pm + th * 0.95
            w_top_mm    = rw_eff * 0.749
            w_top_dm    = rw_eff * 0.544

            r1_sym = [
                ( 0.0,         0.003,  rw1_top * r1_ds),
                ( 0.71 * ru1,  0.003,  0.72 * rw1_top * r1_ds),
                ( 1.00 * ru1,  0.001,  0.02 * rw1_top),
                ( 0.75 * ru1, -0.003, -0.75 * rw1_bot),
                ( 0.0,        -0.003, -rw1_bot),
                (-0.75 * ru1, -0.003, -0.75 * rw1_bot),
                (-1.00 * ru1,  0.001,  0.02 * rw1_top),
                (-0.71 * ru1,  0.003,  0.72 * rw1_top * r1_ds),
            ]
            for bmv, (su, sv, sw) in zip(R1_verts, r1_sym):
                bmv.co = bmv.co.lerp(P(su, sv, sw), 0.52)

            v_cut_ridge = Vc - 0.0082 * (Un / 0.0248)
            u_cut_fold  = Un * 1.018
            v_cut_fold  = Vp_corner - 0.0058 * (Un / 0.0248)
            w_cut_fold  = w_cut_ridge - arch * 0.70

            M_D.co  = P( 0.0,        v_cut_ridge, w_cut_ridge)
            M_DR.co = P( u_cut_fold, v_cut_fold,  w_cut_fold)
            M_DL.co = P(-u_cut_fold, v_cut_fold,  w_cut_fold)

            v_mid_ring = Vc * 0.70
            rw_bot_mid = 0.5 * (rw1_bot + rw_eff)
            M_SR.co = P( 0.93 * ru1, v_mid_ring,        0.035 * rw_eff)
            M_SL.co = P(-0.93 * ru1, v_mid_ring,        0.035 * rw_eff)
            M_VR.co = P( 0.67 * ru1, v_mid_ring * 0.90, -0.71 * rw_bot_mid)
            M_VM.co = P( 0.0,        v_mid_ring * 0.93, -0.95 * rw_bot_mid)
            M_VL.co = P(-0.67 * ru1, v_mid_ring * 0.90, -0.71 * rw_bot_mid)

            u_lat_fold = Un * 1.315
            w_lat_fold = (w_top_mm - arch) + 0.0013 * (Un / 0.0248)
            FOLD_R.co    = P( u_lat_fold, Vm - 0.0020, w_lat_fold)
            FOLD_L.co    = P(-u_lat_fold, Vm - 0.0020, w_lat_fold)
            HYPO_SKIN.co = P( 0.0,        Vn - 0.0025, w_top_dm - th - 0.0052 * (rw_eff / 0.0430))

            R0_SR.co = P( u_lat_fold,  Vm + 0.0045,  0.065 * rw_eff)
            R0_SL.co = P(-u_lat_fold,  Vm + 0.0045,  0.065 * rw_eff)
            R0_VR.co = P( 0.53 * ru1,  Vm - 0.0045, -0.59 * rw_eff)
            R0_VM.co = P( 0.0,         Vm + 0.0045, -0.73 * rw_eff)
            R0_VL.co = P(-0.53 * ru1,  Vm - 0.0045, -0.59 * rw_eff)
            TIP.co   = P( 0.0,         L,            0.093 * rw_eff)

            GRV_PM.co = P( 0.0,                     Vc - 0.0026,        w_groove_pm)
            GRV_PR.co = P( Un * (taper_prox - 0.01), Vp_corner - 0.0015, w_top_pm - arch * 0.66 - th)
            GRV_PL.co = P(-Un * (taper_prox - 0.01), Vp_corner - 0.0015, w_top_pm - arch * 0.66 - th)

            R0_DR.co  = P( Un * 0.976, Vm, w_top_mm - arch - th * 1.06)
            R0_DL.co  = P(-Un * 0.976, Vm, w_top_mm - arch - th * 1.06)
            R0_D.co   = P( 0.0,        Vh, w_top_dm - th - 0.0018 * (rw_eff / 0.0430))

            TOP_PM.co = P( 0.0,             Vc,        w_top_pm)
            TOP_PR.co = P( Un * taper_prox, Vp_corner, w_top_pm - arch * 0.66)
            TOP_PL.co = P(-Un * taper_prox, Vp_corner, w_top_pm - arch * 0.66)

            TOP_MM.co = P( 0.0,  Vm - 0.0025, w_top_mm)
            TOP_MR.co = P( Un,   Vm,          w_top_mm - arch)
            TOP_ML.co = P(-Un,   Vm,          w_top_mm - arch)

            w_corner_top = w_top_dm - arch * 0.60
            TOP_DM.co = P( 0.0,             Vn,        w_top_dm)
            TOP_DR.co = P( Un * taper_dist, Vd_corner, w_corner_top)
            TOP_DL.co = P(-Un * taper_dist, Vd_corner, w_corner_top)

            BOT_DM.co = P( 0.0,                      Vn - 0.0008,        w_top_dm - th)
            BOT_DR.co = P( Un * (taper_dist - 0.02), Vd_corner - 0.0007, w_corner_top - th * 0.94)
            BOT_DL.co = P(-Un * (taper_dist - 0.02), Vd_corner - 0.0007, w_corner_top - th * 0.94)

            quad_specs = [
                (R1_D,  R1_DR, M_DR, M_D),
                (R1_DR, R1_SR, M_SR, M_DR),
                (R1_SR, R1_VR, M_VR, M_SR),
                (R1_VR, R1_VM, M_VM, M_VR),
                (R1_VM, R1_VL, M_VL, M_VM),
                (R1_VL, R1_SL, M_SL, M_VL),
                (R1_SL, R1_DL, M_DL, M_SL),
                (R1_DL, R1_D,  M_D,  M_DL),

                (M_DR, M_SR, R0_SR, FOLD_R),
                (M_SR, M_VR, R0_VR, R0_SR),
                (M_VR, M_VM, R0_VM, R0_VR),
                (M_VM, M_VL, R0_VL, R0_VM),
                (M_VL, M_SL, R0_SL, R0_VL),
                (M_SL, M_DL, FOLD_L, R0_SL),

                (TIP, HYPO_SKIN, FOLD_R, R0_SR),
                (TIP, R0_SR,     R0_VR,  R0_VM),
                (TIP, R0_VM,     R0_VL,  R0_SL),
                (TIP, R0_SL,     FOLD_L, HYPO_SKIN),

                (M_D,       M_DR,      GRV_PR, GRV_PM),
                (M_DR,      FOLD_R,    R0_DR,  GRV_PR),
                (FOLD_R,    HYPO_SKIN, R0_D,   R0_DR),
                (HYPO_SKIN, FOLD_L,    R0_DL,  R0_D),
                (FOLD_L,    M_DL,      GRV_PL, R0_DL),
                (M_DL,      M_D,       GRV_PM, GRV_PL),

                (GRV_PM, GRV_PR, TOP_PR, TOP_PM),
                (GRV_PR, R0_DR,  TOP_MR, TOP_PR),
                (R0_DL,  GRV_PL, TOP_PL, TOP_ML),
                (GRV_PL, GRV_PM, TOP_PM, TOP_PL),

                (R0_D,   R0_DR,  BOT_DR, BOT_DM),
                (R0_DL,  R0_D,   BOT_DM, BOT_DL),
                (R0_DR,  TOP_MR, TOP_DR, BOT_DR),
                (BOT_DM, BOT_DR, TOP_DR, TOP_DM),
                (BOT_DL, BOT_DM, TOP_DM, TOP_DL),
                (TOP_ML, R0_DL,  BOT_DL, TOP_DL),

                (TOP_PM, TOP_PR, TOP_MR, TOP_MM),
                (TOP_PL, TOP_PM, TOP_MM, TOP_ML),
                (TOP_MM, TOP_MR, TOP_DR, TOP_DM),
                (TOP_ML, TOP_MM, TOP_DM, TOP_DL),
            ]

            for qs in quad_specs:
                nf = bm.faces.new(qs)
                nf.smooth = True

            for e in [ed for ed in bm.edges if len(ed.link_faces) == 0]:
                bm.edges.remove(e)

        for f in bm.faces:
            f.smooth = True
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

        non_quads = [f.index for f in bm.faces if len(f.verts) != 4]
        hand_nm = [e.index for e in bm.edges if not e.is_manifold and any(v.co.x > 1.2 for v in e.verts)]
        wires = [e.index for e in bm.edges if len(e.link_faces) == 0]
        if non_quads or hand_nm or wires:
            raise RuntimeError(f"Integrity check failed: non_quads={len(non_quads)}, hand_nm={len(hand_nm)}, wires={len(wires)}")

        bm.to_mesh(me)
        bm.free()
        me.update()
        print(f"All 5 fingernails ready! verts={len(me.vertices)}, quads={len(me.polygons)}")
    finally:
        if was_edit:
            bpy.ops.object.mode_set(mode="EDIT")


if __name__ == "__main__":
    build_all_nails()
