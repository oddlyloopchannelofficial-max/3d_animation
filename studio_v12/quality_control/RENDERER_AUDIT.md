# V12 Renderer Audit — Quality V2 baseline (Phase 1 + 3–7, code audit only)

Audited 2026-12-16 by reading code (no rendering; another render was running).
Line refs are to the preserved baseline in `baseline_v2/` unless another file
is named. Companion: `../character/HUMAN_CLOTHING_AUDIT.md`.

**Scope read:** `renderer_v2.py` (734 ln), `assets_v2.py` (729 ln),
`tests_v2.py` (495 ln), `projects/005_yakhchal_v11/scene.py` (1469 ln,
structure + people/renderer sections), `projects/shared_prod/prod.py`
(489 ln), plus the dependencies they actually pull in:
`production_system_v6/hybrid/{engine2,geometry,hybrid_render,skinning,env_assets}.py`
and `quality_v2/REPORT.md` + `render_stats.json` for measured numbers.
All five main files pass `python3 -m py_compile`.

## 0. Verdict in one paragraph

Renderer V2 is a competent single-pass forward rasterizer (ModernGL, GLSL 330)
with a real GGX-ish sun, PCF shadows, cotangent-frame luminance bump, haze,
bloom and ACES — but it is **not a PBR pipeline and not a post pipeline**:
there is no depth/normal buffer available to post (so no SSAO/DOF/motion
blur), no IBL (one unblurred equirect sample + hemisphere ambient that
disagrees with the analytic sky), no normal/roughness/AO maps (one albedo
slot), no GPU skinning, no instancing, no culling or LOD in the baseline,
and several correctness traps (dual Material/Item classes, VAO-cache leaks,
per-pose GLB re-parsing, shadow swimming). Quality ceiling ~72–76/100 is
explained by these, not by tuning. V12 should keep the shader core, add an
MRT G-buffer-lite (colour + packed normal/linear-depth), and fix resource
management before adding effects.

## 1. Architecture / wiring (read this first — traps)

- Pipeline (`renderer_v2.py:1-10` docstring, `render()` :517-647):
  shadow map → HDR scene (sky, opaque, optional outline hook, transparent,
  particles) → bloom → ACES composite → CPU readback `uint8`.
- **Not standalone.** `renderer_v2.py:15` imports `geometry`
  (mat_look_at/perspective/ortho) from `production_system_v6/hybrid/`, which
  only lands on `sys.path` because `prod.py:10-17` inserts it and
  `assets_v2.py:10-15` does `from prod import *` first. Importing
  `renderer_v2` alone in a fresh interpreter fails unless the caller
  replicates that path setup.
- **Two Material/Item classes.** `renderer_v2.py:367-406` defines its own
  `Material`/`Item`, but `assets_v2.py`/`tests_v2.py` build items with
  **engine2's** `Material`/`Item` re-exported through `prod.py:13`
  (`assets_v2.py:238-244` `MAT()`). It works only because `_draw_item`
  (:649-686) duck-types and reads V2-only fields via
  `getattr(m, "bump_strength", 0.0)` etc. Consequences: (a) any material
  created without `MAT()` silently gets bump 0 / fresnel 1 / translucency 0;
  (b) `Material.copy()` copies `__dict__`, so V2 fields survive copies but
  are invisible in the class definition; (c) V11 `scene.py` mixes both
  (`M()` from prod = engine2, `AV2.MAT()` = engine2 + V2 fields,
  `Material(...)` at scene.py:614 = engine2 via prod). V12 must have **one**
  Material/Item definition, in the renderer package, with all fields declared.
- **Monkey-patches don't reach V2.** `prod.py:458-489` patches
  `engine2.Renderer.vao_for/render` to release VAOs every frame.
  `RendererV2` is a different class and is **not** patched. Tests set
  `r.dynamic = False` (tests_v2.py:414/436/453), so V2's VAO cache
  (:476, :485-499) grows for every distinct mesh object ever drawn and is
  never released — including per-frame transient meshes (scene C crystal
  spikes, rebuilt basin sheets, ice blocks). Worse, the cache is keyed by
  `id(mesh)`: once a transient mesh is garbage-collected, a new mesh can
  reuse the id and **draw the wrong geometry**. V11 worked around this with
  its own persistent/dynamic VAO tracking (scene.py:1264-1307) — that logic
  belongs in the renderer, keyed by a mesh UUID + version, not `id()`.
  `dynamic=True` (:523-524) merely clears the dict without releasing GL
  buffers — a leak, not a fix.
