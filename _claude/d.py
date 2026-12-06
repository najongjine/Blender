import bpy, io, contextlib, traceback, socket, sys
out = []
try:
    import importlib
    m = sys.modules.get("blender_mcp")
    out.append("addon module: %r" % (getattr(m, "__file__", None),))
    out.append("addon version: %r proto %r" % (getattr(m, "bl_info", {}).get("version"), getattr(m, "ADDON_PROTOCOL_VERSION", None)))
    sc = bpy.context.scene
    out.append("blender %s  port=%r autostart=%r running_flag=%r" % (bpy.app.version_string, sc.blendermcp_port, sc.blendermcp_auto_start_server, sc.blendermcp_server_running))
    srv = getattr(bpy.types, "blendermcp_server", None)
    out.append("server obj: %r running=%r" % (srv, getattr(srv, "running", None)))
    # raw bind test
    for host in ("localhost", "127.0.0.1"):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            p = socket.socket(socket.AF_INET, socket.SOCK_STREAM); p.settimeout(0.3)
            out.append("%s:%d listener already there: %r" % (host, sc.blendermcp_port, p.connect_ex((host, sc.blendermcp_port)) == 0)); p.close()
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind((host, sc.blendermcp_port)); s.listen(1)
            out.append("bind %s OK" % host)
        except Exception as e:
            out.append("bind %s FAILED: %r" % (host, e))
        finally:
            s.close()
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        try:
            r = bpy.ops.blendermcp.start_server()
            out.append("start_server op -> %r" % (r,))
        except Exception:
            out.append("start_server op raised:\n" + traceback.format_exc())
    out.append("printed:\n" + buf.getvalue())
    out.append("after: running_flag=%r server.running=%r" % (sc.blendermcp_server_running, getattr(getattr(bpy.types, "blendermcp_server", None), "running", None)))
except Exception:
    out.append("diag error:\n" + traceback.format_exc())
open(r"E:\Blender\_claude\d.txt", "w", encoding="utf-8").write("\n".join(out))
