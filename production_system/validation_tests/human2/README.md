# Human capabilities round 2 (V6.0, validated 2026-12-15)

Facial expressions, blink/gaze, lip-sync visemes, hand-object interaction,
character variant/consistency. Blender 5.2.5 headless, Cycles CPU.
All render times CPU-contended by parallel agents (load 2-9).

## New assets installed (zero-cost, CC0)
MPFB functional asset packs from files.makehumancommunity.org/functional/
(faceunits01.zip 258KB, visemes01.zip 180KB, visemes02.zip 131KB; CC0),
unzipped into MPFB user data
`~/.config/blender/5.2/extensions/.user/user_default/mpfb/data/`
(targets/faceunits 52 files, targets/visemes 37 files, packs/*.json).
Zips kept in `~/workspace/tools/mpfb_assets/face_packs/`.
Note: ARKit/viseme targets are NOT bundled with MPFB; packs required.
Bundled alternative: data/targets/expression/units/{caucasian,asian,african}/
classic MakeHuman expression units (mouth-corner-puller, eye-*-closure, ...).

## Face pipeline (VERIFIED WORKING)
`face_expressions.py`: FaceService.load_targets(body, load_meta_visemes=True,
load_arkit_faceunits=True) adds 67 shape keys (15 viseme_* + 52 ARKit) to
basemesh (84 total incl. macro). interpolate_targets() did NOT propagate keys
to child meshes (brows/lashes/teeth/tongue/eyes) in this build — expressions
still read correctly; teeth/tongue do not follow jaw (visible but static).
Set values on basemesh key blocks; keyframe "value" for animation.
Expressions rendered 1080x1920/24spp+denoise: face_neutral.png (632s),
face_smile.png (606s), face_surprise.png (505s). Smile/surprise read clearly.
Gaps: mesh-cap hair, smooth/waxy skin, small eyes, no wrinkle detail —
usable at explainer framing, below benchmark close-up realism.

## Blink + gaze (VERIFIED WORKING, preview)
`blink_preview.py` -> blink_preview.mp4 (432x768, 24fps, 24f/1.0s, 4spp,
764s contended) + blink_contact.png. eyeBlinkLeft/Right shape keys +
eye.L/eye.R bone rotation (Z = horizontal gaze) + slight head follow.
Defect found+fixed: character_face.blend saved with surprise active —
reset all face keys + reapply tint at script start.

## Lip sync (viseme control VERIFIED; audio-driven AVAILABLE BUT UNTESTED)
`lipsync_preview.py` -> lipsync_preview.mp4 (432x768, 24fps, 40f, 4spp,
1258s) + lipsync_contact.png (sil/aa/O/PP distinct and correct).
visemes02 = 15 Meta/Oculus visemes. MPFB FaceService.configure_lip_sync()
maps them to the Blender "Lip Sync" addon, but that addon is not updated
for Blender 5.x (per makehumancommunity docs, May 2026).
Audio-driven route (zero-cost, untested): Rhubarb Lip Sync (MIT, Linux
binary, github.com/DanielSWolf/rhubarb-lip-sync) WAV -> mouth cues A-H/X,
map A->viseme_PP, B->viseme_kk, C->viseme_E, D->viseme_aa, E->viseme_O,
F->viseme_U, G->viseme_FF, H->viseme_RR, X->viseme_sil, keyframe shape keys.
English-only recognizer; Tamil voiceover accuracy unknown — test before use.

## Hand-object interaction (VERIFIED WORKING with caveats)
`hand_cup.py` -> hand_cup.png (1080x1920/24spp, 481s) +
hand_cup_preview.mp4 (432x768, 24fps, 36f lift, 4spp, 641s) + hand_contact.png.
Measured conventions: finger curl = local X positive (all fingers+thumb);
upperarm X+ = swing forward; lowerarm X+ = elbow bend; palm faces +X for
right hand in grip pose. Cup placed from palm/finger geometry, curl scale
searched numerically (fingertip dist to cup axis 0.031-0.040 vs cup r 0.034;
mid-segments intersect cup wall slightly — min segment dist 0.009).
Cup bone-parented to wrist.R so it follows the hand.
Caveats: FK only (no IK), cup tilts with wrist during lift start (coffee
would spill), grip contact approximate not physics. Production needs
per-object curl tuning + wrist compensation to keep liquids upright.

## Character variant / consistency (VERIFIED WORKING)
`variant_character.py` -> variant_character.png (1080x1920/24spp, 231s):
middle-age female, different build/skin (middleage_african_female)/bob hair/
clothes vs original young male. Identity method: variant_identity.json
records macro dict + skin/hair/clothes asset paths; same dict regenerates
the identical character. Save one JSON per recurring character.

## Scripts
studio.py (shared lighting/camera/tint), face_expressions.py,
blink_preview.py, lipsync_preview.py, hand_cup.py, variant_character.py,
probe_bones.py, inspect.py. Blends: character_face.blend,
character_hand.blend, variant_character.blend.
