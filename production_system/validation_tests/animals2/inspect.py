import bpy, sys, os
for path in sys.argv[sys.argv.index('--')+1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    print('===', os.path.basename(path))
    for o in bpy.data.objects:
        info = o.type
        if o.type == 'MESH':
            info += f" verts={len(o.data.vertices)} mats={[m.name if m else None for m in o.data.materials]}"
        if o.type == 'ARMATURE':
            info += f" bones={len(o.data.bones)}"
        print(' ', o.name, info, 'dims', tuple(round(d,2) for d in o.dimensions))
    for a in bpy.data.actions:
        print('  ACTION', a.name, 'range', tuple(a.frame_range))
