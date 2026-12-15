"""Probe finger/arm bone rotation conventions numerically (no render)."""
import bpy, math
from mathutils import Vector
rig = bpy.data.objects["Human.rig"]
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='POSE')

def tip(bone):
    pb = rig.pose.bones[bone]
    bpy.context.view_layer.update()
    return rig.matrix_world @ pb.tail

def reset():
    for pb in rig.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()

# finger curl: rotate finger3-1.R (middle) around each axis, watch fingertip move toward palm (wrist)
reset()
wrist = tip("wrist.R"); base = tip("finger3-3.R")
print("WRIST", tuple(round(v,3) for v in wrist), "MIDTIP", tuple(round(v,3) for v in base),
      "dist", round((base-wrist).length,3))
for axis in range(3):
    for deg in (40, -40):
        reset()
        for seg in ("finger3-1.R", "finger3-2.R", "finger3-3.R"):
            pb = rig.pose.bones[seg]
            e = [0,0,0]; e[axis] = math.radians(deg)
            pb.rotation_euler = e
        t = tip("finger3-3.R")
        print(f"FINGER axis{axis} deg{deg} tip", tuple(round(v,3) for v in t),
              "dist2wrist", round((t-wrist).length,3))
# thumb
for axis in range(3):
    for deg in (40, -40):
        reset()
        for seg in ("finger1-1.R", "finger1-2.R", "finger1-3.R"):
            pb = rig.pose.bones[seg]
            e = [0,0,0]; e[axis] = math.radians(deg)
            pb.rotation_euler = e
        t = tip("finger1-3.R")
        print(f"THUMB axis{axis} deg{deg} tip", tuple(round(v,3) for v in t),
              "dist2wrist", round((t-wrist).length,3))
# arm raise forward: upperarm X, elbow lowerarm axes
reset(); print("WRIST rest", tuple(round(v,3) for v in tip("wrist.R")))
for bone, axis, deg in [("upperarm01.R",0,50),("upperarm01.R",0,-50),
                        ("lowerarm01.R",0,50),("lowerarm01.R",0,-50),
                        ("lowerarm01.R",2,50),("lowerarm01.R",2,-50),
                        ("wrist.R",0,40),("wrist.R",2,40)]:
    reset()
    pb = rig.pose.bones[bone]
    e=[0,0,0]; e[axis]=math.radians(deg); pb.rotation_euler=e
    print(f"ARM {bone} axis{axis} deg{deg} wrist", tuple(round(v,3) for v in tip("wrist.R")),
          "midtip", tuple(round(v,3) for v in tip("finger3-3.R")))
reset()
