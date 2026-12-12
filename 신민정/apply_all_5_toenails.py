# All-5-Toes Natural Feminine Squoval Toenail Builder & Sculptor for hipoly_girl ("Cube")
# Replaces the cramped 20 distal tip quads on each toe with 38 pure-quad anatomical Squoval toenails & soft berry toe pads.
# - Total mesh: 2896 -> 2986 vertices, 2834 -> 2924 faces (100% Pure Quads, zero non-manifold foot edges).
# - Creates hidden backup object "Cube_before_all5_toenails" inside the scene before editing.

import bpy
import bmesh
import math
from mathutils import Vector, Matrix

OBJ_NAME = "Cube"
BACKUP_NAME = "Cube_before_all5_toenails"
EXPECTED_VERTS_BEFORE = 2896

TOE_TOPO = {
    "toe1_big": {
        "tip_idx": 2637,
        "dorsal_k": 4,
        "roll_deg": 0.0,
        "rlim": 0.070,
        "ring0": [1941, 632, 1938, 631, 1939, 633, 1940, 634],
        "ring1": [2692, 1949, 2691, 1944, 2693, 1947, 2641, 1942],
        "ring2": [1951, 638, 1952, 637, 1950, 636, 1953, 635],
        "ring3": [2695, 1945, 2696, 1948, 2694, 1943, 2697, 1946],
    },
    "toe2_index": {
        "tip_idx": 2698,
        "dorsal_k": 2,
        "roll_deg": 2.5,
        "rlim": 0.055,
        "ring0": [1957, 640, 1954, 639, 1955, 641, 1956, 642],
        "ring1": [2676, 1958, 2701, 1965, 2699, 1960, 2700, 1963],
        "ring2": [1969, 643, 1966, 646, 1968, 645, 1967, 644],
        "ring3": [2705, 1962, 2702, 1961, 2704, 1964, 2703, 1959],
    },
    "toe3_mid": {
        "tip_idx": 2706,
        "dorsal_k": 4,
        "roll_deg": 4.5,
        "rlim": 0.052,
        "ring0": [1973, 648, 1970, 647, 1971, 649, 1972, 650],
        "ring1": [2686, 1974, 2709, 1981, 2707, 1976, 2708, 1979],
        "ring2": [1985, 651, 1982, 654, 1984, 653, 1983, 652],
        "ring3": [2713, 1978, 2710, 1977, 2712, 1980, 2711, 1975],
    },
    "toe4_ring": {
        "tip_idx": 2714,
        "dorsal_k": 2,
        "roll_deg": 7.5,
        "rlim": 0.048,
        "ring0": [1989, 656, 1986, 655, 1987, 657, 1988, 658],
        "ring1": [2671, 1990, 2717, 1997, 2715, 1992, 2716, 1995],
        "ring2": [2001, 659, 1998, 662, 2000, 661, 1999, 660],
        "ring3": [2721, 1994, 2718, 1993, 2720, 1996, 2719, 1991],
    },
    "toe5_pinky": {
        "tip_idx": 2722,
        "dorsal_k": 4,
        "roll_deg": 14.0,
        "rlim": 0.045,
        "ring0": [2004, 666, 2005, 664, 2002, 663, 2003, 665],
        "ring1": [2666, 2006, 2724, 2009, 2723, 2008, 2725, 2007],
        "ring2": [1892, 610, 1893, 607, 1890, 608, 1891, 609],
        "ring3": [2669, 1897, 2670, 1895, 2667, 1894, 2668, 1896],
    },
}


def measure_eval_toe_len(eval_me, origin_pt, v_axis, rad_lim):
    max_v = 0.0
    for ev in eval_me.vertices:
        d = ev.co - origin_pt
        pv = d.dot(v_axis)
        if pv > 0:
            perp = (d - pv * v_axis).length
            if perp < rad_lim and pv > max_v:
                max_v = pv
    return max_v


