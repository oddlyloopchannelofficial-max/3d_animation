import bpy, os
bpy.ops.wm.open_mainfile(filepath=os.path.expanduser("~/workspace/3d_animation/production_system_v6/human/character_walk.blend"))
print("objects:", [(o.name,o.type) for o in bpy.data.objects][:20])
print("actions:", [a.name for a in bpy.data.actions])
out=os.path.expanduser("~/workspace/3d_animation/production_system_v6/hybrid/human_walk.glb")
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_animations=True,
                          export_apply=True, export_yup=True)
print("exported", out, os.path.getsize(out))