- `outline_hook` (:610-613) is a hook with no implementation anywhere in
  V2/V11 (grep: only the hook site). The selective #FFD400 outline therefore
  does **not** exist in this pipeline; V11 fakes it with yellow tube/box
  geometry (scene.py:1208-1232). Highlight tint (:190-196) exists but is a
  material lift, not an outline.
- V11's copies have already diverged from baseline (frustum-cull
  `visible_ids` + height-haze 0.20→0.35 in its renderer; colour/texture
  tweaks in its assets). Baseline preserved in `baseline_v2/` (hashes in its
  README); V12 must fork from one canonical copy and delete the duplicates.

## 2. Per-subsystem audit

### 2.1 Geometry loading
- Renderer consumes only `Mesh{pos,norm,uv,idx}` (`geometry.py:8-22`):
  no tangents, vertex colours, morphs, or second UV set. Everything is
  indexed triangles, interleaved `3f 3f 2f` uploaded per mesh (:492).
- Procedural builders live in `prod.py:26-151` (box/cyl/sphere/tube/lathe/
  plane/merge_items) and `assets_v2.py:259-360` (grid_box chamfer+jitter,
  displaced_ground, ribbon, blob_shadow). `tube()` has **no end caps**
  (prod.py:82-96) — visible as open sleeve/trouser ends (see character audit).
  `lathe()` normals are recomputed smooth (prod.py:98-121), so hard profile
  breaks (sash, vessel rim) shade soft.
- `merge_items` (prod.py:130-150) merges by material **identity**; tests
  additionally merge static world by material signature (tests_v2.py:231-249)
  — good, but signature merging is scene code, not renderer/scene-graph code.
- No mesh bounds, LOD, or instancing anywhere in baseline. Repeated palms,
  rocks, vessels, date spheres are individual items/draw calls (dates merged,
  assets_v2.py:462-473; palms are ~40 items each, :416-473).

### 2.2 GLB loading & skinning
- Static GLB: `hybrid_render.load_glb` (:58-119) — node transforms, base
  colour factor/texture, alphaMode, clearcoat name heuristic. Ignores:
  normal/roughness/metallic/AO/emissive **textures**, skins, animations,
  morphs, KHR extensions, double-sided flag (renderer always culls back
  faces, :584 — alpha fronds survive only because `ribbon()` emits both
  windings, assets_v2.py:344-346). BLEND alpha is capped to 0.45
  (hybrid_render.py:104-105), MASK honoured.
- Skinned GLB: `skinning.SkinnedGLB` (skinning.py:39-129) + a duplicated,
  override-capable copy in `assets_v2.HumanV2.pose` (:558-599). CPU linear
  blend skinning via `einsum` over all verts × 4 joints, float64. Human =
  ~61k verts / ~94k tris (measured from GLB headers, both sexes).
- **Performance bug:** `HumanV2.pose()` calls `self._acc()` per animation
  channel (489 channels in the walk GLB), and `accessor_data`
  (hybrid_render.py:26-38) calls `g.binary_blob()` **every call**. Track
  data is re-extracted from the 12 MB blob hundreds of times per uncached
  pose. `animation_duration()` does the same. Pre-extract tracks once.
- Pose caching exists (assets_v2.py:693-714): 60 buckets over an assumed
  1 s cycle, keyed (carry, headwear, beard, bucket); cache clears wholesale
  past 240 entries. But bucket quantisation is `round(frac*60)` while
  `pose()` samples `t % dur` — correct only if walk duration is exactly
  1.0 s; any other clip length desyncs bucket vs pose. Phase is folded into
  the bucket but `pose(walk_t+phase)` uses unquantised time, so two calls in
  one bucket can return a pose sampled at a different time than requested
  (≤1/60 s error — acceptable, but undocumented).
- No GPU skinning, no pose atlas, no background-character decimation in
  baseline. V11 has an opt-in (`DEC=1`) grid-cluster decimator
  (scene.py:692-720) that averages UVs/normals across seams — usable for
  distant figures only, and off by default.

### 2.3 Materials / shading (FRAG :51-219)
What it actually does:
- GGX **distribution term only** (:165-172): no Smith geometry term, no
  `1/(4·NdotL·NdotV)`, diffuse has no `1/π`. It is "GGX-ish" as the comment
  says; energy is tuned by `spec_boost` per material. Roughness response is
  therefore approximate — highlights are too broad/bright at grazing.
