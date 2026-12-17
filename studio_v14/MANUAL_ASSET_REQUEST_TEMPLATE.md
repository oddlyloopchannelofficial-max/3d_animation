# Manual Asset Request Template

Use ONE consolidated request per production (not per-asset messages).
Only request what the library + procedural route genuinely cannot supply
(check `asset_manager.py script --text "..."` first; gaps are flagged).
Zero-cost rule: free/CC0/original assets only, licence stated per asset.

## Template (copy, fill, send once)
```
MANUAL ASSET REQUEST — <project> — <date>
Deadline / needed for scene(s): <...>
Delivery format: GLB preferred (Y-up, metres, ground at y=0, textures
  embedded) or ZIP package (model + textures, relative paths).
  FBX/OBJ/.blend/USD also importable (OBJ = no rig/animation).
Licence requirement: CC0 or original work, commercial YouTube use,
  attribution text if required.

# | Asset | Why (script line/scene) | Spec (size m, rig/clips, style/era,
    materials/textures, close-up or background) | Library gap checked
1 | ...   | ...                     | ... | yes — no match / proxy only
...

Already covered by library/procedural (do NOT supply): <list>
```

## Consolidated Yakhchāl manual request list (current gaps)
Checked against the 750-entry index at pin ba902f3d (383/700, zero hero).
Everything not listed is covered by library candidates or procedural work
(dome, qanat channel, ice blocks, sky) — do not re-supply those.

| # | Asset | Why | Spec |
|---|---|---|---|
| 1 | Ice-harvesting tools set: shovel, pick, ice saw, basket, wooden bucket, ladder, rope coil | Harvest/carry scenes; **no tools at all in library** | Each GLB, real-world scale (shovel ~1.1 m), worn wood/iron PBR 512²+, midground quality, no rig needed |
| 2 | Turban / headscarf (wrapped cloth) | Worker headwear; library has none (shawl is only a proxy, straw hat wrong culture) | Fitted to 20-joint human head, or static mesh sized to ~0.24 m head for attachment; off-white/undyed cloth |
| 3 | True ice PBR material pack | Ice surface close-ups; MAT_027 FrostedGlass is a proxy only | BaseColor/Normal/ORM(+transmission note), 512²+, tile ~1 m, blue-white cracked ice |
| 4 | Historical Persian worker human (hero candidate) | Close-ups; library humans are modern Indian hosts re-dressed, none hero-approved | 1.65–1.75 m, 20-joint-compatible rig or Mixamo-style, Walk/Bend/Greet clips, period face/beard, robe included or separate |
| 5 | Desert night HDRI / sky | Night freezing scenes; no sky/HDRI in index | .hdr/.exr equirect 2K+, clear desert night, stars, low horizon glow (CC0) |
| 6 | Hero date palm (only if palm close-up is scripted) | Library palms v1 cartoonish up close (V12 test06) | 8–11 m, trunk/frond detail, alpha fronds, background palms already covered — skip if no close-up |
| 7 | Camel hero upgrade (only if camel close-up is scripted) | Single library camel ANM_018: texture/muzzle/feet limits | One-hump dromedary ~2.1 m at hump, Walk clip, load/saddle variant welcome; skip if midground only |

Priority order if only some can be supplied: 1 → 2 → 3 → 5 → 4 → 6/7
(only with scripted close-ups).
