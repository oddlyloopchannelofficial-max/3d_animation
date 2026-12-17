# Renderer V3 notes (V12 studio)

Fork/evolution of `baseline_v2/renderer_v2.py` (baseline and `prod.py`
untouched). Shader core preserved: GGX-ish sun, wrap translucency, haze,
highlight tint, ACES + split-tone grade. Written 2026-12-16 while the V11
render was running — **no production-size rendering was done**; verification
is unit checks + one tiny 64×64 GL smoke test (see §5). All costs in §4 are
ESTIMATE until measured on a representative scene with a free VM.

Files:
- `renderer/renderer_v3.py` — renderer, Material/Item/InstancedItem/MeshV3,
  Environment, PostSettings.
- `asset_import/glb_loader_v3.py` — GLB loader, skins/animations, PoseCache,
  human material-role helpers.
- `renderer/test_renderer_v3_unit.py` — unit checks + optional GL smoke.

## 1. Implemented (audit finding → fix)

| Audit | Fix |
|---|---|
| §1 dual Material/Item, duck-typed fields | ONE `Material`/`Item` dataclass pair in `renderer_v3.py`, all fields declared: albedo, roughness, metallic (+`metalness` alias kwarg), normal/bump, fresnel, translucency, spec_boost, ripple, reflect, clearcoat(+roughness), emissive(+texture), alpha mode OPAQUE/MASK/BLEND, double-sided, outline flag/width/colour, normal/MR/AO/emissive texture slots, tex_repeat/uv_offset. Legacy engine2/prod materials+items are coerced explicitly (`Material.from_legacy`, `Item.from_legacy`) reading V2 fields if present — no silent `getattr` defaults in the draw path. |
| §1 VAO cache `id(mesh)` leak + wrong geometry | Cache keyed by mesh **UUID + version** + program kind (+ instance identity). `MeshV3` carries UUID/version (`update()` bumps). Legacy `geometry.Mesh` gets a registry UUID with a strong reference held while cached, so its `id()` cannot be reused by another mesh. Real GL release on eviction (LRU, `max_vao_entries`), `release_mesh()`, `invalidate_mesh()` (after in-place mutation), `clear_vao_cache()`, `Renderer.release()`. `Item(dynamic=True)` = transient mesh: VAO uploaded, drawn, released the same frame. Legacy `renderer.dynamic=True` now releases properly instead of clearing the dict. |
| §1/§4.1 no depth/normals for post | MRT G-buffer-lite: RT0 RGBA16F HDR colour + RT1 RGBA16F (oct-normal.xy, linear view depth, roughness). Sky writes depth=far. Transparent/outline/particles render into a colour-only FBO sharing the same colour texture + depth renderbuffer, so they depth-test against opaque without corrupting the G-buffer. Hero transparents can opt in with `Item(write_gbuffer=True)` (note: blending also blends the G-buffer attachment — intended for near-opaque ice, alpha ≈0.97). |
| §4.1 SSAO/DOF | **Depth AO** (honest label: 12 depth taps at half res + depth-bilateral apply, strength capped as ambient-fraction approximation — NOT true hemisphere SSAO) and **DOF** (focus distance + aperture in output px, CoC `aperture·|1 − focus/depth|`, half-res 16-tap Poisson gather + composite, foreground-bleed weighting). Both toggleable in `renderer.post` (`PostSettings`), as is bloom. Per-pass timing counters: `renderer.timings` (last frame), `timings_total`, `renderer.stats` (draw calls, triangles, culled, instances, VAO uploads/evictions, shadow texel size…). Timings are wall-clock submit time; set `renderer.profile_sync=True` for `ctx.finish()`-bracketed measurement. `outline` timing is nested inside `scene`. |
| §1 outline hook with no implementation; V11 tube fake | Real selective **#FFD400 inverted hull**: back faces expanded in clip space by a constant pixel width (`material.outline_width_px`, scaled by supersample), flat yellow, alpha-test aware, material preserved underneath. Enable per material (`outline=True`) or per item (`Item(outline=True)`); `renderer.outline_from_highlight=True` optionally outlines highlighted items. Legacy `outline_hook` still called. |
| §2.4 shadow swimming, fixed offset, solid alpha shadows, ice casts nothing | **Texel snapping** of the shadow centre in light space (`snap_shadow_center`, unit-tested idempotent); normal offset scaled by shadow texel size (clamped 0.015–0.06 m); shadow program alpha-tests (fronds/hair cast correctly); `cast_shadow` independent of transparency — derived default: opaque/MASK cast, BLEND does not, set `cast_shadow=True` explicitly for carried ice. Tighter ortho near/far. `shadow_every` retained (snapping makes reuse stable, but 1 is still recommended for hero shots). |
| §2.1/§4.5 no instancing/culling | `InstancedItem(mesh, material, matrices)` — one draw for N copies (main + shadow + outline variants), `update_matrices()` re-uploads. Frustum culling from mesh bounding spheres (`renderer.frustum_culling`, shadow-pass culling too), opaque front-to-back sort. Per-instance highlight/uv/clip not supported. |
| §2.5 particle buffer allocation per frame | Instanced billboards with preallocated dynamic buffers (grow-only), no per-frame GL allocation. |
| §2.2 GLB: ignored maps, double-sided, BLEND cap | Loader imports base colour, metallic-roughness (G=rough/B=metal), normal+scale, occlusion+strength, emissive factor+texture, alphaMode with authored alpha (no 0.45 cap), alphaCutoff, doubleSided, KHR_materials_clearcoat, KHR_texture_transform offset/scale, sampler wrap modes. Sparse + normalized accessors, external/data-URI buffers and images. |
| §2.2 per-pose `binary_blob()` re-parse | Blob read **once** at load (`asset.blob_reads` asserts it); all animation tracks pre-extracted into `AnimationClip`/`Track` (LINEAR/STEP/CUBICSPLINE), durations precomputed. `pose()` does zero accessor/blob access. |
| Human audit §2 female material indices | Materials by **name**: `asset.material_by_name()`, `find_material(*patterns)`, `require_materials(role=pattern)`, `classify_human_materials()` → roles (body/eyes/brows/lashes/hair/suit/shoes/teeth/tongue/…), `apply_material_roles()` builds replacement dict + hidden set. Verified on both MPFB GLBs: eyes=`Human.low-poly`, hair=`short01`/`bob02`, shoes=`shoes01`/`shoes02` resolve correctly per sex. |
| §2.2 pose-cache desync | `PoseCache` key = (clip, duration, quantised bucket, overrides key, materials, hidden). Sampled time **is** the bucket time (`bucket/buckets·duration`), buckets default `round(duration·60)` clamped 24–360, LRU eviction instead of wholesale clear. Correct for any clip duration (the walk clip happens to be exactly 1.000 s; snake `Slither` is 3.120 s). |
| §2.3 bump texel step, pow(2.2) decode | Bump step from actual texture size × repeat; exact sRGB decode for albedo/emissive/env; normal map (cotangent frame) replaces luminance bump when present; env reflection samples mip LOD by roughness. |
| §2.7 bloom level-0 unused, neighbour threshold approx | Both bloom levels composited (half + 0.6·quarter); threshold applied per tap. Grade order fixed: exposure → ACES → gamma → saturation/split-tone/S-curve/vignette in display space + hash dither. |
| §1 not standalone | Matrix helpers inlined; `renderer_v3` imports without prod.py path setup. |
| §2.8 camera near/far fixed | `render(..., near=0.1, far=220)` parameters (tighten per shot). |