- Fresnel: Schlick with F0 = mix(0.04, base, metal) (:157, :171), plus a
  separate env-reflection fresnel scaled by `fresnel_strength` that can
  exceed 1 (ice 1.6, water 1.9 — assets_v2.py:365, :389) then clamped in the
  mix factor only. Clearcoat is a `pow(NdotH,240)` hack (:179-181), not a
  second GGX lobe. Translucency = wrap diffuse + back-scatter term
  (:173-178) — effective for ice/foliage, not thickness-based.
- Bump: cotangent-frame from **albedo luminance** (:138-152), 3 extra
  texture fetches + screen-space derivatives. Weaknesses: fixed texel step
  `e = 1.5/512` regardless of texture size or `tex_repeat` (brick repeats
  9×2.2, tests_v2.py:20 — bump gradient is sampled at the wrong scale and
  aliases); luminance bump makes mortar lines *and* colour stains bump
  identically; magic scale `*14.0`. No true normal maps even though MPFB
  assets ship `*_normal.png`.
- One texture slot, `uv_scale/uv_offset` only (:39-40, :677-678). No
  triplanar, no detail map, no per-material AO/roughness variation.
  **Brick tiling close-up** root cause: 1024² brick texture
  (assets_v2.py:32-67) repeated 9× around a lathe dome whose UV u wraps the
  circumference — texel density varies with radius, repeat is plainly
  periodic (same crack/straw pattern), and bump exaggerates the grid.
  Fix design §4.6.
- Double-sided lighting: normal flipped toward camera (:136) — fronds/ribbons
  light plausibly but shadow/acne behaviour differs per side.
- Highlight (:190-196): emissive lift + rim, pulsing. Readable, but it
  modifies albedo response rather than outlining; keep as accent, add real
  outline pass if the spec still requires it.

### 2.4 Shadows
- Single orthographic cascade, radius = `env.shadow_radius` (tests: 9/21/10 m;
  V11 default shadow size **1280**, scene.py:1265), size 1536 in production
  tests / 2048 previews (tests_v2.py:414, :435, :452). Docstring claim
  "2048 PCF" (:2) is preview-only; shipped tests ran 1536. Texel size at
  r=21 m / 1536 = **2.7 cm** — contact detail cannot resolve; blob shadows
  (assets_v2.py:352-354) compensate and double-darken where both apply.
- PCF 3×3, stride 1.6 texels, manual compare against a LINEAR depth texture
  (:115-128) — not hardware comparison filtering; effective kernel ~4.8
  texels wide, soft but blobby. Slope bias + fixed normal offset 0.025 m
  (:170) — offset is world-fixed, so at large radius it under-offsets
  (acne) and at small radius over-offsets (peter-panning at feet).
- **Stability:** shadow camera centre follows the look target
  (:530-531) with no texel snapping, and `shadow_every=2` reuses a stale
  map on alternate frames while the centre has moved — together these
  produce swimming/stepping shadow edges in motion. Near/far 20–110 m
  (:535) wastes depth precision (eye placed 60 m out).
- Alpha-tested casters (palm fronds, hair, brows) cast **solid** shadows:
  shadow program (:221-231) has no UV/texture/alpha-test. Transparent items
  never cast (:552-553) — ice blocks cast only via their opaque-ish shell
  being alpha 0.975 → classified transparent → **ice casts no shadow** in
  tests (blob only). Check `Item.transparent = alpha < 0.999`.
- Fill light and ambient are unshadowed/unoccluded — interiors and
  under-dome areas rely on fog + blobs.

### 2.5 Transparency
- Sorted back-to-front by item origin distance (:600-603); per-item
  `depth_write` honoured (:617-620). No refraction/transmission, no
  depth-based soft particles, no OIT. Ice (alpha 0.975) + inner core
  (0.34) + frost cap (0.97) (assets_v2.py:362-386) sort as three origins at
  the same point — order is list-order luck; nested/overlapping ice and
  water-over-ice-sheet will artifact. Colour is not premultiplied but
  blending is `SRC_ALPHA, ONE_MINUS_SRC_ALPHA` — consistent enough for
  opaque-ish alpha, wrong for additive (separate flag exists, :618).
- Particles (:688-734): billboard quads, normal blending, depth-test on,
  depth-write off. **Allocates 5 GL buffers + VAO + a Python index loop
  every frame** and releases them — pure overhead at 60 fps. No soft fade
  at intersections (no depth texture), so dust/mist slices through geometry.

