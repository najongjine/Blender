# Read-only: dumps mesh data of the open scene to JSON so the shape can be analysed.
import bpy, json, os
OUT = r"E:\Blender\_claude\dump.json"
data = {"file": bpy.data.filepath, "version": bpy.app.version_string,
        "mode": bpy.context.mode,
        "active": bpy.context.view_layer.objects.active.name if bpy.context.view_layer.objects.active else None,
        "objects": []}
for ob in bpy.data.objects:
    d = {"name": ob.name, "type": ob.type, "data": ob.data.name if ob.data else None,
         "matrix_world": [list(r) for r in ob.matrix_world],
         "hide_viewport": ob.hide_viewport, "hide_get": ob.hide_get() if ob.name in bpy.context.view_layer.objects else None,
         "parent": ob.parent.name if ob.parent else None,
         "collections": [c.name for c in ob.users_collection],
         "modifiers": []}
    for m in ob.modifiers:
        md = {"name": m.name, "type": m.type, "show_viewport": m.show_viewport}
        for attr in ("levels", "render_levels", "use_axis", "use_clip", "use_mirror_merge", "merge_threshold", "thickness", "offset"):
            if hasattr(m, attr):
                v = getattr(m, attr)
                try: v = list(v)
                except TypeError: pass
                md[attr] = v
        if hasattr(m, "mirror_object"):
            md["mirror_object"] = m.mirror_object.name if m.mirror_object else None
        d["modifiers"].append(md)
    if ob.type == "MESH":
        if ob.mode == "EDIT":
            ob.update_from_editmode()
        me = ob.data
        d["users"] = me.users
        d["shape_keys"] = [k.name for k in me.shape_keys.key_blocks] if me.shape_keys else []
        d["vertex_groups"] = [g.name for g in ob.vertex_groups]
        d["verts"] = [[round(c, 6) for c in v.co] for v in me.vertices]
        d["sel"] = [i for i, v in enumerate(me.vertices) if v.select]
        d["edges"] = [list(e.vertices) for e in me.edges]
        d["faces"] = [list(p.vertices) for p in me.polygons]
        d["crease"] = bool(me.attributes.get("crease_edge"))
    data["objects"].append(d)
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(data, f)
print("DUMP_OK", len(data["objects"]), "objects ->", OUT)
