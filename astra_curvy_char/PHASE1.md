# Astra Body · Phase 1

The scene contains the smooth, applied `Body` mesh and a hidden editable
`Body.ControlCage` backup. Both face −Y, with the character's left on +X.
Coordinates in the Blender file are metres. Pose, sculpt and verification
tables in the Python modules use millimetres unless marked otherwise.

## Build and check

Run the following in PowerShell. The normal verification command operates
entirely in memory and uses Blender's bundled Python and NumPy.

```powershell
& "C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe" --background --factory-startup --python "E:\Blender\astra_curvy_char\test_body_headless.py"
```

Append `-- --save-new` to export a fresh numbered scene and clay turnaround
after all assertions pass. No existing scene file is replaced. In an automated
job put `--python-exit-code 1` before `--python` to propagate Python failures.

For integration, add this directory to Python's module search path, then call
`body_builder.build_body(collection=None)` once in a scene with the name
`Body` available. The builder leaves other objects alone. The standalone
test resets a disposable factory scene and is for background execution only.

## Neck interface

Use `shared_spec.NECK_VERTS` (64) and `get_neck_seam_ring()` for the final
head rim. Point 0 is the anterior midline. Point 16 is on +X. The body
uses `get_neck_support_ring(-0.008)` for its adjacent row. Use
`get_neck_support_ring(+0.008)` for the head. Connect in reverse winding
across the common edge. The ordered positions, tangent row and edge adjacency
are verified after relaxation. The `Neck seam` group identifies the rim.

## Shape and tests

- `anatomy.py`, `limbs.py`, `hands.py` and `feet.py` describe shared edges,
  feature patches, the pelvic saddle, individual digits and quad end caps.
- `cage.py` reflects the half cage, calculates winding and bakes one
  Catmull–Clark step. `sculpt.py` uses the measured profiles, with the
  written anatomical dimensions taking precedence where projections overlap.
  The side drawing combines both legs and includes the arm at the waist.
- `body_builder.py` shapes the surface and landmarks. `shared_spec.py`
  projects Laplacian displacements onto tangent planes. `quality.py`
  minimizes corner distortion with a second tangent-space pass.
- `sections.py` measures intersections with mesh edges at the requested
  heights. The test reports raw side samples separately from sculpt targets.
  Width is bilateral down to the crotch, then per leg. Aspect ratio is the
  longest edge divided by the shortest on each quad. The one intentional
  boundary is reported separately from invalid edges.
- `test_body_headless.py` audits both meshes, compares signed volume and
  winding, checks mirrored vertices and faces, tests folded corners and
  nonadjacent intersections, counts the distal branches and validates sizes.
  Its digest allows repeat builds to be compared on the same Blender version.