### 2.6 Environment lighting / sky / atmosphere
- Sun + fill directional + hemisphere ambient (:160-162, :184-187) +
  env reflection term (:163-166). `env_gradient` (:96-113): if an equirect
  env texture is set (tests/V11 set `env_equirect_1024.png`), it samples it
  **unblurred** (no roughness LOD control — `texture()` picks mip from
  derivatives, unstable for reflections) at `pow(rgb,2.2)*0.5`; otherwise an
  analytic gradient. Hemisphere ambient ignores the env texture entirely.
- **Sky mismatch (pale sky / saturated water root cause):** the visible sky
  is a separate analytic shader (:239-265: horizon/top mix, sun discs,
  sine-band clouds) whose colours come from `Environment`, while reflections
  sample the unrelated equirect photo. Water at grazing angles reflects the
  photo env at `reflect=1.9, fresnel=1.9` (assets_v2.py:388-390) over a
  saturated base `#8fb8c8`, hence saturated/flat; sky horizon
  `#d9e2e4×1.02` (tests_v2.py:269) vs fog `#ccd2c2` gives the pale wash.
  One source of truth needed (§4.4).
- Haze (:199-208): exp² distance fog + height haze + sun inscatter, clamped
  0.92. Applied to everything including emissive/highlight; no aerial
  perspective colour shift with distance beyond fog colour. Mountains are
  displaced cones (`env_assets.make_mountain`, 24 seg × 8 rings, flat
  facets) — haze hides but cannot fix the conical silhouette.

### 2.7 Post
- Bloom (:304-331, :631-645): 2 levels created, **only level-1 (quarter
  res) is composited**; level-0 exists just to feed level-1. Thresholding
  approximates neighbour contribution by centre luminance (:323-327) —
  bright small sources bloom weakly, large bright areas bleed. 5-tap
  Gaussian per axis.
- Composite (:332-365): 2×2 box downsample at ±0.5 scene-texel (at
  supersample 1.0 this is a slight blur, not AA; at 1.25 the kernel doesn't
  match the 1.25 ratio → residual aliasing/shimmer), bloom add, exposure,
  ACES fit, saturation 1.04, split-tone, S-curve, `pow(1/2.2)`, vignette.
- **Linear workflow check:** material hex colours decode properly
  (srgb_to_linear :19-26); textures decode as `pow(rgb, 2.2)` (:137) —
  approximate, darkens mid-tones vs true sRGB; env same. Grade order is
  exposure → ACES → saturation/split-tone/S-curve (in post-tonemap,
  pre-gamma space, luminance from that space) → gamma → vignette. Split-tone
  shadow offset is then gamma-amplified; not wrong per se, but the numbers
  were tuned by eye in that order — V12 should fix the order deliberately
  (grade in display space after gamma, or filmic grade before ACES) and
  re-tune once. No dithering → banding risk in sky/fog gradients at 8-bit.
- Missing entirely: SSAO, DOF, motion blur, TAA/FXAA, chromatic aberration,
  grain, sharpening. All except FXAA/grain need depth (next section).

### 2.8 Camera
- `mat_look_at` + `mat_perspective(fov, aspect, near=0.05, far=220)`
  (:526-528). FOV is vertical (tests 40–44°, V11 46°). Near/far ratio 4400
  hurts depth precision for any future depth-based post — tighten per shot
  (e.g. near 0.3 / far 160 for exteriors, macro near 0.05/far 30).
- No roll, shift, distortion, or DOF parameters; camera paths are
  hand-lerped in scene code / `CamPath` smoothstep segments (prod.py:188-201)
  whose velocity is discontinuous at keys. Supersample 1.0 production /
  1.25 preview is the only AA.

## 3. Measured performance (known, do not re-benchmark blindly)

From `quality_v2/REPORT.md` + `render_stats.json` (this VM, ~1.5 shared
CPUs, software GL, some contention):

| Config | A (human) | B (env) | C (macro) |
|---|---|---|---|
| Bench ss1.15, shadow 2048/frame | 2.37 | 2.75 | 2.56 s/frame |
| Bench ss1.0, shadow 1536 every 2nd | **1.80** | **1.70** | **1.96 s/frame** |
| Clip render avg (incl. scene build, labels, x264) | 2.57 (steady ≈2.3) | 1.91 | 2.10 s/frame |

