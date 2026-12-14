# Tornado Truck — Code-Built 3D Explainer

## Concept
One hero object, one continuous transformation. A normal red pickup is upgraded
step by step until it can stay in place inside a violent tornado. Every upgrade
solves one problem and creates the next problem, so the viewer keeps watching.

This is an original script and model inspired by the *format* of the reference
(problem → solution → new problem), not a copy of its wording or artwork.

## Format
- Vertical 9:16, rendered 720 × 1280, 24 fps, 60 seconds
- Flat cartoon colour, thick dark outlines, simple readable shapes
- Same truck model, same farm-road set for the whole video (perfect consistency)
- Camera: slow orbit, push-in on details, pull-back for the final test
- Big yellow label for each upgrade; white captions with black outline at bottom
- No voice baked in: add voiceover + SFX in CapCut/Clipchamp using the timings below

## Visual rules
1. One clear idea per scene. The spoken line and the picture say the same thing.
2. Upgrades physically arrive: panels fly in, wheels drop in, spikes drive down.
3. Colour meaning: red = normal/vulnerable, steel grey = armour, yellow = key label,
   blue-grey = storm, green = safe/final state.
4. Camera never jumps. It orbits or zooms so the truck feels like one real 3D object.

## Script and scene plan

| Time | Voiceover script | Visual (3D scene) | Camera | Label |
|---|---|---|---|---|
| 0:00–0:05 | "This pickup is about to sit inside a tornado. First, it needs armour." | Red pickup on farm road; steel plates fly in and lock onto the body | Orbit left → right | TORNADO TRUCK |
| 0:05–0:10 | "But flying wood hits like bullets, and thin metal folds like a crushed can." | Debris streaks slam into the side; a thin panel dents and shakes | Push-in on side panel | IMPACT! |
| 0:10–0:15 | "A steel cage spreads every impact, then thick plates lock over the body." | Tube cage builds around cab and bed; heavy plates cover it | Orbit to front 3/4 | STEEL CAGE |
| 0:15–0:20 | "Glass is the weak point, so layered bulletproof windows replace it." | Three transparent layers stack into the window frame | Close-up on window | LAYERED WINDOWS |
| 0:20–0:25 | "Now the driver can barely see, so a roof camera becomes the truck's eyes." | Camera turret rises on the roof and rotates, view cone sweeping | Tilt up to roof | ROOF CAMERA |
| 0:25–0:30 | "All that steel makes it incredibly heavy, and the normal engine struggles." | Truck sinks on its suspension; downward weight arrows; wheels strain | Low angle | TOO HEAVY |
| 0:30–0:35 | "A stronger tuned engine gives it the power to move again." | Power gauge fills; exhaust puffs; truck rolls forward | Side tracking | ×2 POWER |
| 0:35–0:40 | "A third axle spreads the load across six wheels." | Third axle and wheel pair drop in behind the cab | Orbit to rear 3/4 | 6 WHEELS |
| 0:40–0:45 | "But wind can still get underneath and flip it like an umbrella." | Wind arrows rush under the body; truck tilts and lifts on one side | Slight Dutch tilt | LIFT DANGER |
| 0:45–0:50 | "So the body drops flat, and side skirts seal the gap." | Suspension lowers the body; skirts unfold to the road | Low side view | SIDE SKIRTS |
| 0:50–0:55 | "Four ground spikes bite into the earth and hold it in place." | Spikes drive down from the chassis into the soil | Push-in low | ANCHOR SPIKES |
| 0:55–1:00 | "Now a 250-mile-per-hour tornado can rage around it — and the truck stays put." | Tornado cone and orbiting debris behind the truck; truck does not move | Pull-back, final hold | 250 MPH TEST |

Full script word count: about 140 words ≈ 60 seconds at a fast explainer pace.

## 3D model parts (all built in code)
- Pickup: extruded body profile, cab, bed, nose, chassis, doors, handles, lights, grille
- Wheels: tyre, hub, spokes; third axle added at 0:35
- Armour: side plates with rivets, roof plates, nose plate, steel tube cage
- Layered windows, roof camera turret with lens and view cone
- Side skirts, four anchor spikes
- Set: road, grass, fence, hay bales, barn, storm clouds, rain, tornado cone, debris

## Sound design notes (for CapCut)
- Whoosh on every panel flying in; metallic clank when it locks
- Thuds + wood cracks at 0:05–0:10; glass layers: soft clicks
- Engine strain at 0:25, deep rev at 0:30
- Wind rising from 0:40, full tornado roar 0:55, cut to silence on "stays put"

## Files
- `render_video.py` — model, colours, camera, animation, captions, render
- `tornado-truck-explainer.mp4` — rendered video
- This plan can be pushed to GitHub with the code once a repo is selected.
