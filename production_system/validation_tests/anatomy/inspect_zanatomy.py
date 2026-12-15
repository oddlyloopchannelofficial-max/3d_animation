import bpy, collections
print("BLEND VERSION objects:", len(bpy.data.objects), "meshes:", len(bpy.data.meshes), "collections:", len(bpy.data.collections))
def walk(c, depth=0):
    n = len(c.objects)
    print("  "*depth + f"[{c.name}] direct_objects={n} children={len(c.children)}")
    for ch in c.children:
        walk(ch, depth+1)
walk(bpy.context.scene.collection)
# name search
for kw in ["Heart","Lung","Rib","Sternum","Skin","Thorax","Diaphragm","Trachea","Aorta"]:
    hits=[o.name for o in bpy.data.objects if kw.lower() in o.name.lower()]
    print(kw, len(hits), hits[:12])
