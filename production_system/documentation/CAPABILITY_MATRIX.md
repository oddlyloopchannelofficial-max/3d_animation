# Capability Matrix — V6.0 (evidence-based, 2026-12-15)

Statuses: VERIFIED WORKING / AVAILABLE BUT UNTESTED / REQUIRES MANUAL
UPLOAD / REQUIRES ADDITIONAL INSTALLATION / NOT AVAILABLE / INCOMPATIBLE.
Evidence: validation renders + scripts in production_system_v5/validation
and production_system_v6/{human,anatomy,animals,rendering}.

| Capability | Status | Evidence / limits |
|---|---|---|
| Human modelling (semi-realistic, clothed, rigged) | VERIFIED WORKING | MPFB2 Test A still 1080×1920; mesh-cap hair, smooth face, subdiv L1 max |
| Human movement (walk) | VERIFIED WORKING (preview) | Procedural FK walk, foot-slide measured; no IK planting; other motions untested |
| Human movement (pro clips, running/sitting/gestures) | REQUIRES MANUAL UPLOAD | Mixamo Adobe-ID downloads; retarget route exists (MPFB mixamo rig) |
| Facial rig / expressions | AVAILABLE BUT UNTESTED | MPFB expression units + Rigify face present, never rendered |
| Human anatomy cutaway | VERIFIED WORKING | Test C heart/lungs/ribcage + #FFD400 outline/arrow/label |
| Anatomy data, monetized-clean | AVAILABLE BUT UNTESTED | BodyParts3D CC BY 4.0 identified, not yet downloaded/organized; Z-Anatomy CC BY-SA works but ShareAlike + inner-ear NC exclusion |
| Animal modelling (dog) | VERIFIED WORKING | CC BY Labrador still, semi-realistic, no fur |
| Animal movement (quadruped walk) | VERIFIED WORKING (preview) | Real Walk clip via NLA, diagonal gait |
| Hero wild animals (wolf/lion/horse…) | REQUIRES MANUAL UPLOAD | Exact list in asset_manifests/assets.json; no account-free photoreal furred quadruped |
| Bird modelling/animation | AVAILABLE BUT UNTESTED | No bird test run; Rigify bird metarig/Rigger exist — validate before promising |
| Aquatic animation | VERIFIED WORKING (motion only) | Procedural fish undulation; model stylized, hero model still needed |
| Reptile/insect/dinosaur | AVAILABLE BUT UNTESTED | No tests run; licensed model + validation required per script |
| Mechanical visualization (macro/cutaway/exploded/annotation) | VERIFIED WORKING | Sedan, brake macro, caliper cutaway, ABS HCU exterior+cutaway |
| Environment (road/vegetation/HDRI) | VERIFIED WORKING | Environment v2: verges, instanced tufts, leaf-card trees, guardrail; volumetrics too slow |
| Cinematography (continuous camera, macro, DOF) | VERIFIED WORKING (stills/previews) | Camera helpers in shared/common.py; full-length integration pending first script |
| Sound design (procedural SFX, sync, loudness) | VERIFIED WORKING | ABS V4.0 synchronized SFX; Librosa timing; ffmpeg mixing |
| Rendering local (previews/stills/short clips) | VERIFIED WORKING | Optimized Cycles 4–8 spp+OIDN+Fast GI, est. 35–70 s/frame 1080×1920 |
| Rendering local (50 s/60 fps full video) | NOT AVAILABLE (impractical) | 33–116 h measured/extrapolated; quality must not be sacrificed |
| Rendering cloud GPU | REQUIRES ADDITIONAL INSTALLATION (account+approval) | Est. ~$1–5/video DIY RTX 4090, modelled not measured; paid test first |
| Eevee / three.js / Filament here | INCOMPATIBLE / rejected | Software rasterizers: Eevee 595.6 s/frame; three.js ~40 s/frame below quality; no GPU |
| GitHub Actions production rendering | NOT AVAILABLE (terms) | Excessive-usage/unrelated-activity clauses; small benchmarks only |
| Blender MCP | NOT AVAILABLE | Direct bpy scripting is the verified control route |
| Cross-chat persistence | VERIFIED WORKING (workspace+skills+memory); GitHub bootstrap for VM reset | See bootstrap/RESTORE.md |

## Remaining blockers

1. Full-length render route decision: cloud GPU approval (~$1–5/video +
   min deposit) or accepted longer local schedule or spec change. No
   same-day local 60 fps at benchmark quality.
2. Anatomy license decision before first monetized anatomy video:
   BodyParts3D CC BY (recommended) vs Z-Anatomy CC BY-SA obligations.
3. Hero animal/bird/aquatic models beyond dog: manual downloads.
4. Facial animation, bird flight, reptile/insect/dinosaur: unvalidated —
   run validation test before any script depends on them.
5. Commercial-use permission for Muse-generated video generally remains
   NOT VERIFIED (separate from asset licenses above).

## Round-2 update (2026-12-15 evening)
- VERIFIED WORKING: facial expressions, blink/gaze, viseme control, hand grip (caveats), character identity JSON, bird flap pipeline (low-poly), snake undulation, ant crawl + trex walk pipelines (low-poly), checkpoint/resume rendering, rasterizer skinning (dog/human pose).
- PARTIALLY VERIFIED: rasterizer production quality (semi-realistic geometry, flat lighting; human materials broken pending baking), 120-min target (contended 1.3-2.0s/f vs 1.1 target; uncontended benchmark pending).
- AVAILABLE BUT UNTESTED: audio-driven lip sync (Rhubarb route), anatomy in rasterizer.
- REJECTED: fur shell texturing as implemented, baked Cycles ground lighting (no gain), free external compute routes.
- REQUIRES MANUAL UPLOAD: hero wild animals/birds, Mixamo clips.
