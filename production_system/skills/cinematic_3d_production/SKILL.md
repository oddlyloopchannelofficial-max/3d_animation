# Cinematic 3D Production

Professional cinematic 3D educational video production: narration-driven
storytelling in a continuous 3D world, sequential ten-layer quality gates,
word-timed visual reveals, resumable checkpoints.

Adapted concepts (own implementation and wording) inspired by
Moh4696/cinematic-skill (MIT, © 2026 exploraX): one continuous camera,
one hero per narration line, visual hits timed to the spoken word, beat
table before production, scratch-voice timing, cue-list sound design,
contact-strip self-review, licence/credits manifest. The 2D board/Skia
rendering, photo-documentary looks, and archive-photo workflow are NOT
adopted — this skill drives our genuine 3D pipeline.

## Pipeline (ours, preserved)
- Renderer: ModernGL rasterizer primary (Renderer V2 improvements: PCF
  shadows, contact AO, GGX PBR, normal maps, ACES, haze), Blender for
  asset prep/rigging, Cycles selective hero stills only.
- Spec default: 1080x1920, native 60 FPS, duration per script
  (45s/2700f or 60s/3600f), ₹0, no personal hardware.
- Assets: library-first — search `3d designs` (750-asset library,
  branch codex-v8-studio-01) before building; inspect close-up assets,
  no hero approval assumed; record licence/attribution per asset;
  never overwrite concurrent library work, isolated project files.
- Humans/animals: baked MPFB pipeline, species-specific animation,
  consistent identity via saved identity JSON per recurring character.

## Narration-driven timeline
1. Split script into lines; one hero subject per line; each line names
   what the camera shows (hero, label, camera move, effect, slow-mo).
2. `scripts/timeline.py segments.json --total 60 --srt out.srt`
   produces beat timeline with word-level cue times (visual hit lands on
   the cue word, not line start), label windows, slow-mo flags, SRT.
   With real voiceover, replace estimated durations with measured
   sentence timings (Librosa) — visuals re-time without scene changes.
3. Beat table review before production: chronology, one hero per line,
   label readability (≥3% frame height), no label/caption overlap.

## Camera templates (Spidercam)
- descend-reveal: aerial wide -> subject close-up, ease-out.
- travel-to-next: spline between subjects, constant purpose, no orbit-only.
- macro-push: exterior -> internal component, slow-mo at reveal.
- cutaway-drift: architectural section, subtle continuous move.
- rise-conclude: pull back/up to composed wide ending.
Focus/target follows the beat hero; spotlight equivalent = selective
#FFD400 outline (inverted hull, material preserved) + label on cue word.

## Ten-layer quality gates (sequential, one layer at a time)
SHAPES -> CLAY -> SUN -> COLOR -> PEOPLE -> AIR -> CAMERA -> EFFECTS
-> AUDIO -> QUALITY.
Per layer: Generate -> Render preview -> Inspect actual output ->
Identify defects -> Correct source -> Re-render -> Reinspect ->
Validate PASS/FAIL/BLOCKED -> Save checkpoint -> Next layer.
Never approve on code execution, triangle count, or written claims.
`scripts/checkpoint.py` maintains crash-safe state + segment list.

## Sound and captions
Cue list derived from timeline (cue_time + effect) drives procedural
SFX synthesis; mix ducked under narration, loudness-normalised, no
clipping, no copyrighted music. Tamil captions burned in only after
font shaping verified; always deliver UTF-8 SRT + timestamped script.
No suitable free Tamil TTS = SFX + script + SRT, never fake narration.

## Render and delivery
Resumable ~5s segments on absolute timeline; validate each segment;
ffmpeg assembly; `scripts/verify.py file.mp4 --duration 60 --width 1080
--height 1920 --fps 60` must pass (duration/res/fps/frame count/audio).
Playable encode <~50MB for chat. Project metrics recorded: start/end,
render duration, reuse/new asset counts, corrections.
GitHub: source/manifests/QA only, isolated directory, approval-gated
push, verify remote commit; binary GLBs have no authorized upload route
(manifest + regeneration instructions instead).

## Automation contract
User provides topic + script/duration + language (+ aspect if needed).
System then: storyboard/beat table -> asset selection/validation ->
world assembly -> ten layers -> narration sync -> segment render ->
assembly -> verification -> preserve reusable improvements.
No unlimited-usage or background guarantees claimed; checkpoints make
every stage resumable. Sequential heavy production only (shared VM).
