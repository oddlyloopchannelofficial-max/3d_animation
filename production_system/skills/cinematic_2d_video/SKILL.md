# Cinematic 2D Video — AI-Generated Clips Pipeline

Permanent production skill, proven 2026-12-16 on *Ancient Desert Ice 2D Cinematic
Test* (60.000s, 1080×1920, 60fps, 3600 frames, 51.5 MiB, 32.5 min production).
User verdict: **preferred over the V11 code-based 3D production for visual
realism. Do not re-render V11.**

## User's standing preference (2026-12-16)

Future videos: **9:16, 60 seconds, cinematic, visually realistic, NO embedded
captions** (also no subtitles, on-screen text, technical labels, watermark, or
narration — user adds voiceover separately in CapCut). ₹0 additional budget, no
personal hardware. Deliver playable-size MP4 (~50 MB plays in chat).

## What this pipeline actually is (honest disclosure, always state it)

- **Native AI video generation** is the visual source: max **6 clips per user
  message**, each ~10 s, native **720×1280, 24 fps**, with generated audio
  (discard it). This is NOT native 1080×1920/60fps capture.
- Output spec is reached in post: **Lanczos upscale** 720×1280→1080×1920 and
  **blend interpolation** 24→60 fps (`minterpolate mi_mode=blend`). Motion-
  compensated interpolation (mci) was benchmarked infeasible on this VM
  (2 s segment >110 s under load); blend can ghost slightly on fast motion.
  Never claim native resolution/fps; disclose upscale+interpolation.
- No 3D models, GLB, asset library, or custom renderer in this route.
- No image animations or parallax scenes were used in the proven production —
  every visual second is AI-generated footage (plus one derived ending, below).
  Do not describe it as layered-2D/parallax unless actually built that way.

## Quota rules (measured, plan around them)

- Separate **video daily budget**, independent of token balance: exhaustion
  observed 2026-12-05 at **100 clips in a rolling 24 h** (429 "video daily
  budget for the last 24 hours is exhausted"). Official cap unpublished; treat
  ~100/24 h as observed, not guaranteed. On 429: stop, do not retry/schedule.
- **Redos and rejected versions count** toward the budget. Budget clips before
  generating; one 60 s video = 6 clips minimum.
- Per-clip token cost is **not disclosed** — never invent a token figure.
  Reasoning/prompt/inspection work consumes usage allowance; clip generation
  is governed by the separate video budget.
- Generation speed measured 2026-12-16: 6 clips landed in ~4.4 min
  (~41–48 s apart, chained). Assembly/QA dominated the 32.5 min total.

## Production method (proven sequence)

1. **Scene plan first**: 6 generated scenes + 1 derived ending = 7 beats in
   60 s (proven split: 0–7 hook, 7–15 technology, 15–26 process, 26–35
   harvest/action, 35–47 interior/secret, 47–55 payoff, 55–60 ending).
   Map narration lines to beats before generating; visuals must match the
   words at that moment (user adds voiceover later, so timing table is key).
2. **Prompts**: one shared global style block verbatim in every clip prompt
   (era, architecture, palette, lighting, "no text, no captions, no watermark,
   no labels") + verbatim scene section (subject, camera move, action, SFX
   intent). Repeat character description identically (age, face, clothing
   colours) in every prompt — identity still varies clip-to-clip; identical
   wording is the main mitigation available without reference-image input.
3. **Generate 6 clips** in one message (hard cap). Save clips + metadata in a
   dedicated project dir with start-time checkpoint.
4. **Inspect frames**: extract ≥3 frames/clip (start/mid/end), check text/
   watermark/artifacts, proportions, scientific accuracy, camera continuity.
   A failed clip costs budget to redo — inspect before assembly.
5. **Ending derivation** (saves a clip): reverse + slow an opening aerial
   segment so the camera rises/zooms out over the same location (proven:
   clip-1 0.2–3.7 s reversed ×1.4286 → 5 s ending). Measure scene-cut points
   in source clips before choosing segments.
6. **Assembly** (ffmpeg, see `scripts/assemble_yakhchal_example.sh`):
   trim/slow clips to beat durations (proven S3 ×1.15, S5 ×1.25), Lanczos
   upscale, mild grade (contrast 1.04, saturation 1.06, brightness 0.005),
   blend-interpolate to 60 fps, frame-exact segment padding (`tpad` clone +
   `trim=end_frame`), 0.5 s crossfades at beat boundaries, `format=yuv420p`
   after xfade, libx264 veryfast CRF 21 maxrate 7M, faststart. Frame-exact
   padding matters: first proven attempt produced 3593 frames/yuv444p and
   was caught in QA.
7. **Audio**: original **procedural SFX only** (Python/numpy filtered noise +
   transients, see `scripts/make_sfx_yakhchal_example.py`): wind beds,
   footsteps, droplets, pours, cracks, chimes, rumble — scene-synced cue
   list, loudnorm I=-15, AAC 192 kbps 48 kHz stereo. No music, no narration,
   strip generated clip audio. Copyright-safe by construction.
8. **Verify**: `scripts/verify.py` (ffprobe counted frames): exactly 60.000 s,
   1080×1920, 60/1 fps, 3600 counted frames, yuv420p, audio present. Extract
   final contact sheet (1 frame/scene) and inspect before delivery.
9. **Report honestly**: method, native vs upscaled/interpolated disclosure,
   production time, clips consumed of ~100/24 h budget, token cost unknown,
   limitations (identity drift, ghosting, implied transitions).

## Known limitations + improvement levers

- **Character continuity**: identity/clothing varies between clips. Improve:
  identical character block in every prompt; keep hero character small or
  back-to-camera in wide shots; reserve close-ups for one clip; if reference-
  image/character-sheet input becomes available, anchor every clip to it;
  budget 1–2 redo clips per video when quota allows.
- **Camera movement**: prompt one explicit move per clip (aerial descend,
  tracking, macro push-in) with start/end framing; match exit/enter direction
  across beats; crossfades hide discontinuities — plan them at movement peaks.
- **Scientific explanation without captions**: show, don't label — macro
  inserts (crystal growth, heat shimmer rising), warm/cool colour contrast,
  shadow movement, time-compressed formation; prompt cross-sections explicitly
  as "architectural cutaway illustration" (proven gap: interior descent was
  returned instead of true cutaway — retry wording or accept interior reveal);
  never imply false mechanisms (e.g. moonlight freezing water).
- **Movement quality**: prompt continuous action verbs, avoid static poses;
  slow-downs ≤×1.25 keep motion natural; blend interpolation ghosting is
  worst on fast pans — prefer slow camera moves.
- **Continuity of place**: repeat location descriptors verbatim; reuse the
  opening aerial reversed for the ending (same settlement guaranteed).

## Capacity math (label estimates as estimates)

- Quota bound: ~100 clips/24 h ÷ 6 clips/video ≈ **16 videos/day max** with
  zero redos (measured budget, arithmetic bound — not a promise).
- Practical: 32.5 min/video measured end-to-end (incl. failures/QA); assembly
  is sequential on a 1.5-CPU VM and each video needs its own user message
  (6-clip cap). Realistic sustained output is far below the quota bound;
  quality-held planning figure: a few videos/day, not 16.
- Token/allowance limits for agent work are separate and undisclosed in
  per-clip terms; do not promise unlimited production.
