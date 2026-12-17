# V14 Visual Improvements + Validation TEST01–18

Date: 2026-12-17. Renderer: V12 renderer_v3 (ModernGL, PCF/AO/DOF/#FFD400
outline) imported read-only; new code `v14_tests.py` in this folder.
All clips 3.000s / 1080x1920 / 60fps / 180 frames, silent, no text except
TEST17 labels. Previews inspected before clip render (preview-inspect-correct
loop: 3 rounds). No invented scores; verdicts from inspected stills.
Overview: `previews/overview_01-18.png`; per-test `previews/test_NN/contact_sheet.png`;
before/after: `previews/before_after_01/05/09/10/12.png`.

## Improvements made vs V12
- Environment (was FAIL): env4 ridged noise-displaced mountain ranges (not
  cones), dune fields, curved-trunk drooping-frond palms, terrain variation,
  rocks/vegetation/path, FG/MG/BG haze. TEST10/11.
- Human: low cap replaces tall chef-like turban; lighter brown short beard;
  closer portrait framing; walk/run/turn/sit/bend presets; carry IK grip.
  Foot contact measured: stance toe y = 0.0101 m constant over 1.2s walk
  cycle, swing toe peak 0.0538 m (`foot_contact.json`) — no sink/float in
  joint data; visual slide not fully excluded.
- Camel: camel_v4 fur material (woven texture replaced), muzzle overlay
  (split lip/nostrils), pacing gait re-phase, root speed matched to measured
  0.59 m/s; V12 belly-hung matka removed.
- Dog/bird: real GLBs (afk_dog Walk/Trot, afk_bird Flap) with plain-material
  override (atlas texture produced red/blue patches in this loader).
- Fish: no fish GLB in library — procedural body/tail-wag/fins/bubbles.
- Architecture: arch4 small-course adobe (0.28x0.09 m bricks vs V12 large
  blocks), string courses, buttresses, voussoir arch, vents, plinth.
- Ice/water: ice4 irregular chamfered displaced block, frost cap, internal
  crack planes + bubbles; growing irregular sheet over rippled water.
- Lighting: 7 presets (day/sunrise/sunset/night/indoor/macro/underground)
  sliced in one clip. V12 TEST08 AO/shadow PASS evidence reused, not rerendered.
- Spidercam wide->macro with DOF focus pull + nonlinear slow-mo middle.
- Cutaway: clip-plane sweep revealing ice pit/stacked ice (inner shell clip
  fixed in V14 scene assembly).
- Mechanical: 3 meshing gears (ratio-correct counter-rotation) + crank rod +
  piston pump + pipe/tank, procedural.
- Labels/arrows/#FFD400 outline on carried ice (TEST17 only text).
- Multi-character: 2 walkers (1 carrying) + gesturing receiver + dog + camel.

## Per-test verdicts (from inspected previews)
| Test | Verdict | Defects remaining |
|---|---|---|
| 01 Portrait | PASS_WITH_LIMITS | Cap fixes chef turban; beard still mask-like solid, robe weave texture strong, arms stiff A-pose |
| 02 Walk/run/turn/sit | PASS_WITH_LIMITS | Poses read; run arm swing exaggerated, sit transition partial at preview t, empty desert FG |
| 03 Lift/carry | PASS_WITH_LIMITS | Carry grip contact good; bend-to-lift jump cut at 1.0s (no continuous lift), block large vs torso |
| 04 Clothing bend/walk | PASS_WITH_LIMITS | Robe/tunic length difference clear, no tearing seen; bend shallow, white trousers stark, weave texture |
| 05 Camel walk | PASS_WITH_LIMITS | One hump, pacing, muzzle better, no woven texture; body pale/washed, black shoe-like feet remain, legs stiff |
| 06 Dog walk/trot | PASS_WITH_LIMITS | Real rigged Labrador gait reads; plain tan material (texture atlas broken in loader), no fur |
| 07 Bird flight | PASS_WITH_LIMITS | Flap cycle + flight path + shadow; plain brown material, wings stiff, small in frame |
| 08 Fish swim | FAIL (quality) | Motion/bubbles work but body is cartoon-primitive ellipsoid; not semi-realistic. Needs real fish asset |
| 09 Architecture | PASS_WITH_LIMITS | Small bricks, dome/buttress/arch read; plaster band very pale, windcatcher small in frame |
| 10 Desert environment | PASS_WITH_LIMITS | Ridged mountains not cones, palms improved, FG/MG/BG + haze; mountains pale/sandy, human small |
| 11 Mountains/vegetation | PASS_WITH_LIMITS | Layered ridges + shrubs/rocks/palms; vegetation sparse/card-like close, terrain sandy not green |
| 12 Ice/water macro | PASS_WITH_LIMITS | Irregular translucent block + frost/cracks, sheet grows, water ripples; block still boxy, sheet edge bright |
| 13 Lighting presets | PASS_WITH_LIMITS | 7 presets distinct incl night/indoor/underground walls; preset cuts abrupt (by design), macro similar to day |
| 14 Spidercam/DOF/slow-mo | PASS_WITH_LIMITS | Continuous wide->macro->reveal, DOF pull, slow-mo segment; mid-frame subject small |
| 15 Cutaway | PASS_WITH_LIMITS | Sweep reveals pit + stacked ice + beams; interior dark, section edge hard |
| 16 Mechanical gears/pump | PASS_WITH_LIMITS | Gears mesh/counter-rotate, piston follows crank; flat-shaded primitive, no belt/valves detail |
| 17 Outline/arrows/labels | PASS_WITH_LIMITS | Yellow arrow + outline on ice; labels small, dome dominates frame |
| 18 Multi-character | PASS_WITH_LIMITS | 3 humans + dog + camel interact in one shot; spacing loose, camel pale |

## Capability evidence Q21-48 (summary)
Human portrait/walk/run/turn/sit/bend/lift/carry/clothing: demonstrated
PWL. Camel/dog/bird: demonstrated PWL; fish: FAIL quality (procedural only).
Architecture/environment/mountains/vegetation: PWL (env FAIL->PWL).
Ice/water macro: PWL. Lighting presets + AO/shadow (V12 PASS reused): PWL/PASS.
Spidercam/DOF/slow-mo, cutaway, mechanical, outline/labels, multi-character:
demonstrated PWL. Zero HERO assets still; nothing here is hero-approved.

## Render times / clips
See `clip_report.json` (mean render s/frame per test, wall totals) and
ffprobe table appended after encode. Preview wall times ~0.5-2.8 s/frame
(contention from parallel workstreams noted; sequential within this task).

## ffprobe verification (2026-12-17)
All 18 clips: 1080x1920, 60/1 fps, 180 frames, 3.000s, no audio stream.
Mean render s/frame (clip logs): T01 1.54, T02 1.44, T03 1.71, T04 1.18,
T05 1.28, T06 1.16, T07 1.23, T08 0.86, T09 1.97, T10 1.90, T11 1.18,
T12 1.33, T13 1.60, T14 2.13, T15 1.84, T16 0.75, T17 1.61, T18 1.51.
Note: a parallel V13-hero clip render from another workstream contended
for CPU during T01-T14 (this task rendered sequentially itself); first
render process was SIGTERM-killed after T13, resumed T14-18 from saved
frames. Total wall ~2h05 incl. previews.
Clips: ~/workspace/your_files/V14_TEST_01..18_*.mp4 (1.1-3.8 MB each).