`pose()` also returns joint **matrices** (not just positions), so turban/
beard/sash attachments can follow head/spine orientation (human audit §3.1).

## 2. Behaviour changes vs V2 (expect small visual shifts; re-tune once)

1. Grade now applied after gamma (V2: pre-gamma) + dither → slightly
   different saturation/shadow tint.
2. Exact sRGB texture decode (V2 `pow(2.2)` darkened mid-tones).
3. Bloom stronger/wider (both levels composited).
4. Transparent items no longer cast shadows by derivation — but legacy items
   keep V2 net behaviour via coercion; new-code ice must set
   `cast_shadow=True` explicitly to ground itself.
5. Double-sided materials actually render double-sided (V2 always culled;
   ribbons emitting both windings will now double-draw — check fronds).
6. Camera near default 0.1 (V2: 0.05).
7. Env reflections blur with roughness (LOD) instead of unblurred sample.

## 3. Migration (tests_v2-style scenes)

```python
from renderer_v3 import Renderer, Environment, Material, Item, InstancedItem, MeshV3
r = Renderer(1080, 1920, supersample=1.0, shadow_size=1536)
r.post.enable_depth_ao = True          # depth AO, not SSAO
r.post.enable_dof = True; r.post.dof_focus_m = 3.2; r.post.dof_aperture_px = 12
img = r.render(items, particles, cam, target, fov, env, t, shadow_center=c)
print(r.timings, r.stats)              # per-pass cost + counters
```
- Old `MAT()`-style construction: `Material(color=..., roughness=...,
  texture=(name, arr), tex_repeat=..., bump_strength=..., fresnel_strength=...,
  translucency=..., spec_boost=..., ripple=..., reflect_strength=...)` —
  or keep legacy items untouched; they are coerced per frame.
- Per-frame rebuilt meshes (crystal spikes, basin sheets): `Item(..., dynamic=True)`,
  or reuse a `MeshV3` and call `mesh.update(...)`.
