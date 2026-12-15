# V5 research notes — repo review + asset libraries (2026-12-15)

## tahseen-javed/zack-d-films-blender — adapt principles, do not install/copy

- No LICENSE file: default copyright. Principles in our own words only; never
  copy SKILL.md/CLAUDE.md text or kit code.
- Clean sampled code; no telemetry/keys/curl|bash. Strip: author's personal
  directives (token budgets, Roman Urdu, Windows paths, hide-internals rule),
  DAZ character parts (restrictive license, contradicts CC0 rule), GitHub
  Actions delivery model unless user consciously chooses it.
- Adopt: asset-library consistency backbone (build once as collection, instance
  everywhere, derived damage states), look key still + manifest, Poly Haven CC0
  PBR fetch into Principled BSDF with CREDITS logging, emissive annotation
  grammar + compositor glare (user's yellow instead of their green), in-camera
  zooms/shakes, camera-per-shot timeline markers, 1.0-1.6 s shot grammar with
  macro + top-down cutaway set pieces, ghost/X-ray shader, render-economics
  discipline (benchmark first, draft profile, PNG sequence resume, chunking),
  voice-first word-timing, loudnorm -12 LUFS, QC probe/blackdetect gate,
  reproducibility contract (build scripts + asset ids), honest capability framing.
- Measured render economics (author, 4 vCPU, 1080x1920 Cycles CPU):
  32 spp+denoise 61 s/frame, 16 spp ~40 s, 8 spp ~25.5 s; Eevee headless
  111 s/frame (slower, no GPU). 50 s native 60 fps = 3000 frames = ~21-51 h
  on one machine of this class. Validation stills/short clips feasible;
  full videos need chunked parallel rendering (e.g. GitHub Actions) or
  accepted compromises. User requires native 60 fps: no interpolation shortcut
  without their explicit change.

## Asset libraries (verified live 2026-12-15)

- Poly Haven (CC0, keyless API api.polyhaven.com, named User-Agent required):
  1003 HDRIs, 876 textures, 522 prop models. No hero vehicle/brake parts.
  Verified download: sunny_country_road 2k EXR + asphalt_03 2k PBR set, MD5 ok.
- ambientCG (CC0, keyless API): 2062 materials, 440 HDRIs, 34 models.
- Blendkit ex-BlenderKit: 24k free models, Royalty Free/CC0 per asset, addon +
  account, GUI-oriented, no public API. Human-in-loop only; trademark check
  on branded vehicles.
- Blender MCP (reviewed 2026-12-14): unavailable as MCP here (no GUI session,
  arbitrary code exec, telemetry default-on, GPL-3.0). Direct headless
  `blender -b --python` scripting is the control route; verify by execution.

## Blender acquisition (2026-12-15)

- download.blender.org and mirror.blender.org return 403 to this VM.
- bpy PyPI: no cp312 wheel (VM Python 3.12.3).
- apt fallback: Blender 4.0.2 (Ubuntu noble universe).
- Route used: official mirror ftp.nluug.nl, Blender 5.2.5 LTS linux-x64
  tar.xz + published SHA-256 verification.
