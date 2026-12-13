# A-Grade Subculture Curvy Voluptuous Character Mesh Specification

## 0. Project Goal & Separate Deliverables
We are building an **A-grade subculture game character base mesh** with maximum aesthetic appeal (`Curvy Voluptuous` concept) matching the orthographic reference sheets in `C:\Users\FORYOUCOM\Documents\gptimage\blender_char_ref2` (`body.png`, `head.png`, `완성본.png`) and cropped views in `E:\Blender\astra_curvy_char\refs\`, plus exact pixel-measured silhouettes in `E:\Blender\astra_curvy_char\reference_metrics.json`.

Three separate Blender mesh objects (no hair, clothes, shoes, or accessories in this stage):
1. `Body` — Headless feminine curvy voluptuous body from the shared mid-neck seam (`Z = 1.300 m`) down to 5-toe feet (`Z = 0.000 m`) and out to 5-finger A-pose hands.
2. `Head` — Appeal-maximized subculture anime female head + upper neck from crown (`Z = 1.600 m`) down to the exact shared mid-neck seam (`Z = 1.300 m`), with sculpted open 3D eye sockets/eyelids, delicate anime nose, soft mouth/lips, smooth anime 3/4 cheek ogee curve, crisp jawline, and 3D pure-quad ears.
3. `Eyeball` — Left & right eyeballs (`+X` and `-X`) fitted cleanly inside `Head`'s eye sockets with zero gaps and zero cheek/temple poke-through.

## 1. Non-Negotiable Topology & Technical Rules
- **100% Pure Quads (`0 tris, 0 ngons`)** on ALL THREE objects (`Body`, `Head`, `Eyeball`). Every polygon MUST have `len(poly.vertices) == 4`. Even `Eyeball` poles/pupils and finger/toe tips MUST use pure-quad grid caps (`2x2` or `4x4` quad cap, NEVER triangle fans!).
- **Square Topology**: Quads must have clean, even, roughly square aspect ratios and smooth anatomical edge loops. After base-cage construction + Catmull-Clark Subdivision (applied) + analytical/profile sculpting, run a **surface-tangent-projected Laplacian quad relaxation pass** (moving vertices only parallel to local surface tangent planes, never shrinking normal volume!) so quads equalize into crisp square topology while preserving 100% of sculpted curvature and silhouette!
- **Manifold & Clean Normals**:
  - `0` non-manifold edges, `0` loose vertices/edges, `0` zero-area faces, `0` inverted normals (recalculate & verify outward normals).
  - `Body` has exactly ONE open boundary loop: the neck seam at `Z = 1.300 m`.
  - `Head` has clean open boundary loops ONLY at: the neck seam (`Z = 1.300 m`, matching `Body`'s neck seam 1-to-1 in vertex count and exact `(X, Y, Z)` coordinates!) and the deep inner eye-socket rims behind `Eyeball` (or closed ocular pocket).
  - `Eyeball` is completely closed watertight (`0` boundary edges), consisting of 2 symmetric pure-quad eyeballs (`+X` and `-X`).
- **World Coordinate Convention**:
  - `+Z` = Up (`Z = 0.000 m` is floor under bare feet; `Z = 1.600 m` is bare skull crown).
  - `-Y` = Front (character faces `-Y`), `+Y` = Back.
  - `+X` = Character's Left (viewer's right in front view), `-X` = Character's Right. Exact X-mirror symmetry (`|X|` symmetric).
  - Clean transforms (`location = (0,0,0)`, `rotation = (0,0,0)`, `scale = (1,1,1)`), smooth shading enabled (`use_smooth = True`).

## 2. Shared Neck Seam Interface (`shared_spec.py`)
Define `get_neck_seam_ring(num_verts: int)` in `E:\Blender\astra_curvy_char\shared_spec.py` at `Z = 1.300 m` (or gently tilted anatomical plane `Z(y) = 1.300 + 0.010 * (y / 0.044)` higher in back, lower in front):
- Center `(0.0, +0.003, 1.300)`
- Half-width `rx = 0.0390 m` (`width = 0.078 m`), front extent `y_front = -0.0405 m`, back extent `y_back = +0.0455 m`.
- Both `Body`'s top boundary loop and `Head`'s bottom boundary loop MUST have the **exact same `num_verts`** and snap their final boundary vertices (and adjacent tangent direction) to this exact ring so `Head` and `Body` meet with zero gap and seamless shading!

## 3. Exact `Body` Proportions & Curvy Voluptuous Sculpting Rules (`body_builder.py`)
Must strictly obey `E:\Blender\GEMINI.md` and `reference_metrics.json`:
1. **Upper Torso, Shoulders & Breasts**:
   - Neck seam `Z = 1.300 m` (`rx = 0.039 m`) → smooth feminine trapezius slope → clavicles & rounded deltoid shoulders `Z = 1.225 m, X = ±0.163 m`.
   - Subtle feminine collarbone ridge & suprasternal hollow (`Z = 1.235 m, Y = -0.054 m`), gentle dorsal spinal groove (`X = 0`).
   - Armpit separation at `Z = 1.080 m, X = ±0.130 m`.
   - **Breasts (Dedicated Concentric Quad Teardrop Loops!)**: Built from proper concentric quad loops extruded/relaxed out of the chest grid (not dented grid bumps!). Natural gravity teardrop profile in side view: smooth upper chest slope (`Z = 1.17 m → 1.10 m`), full rounded apex (`Z = 1.092 m, X = ±0.076 m, Y = -0.148 m`), natural cleavage valley at sternum (`Y = -0.098 m`), full rounded lower/outer pole with a soft inframammary fold (`Z = 1.046 m`).
2. **Cinched Waist & Abdomen (`Bottom-heavy Hourglass`)**:
   - Narrow waist at `Z = 0.985 m`: `X = ±0.106 m` (`total width = 0.212 m`), `Y_front = -0.087 m`, `Y_back = +0.066 m`.
   - Soft, appealing feminine lower belly (`Z = 0.86..0.95 m`) with delicate vertical navel depression at `Z = 0.925 m, X = 0`.
3. **Pelvis, Extra-Wide Hips & Peach Glutes (`GEMINI.md` Core Mandates)**:
   - **Dramatic Hip Flare**: Continuous, lush outward flare from waist `Z = 0.985 m (±0.106 m)` → `Z = 0.901 m (±0.143 m)` → `Z = 0.835 m (±0.172 m)` → `Z = 0.769 m (±0.191 m)` → max hip/trochanter flare `Z = 0.715 m (±0.196 m, total width = 0.392 m)`. **ZERO hip-dip**, **ZERO lateral dent/crease** between glute and outer hip — one unified voluptuous convex surface!
   - **Smooth Sacral S-Curve**: Continuous S-curve from lower waist (`Z = 1.00 m, Y = +0.066 m`) sweeping smoothly through sacrum (`Z = 0.90 m, Y = +0.093 m`) and upper glute (`Z = 0.84 m, Y = +0.125 m`) to the full, round glute apex (`Z = 0.758 m, Y_max = +0.148 m`). **NO `ㄱ` shelf-butt**, **NO flat back-to-butt step**, **NO pointy rocket/cannon/mountain-peak apex**! Must look round and plump from Back, Side, Top, and Low Worm's-Eye angles!
   - **Peach / Inverted-Heart / Bottom-Heavy Shape**: Upper outer glute tapers smoothly along the pelvic slope while mid-to-lower glute (`Z = 0.688..0.795 m`) holds rich, weighty bottom-heavy fullness.
   - **Kissing Gluteal Cleft & Subgluteal Fold**: Deep central gluteal cleft (`Z = 0.706..0.880 m`) where left and right inner cheeks roll inward smoothly and plumply kiss/touch near `X = ±0.002..0.004 m` without gaping wide apart. Both lower glute cheeks drop slightly below the cleft endpoint (`Z_fold ≈ 0.686 m` around `X = ±0.075 m`) to form a soft, weighty **subgluteal fold** blending smoothly into the posterior thigh!
4. **Thick Thighs → Soft Knees → Calves → Slim Ankles → Dainty 5-Toe Feminine Feet**:
   - Clean pure-quad pelvic/crotch saddle (`Z_crotch = 0.700 m`).
   - **Thick Thighs**: `Z = 0.670 m`, `X ∈ [0.011 m, 0.194 m]` (nearly kissing upper inner thighs, lush convex outer thigh curve).
   - **Soft Feminine Knees**: `Z = 0.465 m`, `X ∈ [0.038 m, 0.149 m]` (smooth, subtle kneecap & soft back-of-knee hollow).
   - **Feminine Calves**: `Z = 0.345 m`, `X ∈ [0.057 m, 0.168 m]`, graceful medial/lateral gastrocnemius curve.
   - **Slim Ankles**: `Z = 0.115..0.145 m`, `X ∈ [0.081 m, 0.145 m]` (`width = 0.064 m`), subtle malleolus definition.
   - **Dainty 5-Toe Feminine Feet (`Z = 0.000..0.085 m`)**: Heel `Y = +0.052 m` to big toe `Y = -0.142 m` (`length = 0.194 m`, forefoot width `0.078 m` — dainty & feminine, NEVER clunky/bigfoot!), arched instep, smooth sole on `Z = 0.000 m`, and **5 individual pure-quad sculpted feminine toes** matching `body.png`.
5. **A-Pose Arms & 5-Finger Feminine Hands**:
   - Exact `body.png` A-pose path: Shoulder `(±0.146, +0.005, 1.205)` → Elbow `(±0.248, +0.016, 0.968)` → Wrist `(±0.362, -0.010, 0.785)` → Palm & 5 slender tapered feminine fingers (thumb + index, middle, ring, pinky, pure quads, relaxed graceful spread reaching `X ≈ ±0.458 m, Z ≈ 0.695 m`).

## 4. Exact `Head` & `Eyeball` Rules (`head_builder.py`, `eyeball_builder.py`)
1. **`Head` (`Z = 1.300 m` neck seam to `Z = 1.600 m` crown)**:
   - Calibrated to `head.png`:
     - Cranium crown `Z = 1.600 m`, max cranium width `0.230 m` (`±0.115 m` at `Z = 1.486 m`), cranium depth `0.247 m` (`Y_front = -0.118 m` forehead, `Y_back = +0.129 m` occiput).
     - Large expressive anime eye sockets centered at `X = ±0.0530 m, Z = 1.4217 m` (horizontal eye opening `X ∈ [±0.027 m, ±0.078 m]`, vertical opening `Z ∈ [1.403 m, 1.441 m]`):
       - Must have **concentric orbicularis quad loops**, crisp 3D upper & lower eyelid rims wrapping naturally around the curvature of `Eyeball`, subtle upper eyelid crease fold, and recessed inner socket rim so there is ZERO gap around the eyeball!
     - Cute upturned anime nose tip at `Z = 1.384 m, Y = -0.124 m` (delicate bridge dipping smoothly to glabella `Z = 1.420 m, Y = -0.106 m`, narrow refined nasal pyramid — never a bulky realistic nose!).
     - Delicate anime mouth & lips at `Z = 1.358 m, Y = -0.114 m` (`X ∈ [-0.020 m, +0.020 m]`, concentric orbicularis oris quad loops, gentle smile corner upturn matching `head.png`, soft upper/lower lip planes, subtle small mouth cleft/inner pocket).
     - **Signature Anime 3/4 Cheek Ogee Curve & V-Jawline**: Smooth, rounded, youthful anime cheek (`Z = 1.37..1.41 m`), tapering cleanly to a delicate rounded-V chin tip (`Z = 1.323 m, Y = -0.098 m`) with a clean submental shelf under the jaw transitioning to the slender upper neck (`rx = 0.0372 m` at `Z = 1.310 m` → `rx = 0.0390 m` at `Z = 1.300 m` exact shared neck seam!).
     - **3D Pure-Quad Feminine Ears** (`Z = 1.388..1.444 m, X = ±0.104..0.124 m, Y = -0.005..+0.028 m`) seamlessly bridged into the temporal head grid with 100% pure quads.
2. **`Eyeball` (`eyeball_builder.py`)**:
   - Single object `"Eyeball"` containing mirrored Left (`+X`) and Right (`-X`) eyeballs centered so their anterior corneal/iris surface sits cleanly inside `Head`'s eyelid rims (`X = ±0.0530 m, Z = 1.4217 m`, radius/semi-axes ~`0.021..0.023 m`, slightly angled outward ~`5°` to follow the anime face plane).
   - **100% Pure Quads (`0 tris, 0 ngons`)**: Build from a quad-sphere / concentric quad rings with a `2x2` or `4x4` pure-quad grid cap at both the anterior pupil center and posterior pole (NO triangle fans!). Assign clean material slots (`Eyeball_Sclera`, `Eyeball_Iris`, `Eyeball_Pupil`) based on concentric iris/pupil quad rings matching the large anime iris (`diameter ~0.034 m`) in `head.png`!