def build_all_toenails():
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

        pre_toes = {}
        for tname, tt in TOE_TOPO.items():
            dk = tt["dorsal_k"]
            roll_deg = tt["roll_deg"]
            slots = [(dk - s) % 8 for s in range(8)]
            R0_ids = [tt["ring0"][k] for k in slots]
            R1_ids = [tt["ring1"][k] for k in slots]
            R2_ids = [tt["ring2"][k] for k in slots]
            R3_ids = [tt["ring3"][k] for k in slots]

            c3 = sum((me.vertices[i].co for i in R3_ids), Vector((0, 0, 0))) / 8.0
            c2 = sum((me.vertices[i].co for i in R2_ids), Vector((0, 0, 0))) / 8.0
            c0 = sum((me.vertices[i].co for i in R0_ids), Vector((0, 0, 0))) / 8.0

            v_axis = ((c2 - c3).normalized() * 0.35 + (c0 - c2).normalized() * 0.65).normalized()
            dorsal_raw = (
                (me.vertices[R2_ids[0]].co - me.vertices[R2_ids[4]].co)
                + (me.vertices[R1_ids[0]].co - me.vertices[R1_ids[4]].co)
            )
            w_base = (dorsal_raw - dorsal_raw.dot(v_axis) * v_axis).normalized()
            if roll_deg != 0.0:
                rot_p = Matrix.Rotation(math.radians(roll_deg), 3, v_axis) @ w_base
                rot_n = Matrix.Rotation(math.radians(-roll_deg), 3, v_axis) @ w_base
                w_axis = (rot_p if rot_p.x > rot_n.x else rot_n).normalized()
            else:
                w_axis = w_base

            u_axis = w_axis.cross(v_axis).normalized()
            if (me.vertices[R2_ids[2]].co - c2).dot(u_axis) < 0:
                slots = [(dk + s) % 8 for s in range(8)]
                R0_ids = [tt["ring0"][k] for k in slots]
                R1_ids = [tt["ring1"][k] for k in slots]
                R2_ids = [tt["ring2"][k] for k in slots]
                R3_ids = [tt["ring3"][k] for k in slots]

            eval_len = measure_eval_toe_len(eval_me, c2, v_axis, tt["rlim"])
            ru2 = 0.5 * (
                (me.vertices[R2_ids[2]].co - c2).dot(u_axis)
                - (me.vertices[R2_ids[6]].co - c2).dot(u_axis)
            )
            rw2_top = (me.vertices[R2_ids[0]].co - c2).dot(w_axis)
            rw2_bot = -(me.vertices[R2_ids[4]].co - c2).dot(w_axis)

            pre_toes[tname] = {
                "tip_idx": tt["tip_idx"],
                "R0_ids": R0_ids,
                "R1_ids": R1_ids,
                "R2_ids": R2_ids,
                "R3_ids": R3_ids,
                "c2": c2,
                "u_axis": u_axis,
                "v_axis": v_axis,
                "w_axis": w_axis,
                "eval_len": eval_len,
                "ru2": ru2,
                "rw2_top": rw2_top,
                "rw2_bot": rw2_bot,
            }

        eval_ob.to_mesh_clear()

        el1 = pre_toes["toe1_big"]["eval_len"]
        el2 = pre_toes["toe2_index"]["eval_len"]
        el3 = pre_toes["toe3_mid"]["eval_len"]
        el4 = pre_toes["toe4_ring"]["eval_len"]
        el5 = pre_toes["toe5_pinky"]["eval_len"]

        toe_configs = {
            "toe1_big": {
                "v_origin_offset": -0.012,
                "L_tip":           el1 + 0.012 + 0.018,
                "U_nail":          0.0348,
                "V_cuticle":       0.0125,
                "V_nail_tip":      el1 + 0.012 + 0.0010,
                "thickness":       0.00165,
                "c_arch":          0.0072,
                "taper_prox":      0.865,
                "taper_dist":      0.835,
                "rw_top_eff":      0.0525,
                "pad_flare":       1.020,
                "r2_blend":        0.60,
            },
            "toe2_index": {
                "v_origin_offset": -0.005,
                "L_tip":           el2 + 0.005 + 0.0055,
                "U_nail":          0.0228,
                "V_cuticle":       0.0205,
                "V_nail_tip":      el2 + 0.005 - 0.0105,
                "thickness":       0.00140,
                "c_arch":          0.0056,
                "taper_prox":      0.860,
                "taper_dist":      0.830,
                "rw_top_eff":      0.0480,
                "pad_flare":       1.025,
                "r2_blend":        0.65,
            },
            "toe3_mid": {
                "v_origin_offset": -0.005,
                "L_tip":           el3 + 0.005 + 0.0055,
                "U_nail":          0.0206,
                "V_cuticle":       0.0185,
                "V_nail_tip":      el3 + 0.005 - 0.0095,
                "thickness":       0.00132,
                "c_arch":          0.0051,
                "taper_prox":      0.855,
                "taper_dist":      0.825,
                "rw_top_eff":      0.0450,
                "pad_flare":       1.025,
                "r2_blend":        0.65,
            },
            "toe4_ring": {
                "v_origin_offset": -0.009,
                "L_tip":           el4 + 0.009 + 0.0065,
                "U_nail":          0.0186,
                "V_cuticle":       0.0155,
                "V_nail_tip":      el4 + 0.009 - 0.0075,
                "thickness":       0.00125,
                "c_arch":          0.0046,
                "taper_prox":      0.850,
                "taper_dist":      0.820,
                "rw_top_eff":      0.0405,
                "pad_flare":       1.025,
                "r2_blend":        0.65,
            },
            "toe5_pinky": {
                "v_origin_offset": 0.012,
                "L_tip":           el5 - 0.012 + 0.0050,
                "U_nail":          0.0156,
                "V_cuticle":       0.0225,
                "V_nail_tip":      el5 - 0.012 - 0.0080,
                "thickness":       0.00115,
                "c_arch":          0.0040,
                "taper_prox":      0.840,
                "taper_dist":      0.805,
                "rw_top_eff":      0.0365,
                "pad_flare":       1.020,
                "r2_blend":        0.65,
            },
        }

        bm = bmesh.new()
        bm.from_mesh(me)
        bm.verts.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        orig_bmv = {v.index: v for v in bm.verts}

        for tname in ["toe1_big", "toe2_index", "toe3_mid", "toe4_ring", "toe5_pinky"]:
            info = pre_toes[tname]
            cfg = toe_configs[tname]
            c2, u_axis, v_axis, w_axis = info["c2"], info["u_axis"], info["v_axis"], info["w_axis"]
            ru2, rw2_top, rw2_bot = info["ru2"], info["rw2_top"], info["rw2_bot"]
            origin = c2 + v_axis * cfg["v_origin_offset"]

            def P(u, v, w):
                return origin + u_axis * u + v_axis * v + w_axis * w

            R3_verts = [orig_bmv[i] for i in info["R3_ids"]]
            R2_verts = [orig_bmv[i] for i in info["R2_ids"]]
            R1_verts = [orig_bmv[i] for i in info["R1_ids"]]
            R0_verts = [orig_bmv[i] for i in info["R0_ids"]]
            TIP      = orig_bmv[info["tip_idx"]]

            distal_set = set(R2_verts) | set(R1_verts) | set(R0_verts) | {TIP}
            faces_to_del = [f for f in bm.faces if all(v in distal_set for v in f.verts)]
            if len(faces_to_del) != 20:
                raise RuntimeError(f"{tname}: expected 20 distal faces, got {len(faces_to_del)}")
            bmesh.ops.delete(bm, geom=faces_to_del, context='FACES_ONLY')

            R_D, R_DR, R_SR, R_VR, R_VM, R_VL, R_SL, R_DL = R2_verts
            R0_D, R0_DR, R0_SR, R0_VR, R0_VM, R0_VL, R0_SL, R0_DL = R0_verts

            M_D, M_DR, M_SR, M_VR, M_VM, M_VL, M_SL, M_DL = [bm.verts.new(origin) for _ in range(8)]
            FOLD_R, FOLD_L, HYPO_SKIN                     = [bm.verts.new(origin) for _ in range(3)]
            GRV_PM, GRV_PR, GRV_PL                        = [bm.verts.new(origin) for _ in range(3)]
            TOP_PM, TOP_PR, TOP_PL                        = [bm.verts.new(origin) for _ in range(3)]
            TOP_MM, TOP_MR, TOP_ML                        = [bm.verts.new(origin) for _ in range(3)]
            TOP_DM, TOP_DR, TOP_DL                        = [bm.verts.new(origin) for _ in range(3)]
            BOT_DM, BOT_DR, BOT_DL                        = [bm.verts.new(origin) for _ in range(3)]

            L          = cfg["L_tip"]
            Un         = cfg["U_nail"]
            Vc         = cfg["V_cuticle"]
            Vn         = cfg["V_nail_tip"]
            th         = cfg["thickness"]
            arch       = cfg["c_arch"]
            taper_prox = cfg["taper_prox"]
            taper_dist = cfg["taper_dist"]
            rw_top_eff = cfg["rw_top_eff"]
            pad_flare  = cfg["pad_flare"]

            nail_len  = Vn - Vc
            Vm        = Vc + 0.58 * nail_len
            Vh        = Vc + 0.84 * nail_len
            Vd_corner = Vn - 0.105 * nail_len
            Vp_corner = Vc + 0.115 * nail_len
            scale_f   = 0.55 + 0.45 * (Un / 0.032)

            w_cut_ridge = rw_top_eff * 0.92
            w_groove_pm = w_cut_ridge - 0.0040 * scale_f
            w_top_pm    = w_groove_pm + th * 0.95
            w_top_mm    = w_top_pm - 0.0022 * (nail_len / 0.050)
            w_top_dm    = w_top_pm - 0.0115 * (nail_len / 0.050)

            r3_drop = (rw2_top - rw_top_eff) * 0.28
            if r3_drop > 0:
                R3_verts[0].co -= w_axis * r3_drop
                R3_verts[1].co -= w_axis * (r3_drop * 0.70)
                R3_verts[7].co -= w_axis * (r3_drop * 0.70)

            r2_target_top = 0.30 * rw2_top + 0.70 * rw_top_eff
            r2_sym = [
                ( 0.0,         0.0,  r2_target_top),
                ( 0.71 * ru2,  0.0,  0.72 * r2_target_top),
                ( 1.00 * ru2,  0.0,  0.00),
                ( 0.74 * ru2,  0.0, -0.75 * rw2_bot),
                ( 0.0,         0.0, -rw2_bot),
                (-0.74 * ru2,  0.0, -0.75 * rw2_bot),
                (-1.00 * ru2,  0.0,  0.00),
                (-0.71 * ru2,  0.0,  0.72 * r2_target_top),
            ]
            for bmv, (su, sv, sw) in zip(R2_verts, r2_sym):
                cur_rel = bmv.co - c2
                cur_u = cur_rel.dot(u_axis)
                cur_w = cur_rel.dot(w_axis)
                b = cfg["r2_blend"]
                bmv.co = P((1 - b) * cur_u + b * su, 0.0, (1 - b) * cur_w + b * sw)

            v_cut_ridge = Vc - 0.0070 * scale_f
            u_cut_fold  = Un * 1.03
            v_cut_fold  = Vp_corner - 0.0046 * scale_f
            w_cut_fold  = w_cut_ridge - arch * 0.70

            M_D.co  = P( 0.0,        v_cut_ridge, w_cut_ridge)
            M_DR.co = P( u_cut_fold, v_cut_fold,  w_cut_fold)
            M_DL.co = P(-u_cut_fold, v_cut_fold,  w_cut_fold)

            v_mid_ring = max(v_cut_ridge * 0.65, 0.005)
            ru_pad = max(ru2 * pad_flare, Un * 1.33)
            M_SR.co = P( 1.00 * ru_pad, v_mid_ring, -0.02 * rw_top_eff)
            M_SL.co = P(-1.00 * ru_pad, v_mid_ring, -0.02 * rw_top_eff)
            M_VR.co = P( 0.70 * ru_pad, v_mid_ring, -0.75 * rw2_bot)
            M_VM.co = P( 0.0,           v_mid_ring, -0.98 * rw2_bot)
            M_VL.co = P(-0.70 * ru_pad, v_mid_ring, -0.75 * rw2_bot)

            u_lat_fold = Un * 1.29
            w_lat_fold = (w_top_mm - arch) + 0.0014 * scale_f
            FOLD_R.co    = P( u_lat_fold, Vm - 0.0010, w_lat_fold)
            FOLD_L.co    = P(-u_lat_fold, Vm - 0.0010, w_lat_fold)
            HYPO_SKIN.co = P( 0.0,        Vn + 0.0022, w_top_dm - th - 0.0038 * scale_f)

            v_bulb_side = Vm + 0.55 * (L - Vm)
            R0_SR.co = P( ru_pad * 0.86, v_bulb_side,         0.02 * rw_top_eff)
            R0_SL.co = P(-ru_pad * 0.86, v_bulb_side,         0.02 * rw_top_eff)
            R0_VR.co = P( ru_pad * 0.54, v_bulb_side,        -0.66 * rw2_bot)
            R0_VM.co = P( 0.0,           v_bulb_side + 0.004, -0.82 * rw2_bot)
            R0_VL.co = P(-ru_pad * 0.54, v_bulb_side,        -0.66 * rw2_bot)
            TIP.co   = P( 0.0,           L,                   0.04 * rw_top_eff)

            GRV_PM.co = P( 0.0,                      Vc - 0.0022 * scale_f, w_groove_pm)
            GRV_PR.co = P( Un * (taper_prox - 0.01), Vp_corner - 0.0012,    w_top_pm - arch * 0.66 - th)
            GRV_PL.co = P(-Un * (taper_prox - 0.01), Vp_corner - 0.0012,    w_top_pm - arch * 0.66 - th)

            R0_DR.co  = P( Un * 0.975, Vm, w_top_mm - arch - th * 1.05)
            R0_DL.co  = P(-Un * 0.975, Vm, w_top_mm - arch - th * 1.05)
            R0_D.co   = P( 0.0,        Vh, w_top_dm - th - 0.0014 * scale_f)

            TOP_PM.co = P( 0.0,             Vc,        w_top_pm)
            TOP_PR.co = P( Un * taper_prox, Vp_corner, w_top_pm - arch * 0.66)
            TOP_PL.co = P(-Un * taper_prox, Vp_corner, w_top_pm - arch * 0.66)

            TOP_MM.co = P( 0.0,  Vm - 0.0015, w_top_mm)
            TOP_MR.co = P( Un,   Vm,          w_top_mm - arch)
            TOP_ML.co = P(-Un,   Vm,          w_top_mm - arch)

            w_corner_top = w_top_dm - arch * 0.62
            TOP_DM.co = P( 0.0,             Vn,        w_top_dm)
            TOP_DR.co = P( Un * taper_dist, Vd_corner, w_corner_top)
            TOP_DL.co = P(-Un * taper_dist, Vd_corner, w_corner_top)

            BOT_DM.co = P( 0.0,                       Vn - 0.0006,        w_top_dm - th)
            BOT_DR.co = P( Un * (taper_dist - 0.018), Vd_corner - 0.0005, w_corner_top - th * 0.94)
            BOT_DL.co = P(-Un * (taper_dist - 0.018), Vd_corner - 0.0005, w_corner_top - th * 0.94)

            quad_specs = [
                (R_D,  R_DR, M_DR, M_D),
                (R_DR, R_SR, M_SR, M_DR),
                (R_SR, R_VR, M_VR, M_SR),
                (R_VR, R_VM, M_VM, M_VR),
                (R_VM, R_VL, M_VL, M_VM),
                (R_VL, R_SL, M_SL, M_VL),
                (R_SL, R_DL, M_DL, M_SL),
                (R_DL, R_D,  M_D,  M_DL),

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
            for rv in R1_verts:
                if len(rv.link_faces) == 0:
                    bm.verts.remove(rv)

        for f in bm.faces:
            f.smooth = True
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

        non_quads = [f.index for f in bm.faces if len(f.verts) != 4]
        foot_nm = [e.index for e in bm.edges if not e.is_manifold and any(v.co.z < -7.5 for v in e.verts)]
        wires = [e.index for e in bm.edges if len(e.link_faces) == 0]
        loose = [v.index for v in bm.verts if len(v.link_faces) == 0]
        if non_quads or foot_nm or wires or loose:
            raise RuntimeError(
                f"Foot topology check failed: non_quads={len(non_quads)}, foot_nm={len(foot_nm)}, wires={len(wires)}, loose={len(loose)}"
            )

        bm.to_mesh(me)
        bm.free()
        me.update()
        print(f"All 5 toenails ready! verts={len(me.vertices)}, quads={len(me.polygons)}")
    finally:
        if was_edit:
            bpy.ops.object.mode_set(mode="EDIT")


if __name__ == "__main__":
    build_all_toenails()
