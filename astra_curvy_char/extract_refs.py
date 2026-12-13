import os, json
import numpy as np
from PIL import Image

ref_dir = r"C:\Users\FORYOUCOM\Documents\gptimage\blender_char_ref2"
out_dir = r"E:\Blender\astra_curvy_char\refs"

def get_mask(im):
    arr = np.array(im.convert("RGBA"))
    rgb, a = arr[:,:,:3], arr[:,:,3]
    return (a > 25) & ((rgb[:,:,0] < 246) | (rgb[:,:,1] < 246) | (rgb[:,:,2] < 246))

im_full = Image.open(os.path.join(ref_dir, "완성본.png")).convert("RGBA")
im_body = Image.open(os.path.join(ref_dir, "body.png")).convert("RGBA")
im_head = Image.open(os.path.join(ref_dir, "head.png")).convert("RGBA")

m_full = get_mask(im_full)
m_body = get_mask(im_body)
m_head = get_mask(im_head)

# Save cropped views for Blender image planes & visual comparison
im_body.crop((320, 400, 1040, 1420)).save(os.path.join(out_dir, "body_front.png"))
im_body.crop((1260, 400, 1545, 1420)).save(os.path.join(out_dir, "body_side.png"))
im_body.crop((1770, 400, 2470, 1420)).save(os.path.join(out_dir, "body_back.png"))

im_head.crop((160, 250, 845, 1310)).save(os.path.join(out_dir, "head_front.png"))
im_head.crop((1010, 250, 1705, 1310)).save(os.path.join(out_dir, "head_side.png"))
im_head.crop((1880, 250, 2555, 1310)).save(os.path.join(out_dir, "head_back.png"))

# Scale calibration:
# In body.png Front (x=343..1017, cx=680), y_sole = 1403, y_neck_top = 451.
# In 완성본.png Front (cx=680), hair crown top (excluding wing accessories at sides):
# check center column x=660..700 in 완성본.png to find true skull/hair top without side wing clips!
center_rows = np.where(m_full[:, 665:695].any(axis=1))[0]
print("Full center-column y range (crown to boots):", int(center_rows[0]), int(center_rows[-1]))

# Let's define world scale: bare feet sole y=1403 -> Z=0.0 m.
# True bare skull crown in 완성본 is slightly below hair top (~y=238 -> total height 1.60m -> 1165 px => 1 px = 1.60 / 1165 = 0.0013734 m)
Y_SOLE_PX = 1403.0
Y_CROWN_PX = 238.0
CHAR_HEIGHT_M = 1.60
PX_TO_M = CHAR_HEIGHT_M / (Y_SOLE_PX - Y_CROWN_PX)
print(f"PX_TO_M = {PX_TO_M:.6f} m/px (neck cut y=451 -> Z={(1403-451)*PX_TO_M:.4f} m)")

# Analyze Front Body horizontal segments per row y in [451..1403]
# At each y, find connected x-runs in Front view [340..1020] to separate arms, torso, and left/right legs!
front_profile = []
for y in range(455, 1403, 4):
    row = m_body[y, 340:1021]
    xs = np.where(row)[0] + 340
    if len(xs) == 0:
        continue
    gaps = np.where(np.diff(xs) > 3)[0]
    segs = []
    s0 = xs[0]
    for g in gaps:
        segs.append((int(s0), int(xs[g])))
        s0 = xs[g+1]
    segs.append((int(s0), int(xs[-1])))
    z_m = round((Y_SOLE_PX - y) * PX_TO_M, 4)
    # Convert x to meters relative to cx=680.0
    segs_m = [(round((a - 680.0)*PX_TO_M, 4), round((b - 680.0)*PX_TO_M, 4)) for a, b in segs]
    front_profile.append({"y_px": y, "z_m": z_m, "n_segs": len(segs), "segs_m": segs_m})

# Analyze Side Body [1295..1510]: note side view faces RIGHT (+X in image = front of body -> -Y in Blender!)
# Let's find neck center x in side view at y=455..475 to calibrate Side View Y=0 axis!
neck_side_xs = []
for y in range(455, 475):
    xs = np.where(m_body[y, 1295:1510])[0] + 1295
    if len(xs):
        neck_side_xs.append(0.5*(xs[0]+xs[-1]))
SIDE_CX = float(np.mean(neck_side_xs)) if neck_side_xs else 1390.0
# Wait: check ankle/heel alignment at y=1350..1385 too!
ankle_xs = []
for y in range(1340, 1370):
    xs = np.where(m_body[y, 1295:1510])[0] + 1295
    if len(xs):
        ankle_xs.append((int(xs[0]), int(xs[-1])))
print("Side neck center px:", round(SIDE_CX, 1), "Ankle x range sample:", ankle_xs[:3])

side_profile = []
# In body.png Side view, character faces RIGHT! So larger image-x = MORE FRONT (-Y in Blender), smaller image-x = MORE BACK (+Y in Blender).
# Wait: in side view y_sole is 1394 instead of 1403 (9 px shift in drawing)! Let's measure relative to Side y_sole = 1394!
Y_SIDE_SOLE = 1394.0
SIDE_BODY_SCALE = (1403.0 - 451.0) / (1394.0 - 442.0) # check vertical alignment
for y_s in range(425, 1394, 4):
    xs = np.where(m_body[y_s, 1295:1510])[0] + 1295
    if len(xs) == 0:
        continue
    z_m = round((Y_SIDE_SOLE - y_s) * PX_TO_M, 4)
    # Blender -Y is Front, +Y is Back. Centerline at ankle/ear plumb line ~ x=1388
    PLUMB_X = 1388.0
    y_front_m = round(-(float(xs[-1]) - PLUMB_X) * PX_TO_M, 4) # negative Y = front
    y_back_m  = round(-(float(xs[0])  - PLUMB_X) * PX_TO_M, 4) # positive Y = back
    side_profile.append({"y_px": y_s, "z_m": z_m, "y_front_m": y_front_m, "y_back_m": y_back_m, "depth_m": round(y_back_m - y_front_m, 4)})

# Analyze head.png!
# In head.png Front (x=187..819, cx=503.0): crown top y=273, collar bottom y=1289.
# Where is chin bottom in head.png Front? Look for rapid narrowing below jaw (around y=850..1080)
head_widths = []
for y in range(273, 1289, 4):
    xs = np.where(m_head[y, 180:825])[0] + 180
    if len(xs):
        head_widths.append((y, int(xs[0]), int(xs[-1]), int(xs[-1]-xs[0])))

print("Head.png sample widths (y, w_px):")
for item in head_widths[::12]:
    print(f"  y={item[0]}: w={item[3]} px (x={item[1]}..{item[2]})")

with open(os.path.join(r"E:\Blender\astra_curvy_char", "reference_metrics.json"), "w", encoding="utf-8") as f:
    json.dump({
        "char_height_m": CHAR_HEIGHT_M,
        "px_to_m_body": PX_TO_M,
        "front_profile": front_profile,
        "side_profile": side_profile,
        "head_widths_px": head_widths
    }, f, indent=2)

print("Saved reference_metrics.json! Key front widths:")
for fp in front_profile:
    if fp["n_segs"] in (1, 2, 3) and fp["y_px"] % 24 == 3:
        print(f"  Z={fp['z_m']:.3f}m (y={fp['y_px']}): segs={fp['segs_m']}")
