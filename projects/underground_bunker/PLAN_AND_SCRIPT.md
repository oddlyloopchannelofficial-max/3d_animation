# How Do Underground Bunkers Work? — Code-Built 3D Explainer

## Production workflow (as requested)
1. **3D models first** — hatch, soil cross-section, bunker shell, rooms, beds,
   shelves, ventilation + filter, water tanks, battery rack, comms desk, ladder
   shaft, trees and field are all geometry built in code (`render_video.py`).
2. **Colours and visuals** — cel-shaded flat colours, black outlines, muted
   natural palette, blue airflow particles, cyan water, orange energy glow,
   transparent soil / X-ray cutaway, exploded wall view.
3. **Camera shoot** — one continuous cinematic camera: push-in, orbit,
   technical close-ups, interior pan, pull-up to the opening composition
   for a seamless loop.
4. **Final video** — 1080×1920, 30 fps, 60 s, **no voice, no music, no SFX**,
   no baked-in text or watermark. Add voice (Clipchamp), yellow labels and
   SFX in CapCut using the timings below.

## Voice-over script with scene timings

| Time | Script | Visual |
|---|---|---|
| 0:00–0:06 | "What actually happens inside an underground survival bunker? From the outside, it might look like nothing more than a small metal hatch in the middle of an empty field." | Countryside field, hills, trees; camera pushes in toward the metal hatch |
| 0:06–0:13 | "But underneath, there's an entirely different world." | Soil cross-section opens; whole bunker revealed; gentle orbit |
| 0:13–0:20 | "Thick reinforced concrete walls surround the structure, providing protection from external hazards." | Exploded view: concrete panels separate, steel rebar grid highlighted, then reassemble |
| 0:20–0:28 | "A specialized ventilation system draws in outside air and filters out harmful particles." | Camera to vent pipe + filter; blue airflow particles travel through pipes into rooms |
| 0:28–0:36 | "Underground water tanks provide a reserve of clean water, while backup batteries supply electricity when the main power grid fails." | Transparent water tanks with blue water; battery rack with glowing indicators |
| 0:36–0:44 | "Inside, compact rooms contain beds, emergency food supplies, communication equipment, and essential survival resources." | Interior pan; bunk beds, food shelves, comms desk highlighted in sequence |
| 0:44–0:54 | "Everything is designed to support human life when normal infrastructure becomes unavailable. But even the most advanced bunker cannot operate forever. Its survival ultimately depends on three things: clean air, water, and energy." | Full X-ray view; air, water, then energy systems glow one by one |
| 0:54–1:00 | "Without them, even the strongest underground shelter becomes nothing more than a concrete room." | Lights dim; camera rises through soil back to the opening field/hatch shot (loop) |

## Style lock
- Low-poly stylized 3D, black contour outlines, cel shading, matte colours
- Same environment, bunker geometry, colours and object placement all 60 s
- Olive grass, brown soil strata, grey concrete, steel pipes, blue water/air,
  orange technical glow
- Meaningful visual change every 2–4 seconds; no sudden camera jumps
- Clean space at top/bottom for CapCut subtitles and yellow labels

## Files
- `render_video.py` — model + colours + camera + animation + render
- `underground-bunker-explainer.mp4` — final silent video
- `README.md` — how to run and edit
