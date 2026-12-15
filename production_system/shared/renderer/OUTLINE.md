# Selective yellow outline (`outline.py`)

True silhouette outline in signature `#FFD400`, replacing the old
highlight *tint* for component emphasis. The original material is rendered
completely untouched; a flat yellow shell is drawn around the silhouette
only (inverted hull: vertices extruded along smoothed normals, front faces
culled, depth test on, flat emissive shader). It is real geometry, so it
occludes and is occluded correctly, tracks skinned/dynamic meshes, and
needs no post-process edge detection.

## Usage

```python
from outline import OutlinePass, OutlineTarget

outline = OutlinePass(mode="pixels", width=6).attach(renderer)

# each frame, before renderer.render(...):
outline.set_items(sedan_items)                                   # static, VAOs cached
outline.set_items([OutlineTarget(it, dynamic=True) for it in dog_items])   # skinned
outline.set_items([(it, 4, True) for it in human_items])         # tuple form, width override
outline.set_items([])                                            # no outline
```

- Requires the additive `outline_hook` call in `engine2.Renderer.render`
  (present in both `production_system_v6/hybrid/engine2.py` and this
  directory's copy; drawn after opaque items, before transparent ones, so
  glass blends over the ring). The highlight tint is untouched and still
  available, but prefer outline for "this component" emphasis.
- Import order: put this directory (or `hybrid/`) on `sys.path` before
  importing `hybrid_render`, so `engine2`/`geometry` resolve to the local
  copies (`hybrid_render`'s SRC004 path contains neither file).
- `dynamic=True` is required for meshes rebuilt per frame (skinning):
  buffers are re-uploaded each draw and weld groups are cached by index
  topology. Forgetting it on a rebuilt mesh gives a stale/frozen outline.
  Static meshes are VAO-cached; call `outline.invalidate()` if a cached
  mesh is mutated in place.
- Fallback without the hook: `make_outline_item(item, width)` returns a
  CPU-extruded, winding-flipped `Item` (draw order vs the original does not
  matter). No alpha test there — hair cards become a solid blob — and
  skinned meshes must rebuild it per frame. `draw_outlines(renderer, items,
  vp, cam_pos, fov, **kw)` is the one-shot form for custom render loops.

## Width tuning

- `mode="pixels"` (recommended for annotations): constant ring width in
  *supersampled* pixels at any distance, so it survives Spidercam dollies.
  At 1080×1920 with supersample 1.25, `width=6` ≈ 4.8 px on the final
  frame — clearly readable without dominating. `width=4` subtle, `8` bold.
  Per-target width overrides the pass width (same units).
- `mode="world"`: width in metres. Guide at fov ≈ 42: 0.012–0.02 m on a
  car at 5–7 m, 0.008–0.014 m on a human/dog at ~3 m. Ring thins with
  distance — use only when that perspective falloff is wanted.
- `strength` (default 1.45): HDR emissive multiplier. After ACES +
  exposure + gamma the ring reads vivid `#FFD400`-family yellow with a
  slight bloom halo (bloom threshold 1.05). Lower to ~1.1 for a flatter
  ring; pulse `strength`/`width` for emphasis beats. Measured on the demo
  stills: median strong-yellow pixel RGB (241, 230, 0) including bloom
  halo, core ring (222, 203, 0) — ACES desaturates brights, so exact
  (255, 212, 0) is not reachable without pre-compensating the colour
  (e.g. `color=(1.0, 0.75, 0.0)` lands greener-channel lower if ever
  needed).

## Measured cost (demo scene, this VM, software GL)

Scene: sedan (93 items, 138k tris) + skinned dog (20k) + skinned human
(94k) + ground = 252k tris, 1080×1920, supersample 1.25, interleaved
rounds, median of 5. Baseline no-outline ≈ 0.50–0.52 s/frame (machine
load from parallel work makes absolute numbers drift; deltas are the
signal, and they varied run to run):

| outlined | added ms/frame | note |
|---|---|---|
| dog only | ~7–11 | dynamic re-upload + 20k back-face tris |
| sedan only | ~30–51 | 138k back-face tris, VAOs cached |
| human only | ~7–62 | 94k tris, dynamic; high variance under load |
| all three | ~74–104 | ≈ +14–21% on this scene |

Rule of thumb: outlining one component costs roughly the vertex cost of
drawing that component once more with a trivial shader — cheap. Outlining
*everything* is the expensive case; outline selectively, as intended.
Only 8.75% of pixels change with everything outlined (ring + bloom halo);
interiors are pixel-identical, i.e. original colours fully preserved.

Demo: `outline_demo.py` (in `hybrid/` and copied here) — stills
`outline_{none,sedan,dog,human,all}_1080x1920.png`, clip
`outline_demo_540x960.mp4` (120f @30fps, outline cycles
dog→human→sedan→all while dog/human walk), numbers in
`outline_benchmark.json`.

## Limitations

- **Per-part rings on multi-item models.** Outlining all 93 sedan items
  also rings internal boundaries not covered by a neighbour part (door
  shut-lines, window frames, interior seats seen through glass, handles).
  It reads as component definition, but for a clean whole-vehicle
  silhouette outline a single merged mesh, or outline only the large
  body/wheel items. For explaining one component (brake, sensor, valve)
  per-part is exactly right.
- **Thin features fill in.** Anything thinner than ~2× ring width (wheel
  spokes, fingers, ears, disc vents, antennae) goes solid yellow. Reduce
  width for fine mechanisms.
- **Concavities narrower than the width bridge over.**
- **Alpha-tested hair** is handled in `OutlinePass`: the fragment shader
  discards by the same texture alpha, so the ring follows the hair-card
  silhouette (verified on the human — clean head ring, no blob). At
  grazing angles extrusion along card normals can still look chunky;
  `skip_alpha_test=True` excludes hair entirely if that ever reads badly.
- **Transparent items (glass) are skipped by default**
  (`skip_transparent=True`); their hull would show through the blend.
- **Winding must be outward** (CCW front faces, as in glTF).
  Inward-wound meshes outline as a solid fill — note `geometry.sphere`
  is currently inward-wound; flip its index order before outlining.
- **ModernGL cull quirk:** `ctx.cull_face` defaults to `'front_and_back'`
  unsynced with GL's actual `GL_BACK`; restoring the read-back value
  culls the whole scene next frame. `outline.py` always restores to
  `'back'`. Do not "fix" that to save/restore.
- Clip planes (`Item.clip`) are honoured by the outline shader, so
  cutaway/x-ray scenes outline only the unclipped part.
