# QA Report — 005 Yakhchāl: How Ancient People Made Ice in Deserts

Output: `05_How_Ancient_People_Made_Ice_In_Deserts.mp4`
Verified with ffprobe (final encode): 1080×1920, 60/1 fps, 2700 frames
counted, duration 45.000 s, H.264 yuv420p + AAC, ~25.6 MB (CRF22 re-encode
of the CRF19 master for chat playability), audio loudness −15.9 LUFS
(loudnorm). All 2700 frames genuinely rendered (no duplication/interpolation).

## Ten-layer review
1. **Shapes** — Lathe-profile domed yakhchāl (tapered drum, brick course
   rings, buttresses, vents, finial, arched doorway with wooden doors),
   underground chamber with strata section faces, tall buttressed shade
   wall south of an 11×5 m shallow basin with divider bunds, stone-lined
   water channel with sluice, domed Persian houses (parapets, arched
   doors/windows, roof beams), bent-trunk palms with segmented fronds,
   displaced-ridge mountains, dunes, pathways. No cone trees/box houses/
   pyramid mountains. Scene (t=24 s frame): 215 items, 322,646 triangles,
   230,950 vertices, 76 materials, 51 merged static items, ~7 characters.
2. **Clay** — Neutral clay previews rendered and inspected at 8/24/32 s
   before final; defects found and fixed: cutaway sectors blocking camera,
   inverted buttress caps, blown-out mountains, sparse palm fronds,
   chamber exposed in normal scenes (earth plug + platform disc winding),
   barrel robes/disc sash/halo turbans (two correction rounds).
3. **Sun** — Three coordinated lighting setups interpolated continuously:
   hot summer daylight, clear winter night (dark blue sky, stars, moon,
   lanterns; moonlight is illumination only), early winter morning with
   low SE sun. Shade wall is east–west, south of basin; morning sun
   azimuth set so the wall shadow band falls across the basin (verified
   geometrically; shadow visible on ground/basin surround, softened by
   ambient on the bright ice sheet).
4. **Color** — Procedural PBR-ish materials: mud-brick (course texture),
   sand/packed earth, stone, wood, clay, straw, fabrics. Ice is layered:
   frost-textured translucent shell + lighter core + bright edge tubes;
   not opaque blue plastic. Desert palette desaturated after preview.
5. **People** — 8+ placements of validated MPFB2 walk-cycle humans (male/
   female) with historical robes, sashes, turbans/caps/headscarves:
   carrying ice, pouring vessels, sluice keeping, night watch with
   lantern, pick harvesting on the ice, two-handed lift/carry to door,
   stacking in chamber, summer delivery + drink. Held ice is parented in
   front of chest and moves with the carrier. Limits: walk-cycle arms do
   not grip objects precisely; bending is whole-body pitch; robes hide
   legs/feet (reduces foot-slide visibility but feet are not planted
   with IK).
6. **Air** — Summer dust/heat particles, night evaporation wisps + frost
   sparkle, chamber cold mist, distance fog/atmospheric perspective,
   distant birds. Heat arrows are schematic only.
7. **Camera** — One continuous Spidercam spline journey: summer hook
   descend/push to ice (0–5), reveal + seasonal transition (5–12), low
   night close-up over freezing water with slowdown (12–21), morning
   harvest tracking carrier to door (21–28), cutaway orbit (28–38),
   summer payoff + rising wide ending (38–45). Characters/actions are
   large in frame at each beat.
8. **Educational effects** — #FFD400 selective outlines (dome ring, basin
   rim, shade-wall top, wall-thickness cut edges) preserving materials;
   orange radiative-cooling arrows rising from water; heat arrows pressing
   on dome/walls and shrinking (reduced transfer, never zero melting);
   ice sheet spreading/freezing time-compressed; labels: YAKHCHĀL,
   ICE-MAKING BASIN, SHADE WALL, RADIATIVE COOLING, ICE FORMS OVERNIGHT,
   MORNING HARVEST, THICK INSULATING WALLS, UNDERGROUND ICE STORAGE,
   REDUCED HEAT TRANSFER, STORED ICE IN SUMMER (max 2 at once).
9. **Audio/captions** — Procedural SFX (wind, birds, footsteps, channel
   water, pouring, ice-crystal ticks, pick strikes/cracks, creak,
   underground room tone, drink splash/clink), loudness-normalized.
   No suitable free Tamil TTS on this VM, so per spec: synchronized Tamil
   captions burned in (Noto Sans Tamil Bold, vertical safe area),
   timestamped narration script + UTF-8 SRT delivered for CapCut voiceover.
   No copyrighted music.
10. **Quality/render** — Preview frames inspected at 2/5/8/16/22.5/24/32/
    41/44 s + clay 8/24/32 s; contact sheet + frames extracted from final
    encode and inspected. Benchmark 0.60–0.89 s/frame by scene segment;
    full render avg 0.814 s/frame, worst 1.87 s, 2700 frames ≈ 37 min,
    checkpointed in 6 segments. One full re-render after headwear/robe fix.

## Historical accuracy
Winter production in shallow pools, radiative heat loss to clear night
sky, evaporation contribution, shade wall vs daytime sun, repeated nights
thicken ice, harvest into thick-walled domed store with underground pit,
reduced (not eliminated) heat gain, summer use. No summer-freezing magic,
no moon-causes-ice claim, no electricity/machinery, representative design
(not all yakhchāls identical). References: Encyclopaedia Iranica "Yakčāl",
Archnet site 6442, Max Fordham yakhchal physics journal.

## Assets
Reused (6): MPFB2 human male/female walk GLBs (local validated library),
env_assets displaced mountain + mountain texture, shared_prod ModernGL
pipeline (prod.py), Persian house/palm procedural patterns from project 004.
GitHub 750-asset library (branch codex-v8-studio-01) was inspected via
asset_index.json; GLBs are binary with no authorized download route into
this pipeline and carry no hero-quality approval, so hero assets were built
procedurally in code — no reuse is faked.
New/improved (14): yakhchāl dome sector system, underground chamber
section, shade wall, freezing basin, water channel, layered ice block,
ice-sheet freezing system, radiative arrows, heat arrows, historical
robe/turban/scarf set, pick tool, mud-brick texture, frost texture,
strata texture. Source: scene.py (self-contained with shared_prod).

## Honest limitations
- Stylized semi-realistic, not Zack D. Films photorealism: robe cones
  simplify bodies, hands do not precisely grip ice/tools, walk-cycle arms
  swing while carrying, palm fronds are segmented strips, brick texture
  repeats visibly at close range, mountains read pale at distance.
- Shade-wall shadow on the bright ice sheet is soft (ambient wash);
  shadow band is clearer on surrounding ground.
- No Tamil voiceover (no suitable free TTS); captions + SRT + script
  provided for CapCut.
- No camel (skipped rather than primitive); birds are distant silhouettes.