Triangles: A/B ≈385k (3 humans ≈278k, i.e. 72%), C ≈121k. Extrapolation:
45 s/2700 f ≈ 81 min bench basis, ≈86–115 min clip basis; **60 s/3600 f at
V2 cost ≈ 108 min bench / 126–154 min clip basis** — over a 120 min total
budget before scene build, audio, encode. Previous lower-quality video:
0.814 s/frame. Cost drivers in order (inferred from code + triangle counts):
fragment shading at 1080×1920 ss1.0 with 3-fetch bump + 9-tap PCF,
human vertex load (94k tris ×3, CPU-skinned pose buckets + VAO uploads),
shadow pass re-rendering casters, per-item uniform/draw overhead,
per-frame particle buffer allocation, label/caption PIL overlay.

## 4. V12 upgrade design

### 4.1 Depth + normals for post (SSAO / DOF / contact shadows)
Current targets (:448-468): colour **renderbuffer** f2 + depth
**renderbuffer**, then `copy_framebuffer` to a colour texture — depth is
discarded. Two options:

- **Option A (recommended): MRT G-buffer-lite.** Replace renderbuffers with
  two texture attachments on the scene FBO: RT0 RGBA16F HDR colour;
  RT1 RGBA16F packed `octNormal.xy, linearDepth, roughness`. Fragment shader
  writes both. Works on software GL without depth-texture-sampling quirks,
  gives normals for SSAO (better than depth-only), roughness for reflection
  blur/DOF, and linear depth directly. Cost: +1 attachment write + bandwidth
  (ESTIMATE +5–12% frame). Sky writes depth = far, normal = 0 (mask).
  Transparent/particles write RT0 only (depth from opaque behind them —
  standard, acceptable for DOF/SSAO at our quality bar; note ice/water
  focus will follow background — mitigate by letting hero transparent items
  optionally write RT1 depth).
- Option B: sampleable depth texture attachment. Less bandwidth, but
  depth-texture sampling + LINEAR filtering behaviour on llvmpipe must be
  verified, and normals must be reconstructed from depth (noisier SSAO).
  Keep as fallback if MRT is slow on this VM — **measure one frame both
  ways before committing** (tiny test, not a benchmark suite).

On top of RT1:
- **SSAO:** half-res, 12–16 hemisphere taps oriented by normal, radius
  ~0.6 m world (scale by depth), bilateral blur using RT1 depth/normal,
  apply to **ambient/hemisphere term only** — requires splitting ambient
  into the composite (store ambient in RT0 alpha? No: apply AO as
  `col *= mix(1, ao, ambientFraction)` approximation with strength cap
  0.55, or render lighting in two terms). Blob shadows then shrink to
  hero-contact duty only. ESTIMATE +0.08–0.18 s/frame at half res.
- **Screen-space contact shadows:** 8–12 step raymarch in depth toward sun
  for near-contact darkening under feet/blocks; optional, after SSAO.
- **DOF:** focus distance + aperture uniforms per shot; CoC from linear
  depth, half-res gather (16 taps, Poisson) composited by CoC, foreground/
  background separation to avoid halo. Macro/hero shots only; default off
  for wide explainers (labels must stay readable — captions are post-overlay
  and unaffected). ESTIMATE +0.10–0.25 s/frame when on.
- **Motion blur:** true object motion needs velocity buffer (prev model
  matrices + item identity — Item has neither). Feasible now: **camera-only**
  velocity from depth reprojection (prev VP matrix), gather blur capped
  ~12 px — sells Spidercam moves, characters stay sharp (often desirable).
  Accumulation sub-frames multiply cost 2–4× — **not feasible** at
  ~1.8 s/frame except 2-subframe hero slow-motion shots. Recommend
  camera-velocity blur, shutter ~180°, off during label-critical beats.

### 4.2 IBL approximation
- One environment source: generate/choose equirect per time-of-day; sky
  shader samples the **same** equirect (plus analytic sun disc), reflections
  sample a CPU-prefiltered mip chain with `textureLod(dir, roughness*maxLod)`.
- Diffuse irradiance: 9-coefficient spherical harmonics computed on CPU from
  the equirect (or analytic sky), evaluated per fragment by normal —
  replaces hemisphere ambient and matches reflections/sky.
- Specular: split-sum with analytic env-BRDF approx (Karis) using
  roughness + NdotV; remove `reflect_strength`/`fresnel_strength` fudge
  factors or keep as art multipliers defaulting to 1.
- Water fix follows: reflection = sky colour (pale at horizon, blue at
  zenith), base colour desaturated/darkened, fresnel physical F0 0.02.

