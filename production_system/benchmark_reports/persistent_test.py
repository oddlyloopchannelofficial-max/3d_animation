import bpy, os, sys, time
VAL=os.path.expanduser("~/workspace/3d_animation/production_system_v5/validation")
sys.path.insert(0,VAL)
src=open(os.path.join(VAL,"build_01_vehicle.py")).read()
exec(src[:src.index("here =")])
sc=bpy.context.scene; cy=sc.cycles
sc.render.resolution_x,sc.render.resolution_y=540,960
cy.samples=8; cy.use_adaptive_sampling=True; cy.adaptive_threshold=0.01
cy.max_bounces=4; cy.diffuse_bounces=2; cy.glossy_bounces=2
cy.transmission_bounces=2; cy.volume_bounces=0; cy.transparent_max_bounces=4
cam=sc.camera
cam.location=(7.7,4.05,1.55); cam.keyframe_insert("location",frame=1)
cam.location=(7.3,4.4,1.7); cam.keyframe_insert("location",frame=3)
sc.frame_start,sc.frame_end=1,3
sc.render.image_settings.file_format="PNG"
for persist in (False,True):
    sc.render.use_persistent_data=persist
    sc.render.filepath=os.path.expanduser(
      f"~/workspace/3d_animation/production_system_v6/rendering/results/persist_{int(persist)}_")
    t0=time.time(); bpy.ops.render.render(animation=True)
    print(f"PERSIST {persist} total3 {time.time()-t0:.1f}s")
