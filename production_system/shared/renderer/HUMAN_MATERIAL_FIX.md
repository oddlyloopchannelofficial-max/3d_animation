# Human material fix — verified 2026-12-15

Root causes of pink legs / white hair in ModernGL rasterizer:
1. MPFB MASK modifiers (Hide helpers, Delete.<clothes>) not applied on glTF
   export -> helper skirt/tights rendered as pink dress.
2. MPFB node graphs export alphaMode=BLEND for all materials; rasterizer
   ignored texture alpha -> hair cards as white slabs.
3. Floor/wall/lights exported into character GLB.

Fix (`bake_export_human.py`):
- Evaluated-depsgraph mesh bake (MASK+SUBSURF applied, armature disabled
  during bake so rest pose + vertex groups preserved; shape keys block
  modifier_apply).
- Materials baked diffuse*tint*AO -> 1024px albedo, clean Principled rebuild.
- Alpha preserved only hair/brows/lashes; GLB post-process sets
  alphaMode=MASK alphaCutoff=0.8 (Blender 5.2 exporter emits BLEND).
- Hair albedo darkened x0.30 (cards blow out under rasterizer env light).
- Rasterizer: RGBA textures + alpha-test discard (engine2.py/hybrid_render.py).

Evidence: two_humans_fixed_1080x1920.png (male young + female middle-age,
natural skin, denim/blue clothing, dark hair), two_humans_walk_540x960.mp4.
Still 0.42-0.52 s/frame steady, walk clip 0.29 s/frame avg (uncontended).
GLBs 12MB each (local; library holds identity + pipeline).
Limitations: clothing saturation high vs Cycles; eyes bright; hair cap
close-up; expression shape keys not in baked GLB.