- Repeated palms/rocks/dates: one `InstancedItem` per mesh+material.
- Humans: `asset = load_glb_v3(path)`; `mats, hidden = apply_material_roles(asset, {...})`;
  `items, pose = asset.pose_items(clip, t, matrix, materials_by_name=mats,
  hidden_names=hidden)` (cached; joint matrices in `pose.joint_matrices`).
- Highlighted component: `Material(..., outline=True)` or `Item(outline=True)`
  for the real hull; `highlight=` tint still available as accent.

## 4. Expected costs — ESTIMATE, not measured

Baseline (audit §3, measured): 1.70–1.96 s/frame at 1080×1920 ss1.0,
shadow 1536 every 2nd frame. V3 deltas are ESTIMATES from audit §4.1/§4.5:

| Change | ESTIMATE |
|---|---|
| MRT G-buffer write | +5–12% frame |
| Depth AO (half res) when on | +0.08–0.18 s/frame |
| DOF (half-res gather) when on | +0.10–0.25 s/frame |
| Outline | +1 draw per outlined item (small unless hero human outlined: +94k tris) |
| Instancing palms/rocks | draw calls −40–70% in env shots |
| Frustum culling | −10–25% env shots |
| Track pre-extraction | pose build −50–90% (first-cycle hitches gone) |
| Particle buffers | −0.02–0.06 s/frame |
| Normal map vs luminance bump | fragment −5–15% on textured area |

Measure with `profile_sync=True` on a representative frame before budgeting
a 3600-frame render. The 64×64 smoke timings are meaningless (V11 render was
contending for CPU).

## 5. Verification done / capability tests to run

Done 2026-12-16 (V11 running, no heavy rendering):
- `python3 -m py_compile` on all three files.
- Unit checks 45/45: material/item derivation + legacy coercion, shadow
  snapping, frustum planes, oct-normal roundtrip, track interpolation,
  pose-cache quantisation at duration 2.3 s, GLB blob-read-once, snake pose,
  workshop static items, male+female human roles by name.
- Tiny GL smoke 64×64 (xvfb, ss1.0, shadow 256) 12/12: MRT + shared-depth
  colour FBO, outline yellow pixels present, instancing (5 instances/1 draw),
  frustum cull, transient VAO release, AO+DOF+bloom+composite passes run,
  all texture slots bound, legacy item coerced, GLB textures upload,
  `release_mesh` frees VAOs, cache stable across dynamic-mesh mutation.

Run when the VM is free:
```bash
cd ~/workspace/3d_animation/studio_v12/renderer
~/workspace/tools/renderer-venv/bin/python test_renderer_v3_unit.py
xvfb-run -a ~/workspace/tools/renderer-venv/bin/python test_renderer_v3_unit.py --gl
```
Then capability tests at production size (one frame each, inspect + record
`r.timings`/`r.stats` with `profile_sync=True`):
1. Tests A/B/C scenes ported to V3 imports — visual A/B vs V2 (grade/bloom/
   sRGB shifts §2), frame cost vs 1.70–1.96 s baseline.
2. Outline on carried ice + human (width at 1080×1920, alpha fronds).
3. Depth AO on/off under feet/ice blocks; blob shadows reduced to accent.
4. DOF macro (focus on ice, aperture 10–16 px); labels are post-overlay, unaffected.
5. Shadow stability: slow dolly, snapping on vs V2 (swimming check);
   alpha-tested frond shadows; ice `cast_shadow=True` grounding.
6. Female human with role materials (eyes/shoes/hair correct) + joint-matrix
   turban orientation.
7. Palm grove as InstancedItems: draw-call count + frame cost vs per-item.
8. Normal/MR/AO-mapped GLB asset (workshop) close-up.

## 6. Deferred (not implemented, by design or scope)

- IBL: SH irradiance + prefiltered env + split-sum; sky/env single source
  (audit §4.2 — pale-sky/saturated-water root cause still present).
- True SSAO / screen-space contact shadows; camera-velocity motion blur;
  FXAA/TAA (supersample remains the only AA).
- GPU skinning / pose atlas; background-human decimation (asset-side).
- Shadow cascades, static/dynamic shadow split + cache, Poisson PCF.
- GGX Smith geometry term / energy correction (shader core preserved;
  `spec_boost` tuning retained), clearcoat as second GGX lobe.
- Refraction/transmission, OIT, soft particles (depth fade).
- Per-instance highlight/uv_offset/clip; per-instance frustum culling.
- GLB: morph targets, vertex colours, TANGENT use, TEXCOORD_1+, Draco,
  texture-transform rotation, KHR_materials_specular/transmission.
- Shared VBO across program kinds (main/shadow/outline upload separately,
  as V2 did); uniform-change caching; material-sort beyond front-to-back.
- LOD system; triplanar/world-scale UVs (brick tiling, audit §4.6).
