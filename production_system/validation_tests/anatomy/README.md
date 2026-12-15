# Human Anatomy Visualization — V6.0 Test C

## Data source
Z-Anatomy "libre 3D atlas of anatomy" — https://github.com/Z-Anatomy/Models-of-human-anatomy
- Downloaded `Z-Anatomy.zip` (86,734,957 bytes, ~39 s) from
  https://raw.githubusercontent.com/Z-Anatomy/Models-of-human-anatomy/master/Z-Anatomy.zip
- SHA-256 `e029688545627bd0214b269e1063143abb580aad72b2c2445d6d8a9a0d9da736`
- Contains `Z-Anatomy/Startup.blend` (306,838,281 bytes uncompressed), Blender-native atlas:
  7,184 objects / 2,910 meshes / 1,944 collections. Systems: skeletal (2,218 objects),
  muscular insertions, joints, muscular, cardiovascular, lymphoid, nervous & sense organs,
  visceral, body regions. Adult male reference, ~1.79 m, Z-up, anterior = −Y.
- Verified loading in Blender 5.2.5 LTS headless (minor version-conversion warnings,
  1 dependency cycle in oesophagus curve; embedded scripts NOT executed).

## License verdict
- Z-Anatomy: **CC BY-SA 4.0** (License.txt in repo). Commercial use incl. monetized video
  permitted WITH attribution; adaptations/derivative works must be shared under CC BY-SA 4.0.
  Practical reading: a video rendering the models is an adaptation of the model data —
  safest compliance is attribution in video description/credits AND licensing the
  anatomy-derived visual material under CC BY-SA 4.0. This does not force the whole
  channel/script under SA, but the SA obligation on the adapted anatomy content is real
  and must be a conscious decision.
- Component exceptions inside the atlas: inner-ear model CC BY-NC-SA 4.0
  (University of Dundee) — NON-COMMERCIAL: exclude from monetized videos.
  Kidney model also carries a component exception per License.txt — verify before use.
- Do NOT commit the .blend/zip or extracted meshes to the public GitHub repo unless the
  repo (or that folder) is licensed CC BY-SA 4.0 with attribution. Assets kept local in
  `assets_local/` (gitignored by policy; manifest records provenance).
- Required attribution text:
  "Z-Anatomy – The libre 3D atlas of anatomy – CC BY-SA 4.0"
  "BodyParts3D – The Database Center for Life Science – CC-BY-SA 2.1 Japan"
  (authors: Kousaku Okubo, Gauthier Kervyn, Marcin Zielinski)

## Better-license alternative (recommended for production)
BodyParts3D 4.0 (the source Z-Anatomy derives from) was relicensed **CC BY 4.0**
(license page updated 2025-02-27): https://dbarchive.biosciencedbc.jp/en/bodyparts3d/download.html
- isa_BP3D_4.0_obj_99.zip 136 MB (OBJ, 99% polygon reduction), partof 62 MB.
- CC BY = commercial use + attribution, NO ShareAlike. Attribution:
  "BodyParts3D, © The Database Center for Life Science licensed under CC Attribution 4.0 International"
- Trade-off: raw OBJ organ files, no Blender organization/materials/labels; needs the
  parts list mapping. Z-Anatomy is far better organized for production; BodyParts3D is
  legally cleaner. Decision needed before first monetized anatomy video.

## Pipeline notes (verified)
- Opening the full Startup.blend takes ~60–110 s on this VM; deleting thousands of
  objects is very slow. Working route: `bpy.data.libraries.load` append of only needed
  objects (~8–72 s), then bake evaluated mesh (`new_from_object` on depsgraph-evaluated
  object + matrix_world) — REQUIRED because ribs/cartilage use mirror modifiers and
  parent transforms; raw mesh data places left/right ribs overlapped and offset.
- Atlas objects may carry hide_render — clear it after append.
- Heart is 4 chamber meshes (Left/Right atrium, Left/Right ventricle) + Pulmonary trunk;
  no single "Heart" mesh, no pericardium, no coronary arteries as separate meshes,
  aorta only as label marker (.j) in this extraction set. Lungs = 5 lobe meshes.
  No skin surface mesh in Z-Anatomy (use MPFB2/MakeHuman body for skin shell if needed).
- Materials in atlas are viewport-oriented; production assigns own Principled materials.

## Test C render
`render_test_c.py` — ribcage (ghosted bone alpha 0.34) + translucent lung lobes +
solid heart chambers, fresnel-rim #FFD400 outline shells (heart material preserved),
3D yellow arrow, "HEART" label plate. Cycles CPU, AgX, denoise.
- Preview 540×960 16spp; final 1080×1920 32spp: `test_c_anatomy_cutaway.png`

## Missing / manual needs
- Skin shell: none in Z-Anatomy → MPFB2 body or BodyParts3D skin.
- Coronary vessels, aorta arch mesh, vena cava: not in extracted set (check
  cardiovascular collection deeper / BodyParts3D).
- Brain/nerves/vessels/muscles/digestive: present in atlas collections, untested.
- Female anatomy: not in Z-Anatomy (male only).
