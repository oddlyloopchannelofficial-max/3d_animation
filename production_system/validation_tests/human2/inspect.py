import bpy, sys
print("EXT_USER", bpy.utils.extension_path_user("bl_ext.user_default.mpfb"))
for o in bpy.data.objects:
    sk = []
    if o.type=='MESH' and o.data.shape_keys:
        sk = [k.name for k in o.data.shape_keys.key_blocks]
    print("OBJ", o.name, o.type, "loc", tuple(round(v,3) for v in o.location), "dims", tuple(round(v,3) for v in o.dimensions), "shapekeys", sk[:10], len(sk))
rig = bpy.data.objects.get("Human.rig")
if rig:
    names=[b.name for b in rig.data.bones]
    print("BONES", len(names))
    print("FACEBONES", [n for n in names if any(k in n.lower() for k in ('eye','jaw','mouth','brow','lid','head','neck'))])
    print("HANDBONES", [n for n in names if any(k in n.lower() for k in ('finger','thumb','wrist','hand'))][:60])
    for bn in ("head","neck01","wrist.L","wrist.R","upperarm01.L","lowerarm01.L"):
        b=rig.data.bones.get(bn)
        if b: print("BONEPOS", bn, tuple(round(v,3) for v in b.head_local), tuple(round(v,3) for v in b.tail_local))