### 4.3 Shadow stability & quality
- Texel-snapping: snap shadow centre to shadow-texel grid in light space;
  `shadow_every=1` for hero shots (cost known: 2048/frame config was
  ~+0.6–1.0 s/frame vs 1536/every-2 — much of that was supersample; measure).
- Split static/dynamic: static casters rendered once per sun position into
  a cached map; dynamic casters (people, carried ice) into a second map;
  shader takes min. Sun moves slowly in our scenes → big saving, stable.
- Two cascades (near r≈8 m @1536, far r≈32 m @1024) or per-shot radius
  discipline (A r=9 was fine; B r=21 was not). Tighten ortho near/far to
  caster bounds. Normal offset scaled by texel size. Alpha-test in shadow
  pass (add uv + texture + cutoff to shadow program) so fronds/hair cast
  correctly. Poisson-rotated PCF 12 taps replaces 3×3 grid.
- Ice/water: allow `cast_shadow` independent of transparency (depth-only
  cast with alpha threshold), so carried ice grounds itself without blobs.

### 4.4 Linear workflow fixes
- Textures: upload as sRGB internal format if llvmpipe supports it
  (verify), else exact sRGB decode in shader; remove `pow(2.2)`.
- Grade order: exposure → ACES → gamma → saturation/split-tone/S-curve/
  vignette in display space; add blue-noise dither before 8-bit output.
- Document colour spaces on every input (hex = sRGB, GLB factor = linear,
  particle colour = linear, label overlay = display).

### 4.5 Optimisation plan (gains are ESTIMATE until measured)
| Change | Expected gain (ESTIMATE) | Notes |
|---|---|---|
| Pre-extract animation tracks; stop `binary_blob()` per channel | pose build −50–90% | §2.2; first-cycle hitches |
| Background humans decimated 94k→15–25k tris (proper quadric/seam-aware, offline in Blender) | A/B frame −15–30% | 2 of 3 humans are background |
| GPU skinning (bone texture) or pose-atlas VAOs shared across identical characters | CPU skinning ≈0 after warm-up | pose buckets already cache; share across instances with phase offset |
| Instancing: palms/rocks/vessels/grass/dates (instanced VAO + per-instance matrix) | draw calls −40–70% in env shots | needs renderer instanced item type |
| Frustum culling in renderer (bounds per mesh, cached) + opaque front-to-back sort | −10–25% env shots | V11 scene-side cone cull is the prototype; move in, use real frustum planes |
| Static shadow cache + dynamic-only updates (§4.3) | shadow pass −50–80% most frames | sun-position keyed |
| Particle buffers preallocated/ring, no per-frame alloc | −0.02–0.06 s/frame | §2.5 |
| Material-sort opaque + uniform caching (only upload changed) | −5–10% | ~25 uniforms/item today |
| Bump fetch reduction: precomputed normal maps (1 fetch) replace luminance bump (3 fetches + derivatives) | fragment −5–15% on textured area | also better quality |
| ss1.0 + FXAA (or 2-tap TAA-lite with depth) instead of ss1.25 | pixels −36% vs ss1.25 | preview/production parity |
| MRT G-buffer + SSAO + DOF (cost, §4.1) | +0.15–0.40 s/frame when on | budget against above savings |

Target: hold ≤1.2 s/frame average at V12 quality so 3600 frames ≈72 min
render, leaving room in 120 min for build/audio/encode/QA. **Not proven**
until measured on a representative scene.

### 4.6 Asset-side renderer-adjacent fixes
- Brick: 2048² texture or two-variant blend (macro variation texture
  multiplied at low frequency breaks periodicity), triplanar or
  world-scale UVs for architecture, normal map derived from brick height
  (mortar recessed), texel-density-matched repeats per surface.
- Mountains: ridge-displaced geometry with more segments + slope-based
  rock/sand/snow shading in shader (normal.y + height), not a cone +
  texture. Sky: deeper zenith, warm horizon band, sun glow matched to
  env; clouds from fbm texture, not sine bands.

## 5. What to keep
Shader core structure, ACES + split-tone grade direction, haze model,
cotangent-frame approach (until normal maps land), blob shadows as contact
accent, signature-merge of static world, pose-bucket caching concept,
checkpointed segment rendering (prod.py:363-427 / scene.py:1383-1412),
honest REPORT.md-style measurement. V2 is a foundation, not a rewrite —
but resource management (VAO/texture/buffer lifetime, single Material/Item)
must be fixed **before** effects are added, or every new pass inherits the
leaks and id-reuse hazards.
