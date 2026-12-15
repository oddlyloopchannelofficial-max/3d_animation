"""Test: character consistency / parametric range — second character variant.
Older female, different build/skin/hair/clothes. Identity = saved macro dict
(JSON written next to output) so the same character can be regenerated exactly.
Usage: blender -b --python variant_character.py -- [preview|final]
"""
import bpy, sys, os, importlib, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import studio
mode = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "preview"
HERE = os.path.dirname(os.path.abspath(__file__))
t0 = time.time()

bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
def dynamic_import(pkg, key):
    for amod in sys.modules:
        if amod.endswith(pkg):
            return getattr(importlib.import_module(amod), key)
    raise ValueError(pkg)
HumanService = dynamic_import("mpfb.services.humanservice", "HumanService")
TargetService = dynamic_import("mpfb.services.targetservice", "TargetService")

ASSETS = os.path.expanduser("~/workspace/tools/mpfb_assets/system_assets")
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete()

# identity record: everything needed to regenerate this exact character
IDENTITY = {
    "name": "variant_female_middleage",
    "macro": {"gender": 1.0, "age": 0.62, "muscle": 0.32, "weight": 0.58,
              "height": 0.42, "proportions": 0.5,
              "race": {"asian": 0.0, "caucasian": 0.55, "african": 0.45}},
    "skin": "skins/middleage_african_female/middleage_african_female.mhmat",
    "hair": "hair/bob02/bob02.mhclo",
    "clothes": ["clothes/female_casualsuit02/female_casualsuit02.mhclo",
                "clothes/shoes02/shoes02.mhclo"],
}
with open(os.path.join(HERE, "variant_identity.json"), "w") as f:
    json.dump(IDENTITY, f, indent=2)

macro = TargetService.get_default_macro_info_dict()
macro.update({k: v for k, v in IDENTITY["macro"].items() if k != "race"})
macro["race"] = IDENTITY["macro"]["race"]
basemesh = HumanService.create_human(macro_detail_dict=macro)
print("BASEMESH", basemesh.name, len(basemesh.data.vertices))
HumanService.set_character_skin(os.path.join(ASSETS, IDENTITY["skin"]),
                                basemesh, skin_type="MAKESKIN")
rig = HumanService.add_builtin_rig(basemesh, "default")  # rig BEFORE assets
def add(rel, atype):
    path = os.path.join(ASSETS, rel)
    if not os.path.exists(path):
        print("MISSING", path); return
    obj = HumanService.add_mhclo_asset(path, basemesh, asset_type=atype)
    print("ADDED", atype, obj.name if obj else None)
add("eyes/low-poly/low-poly.mhclo", "Eyes")
add("eyebrows/eyebrow001/eyebrow001.mhclo", "Eyebrows")
add("eyelashes/eyelashes01/eyelashes01.mhclo", "Eyelashes")
add("teeth/teeth_base/teeth_base.mhclo", "Teeth")
add("tongue/tongue01/tongue01.mhclo", "Tongue")
add(IDENTITY["hair"], "Hair")
for c in IDENTITY["clothes"]:
    add(c, "Clothes")
sub = basemesh.modifiers.new("Subdiv", 'SUBSURF')
sub.levels = 1; sub.render_levels = 1

studio.arms_down(rig)
studio.tint("Human.bob02", (0.20, 0.14, 0.10))
studio.tint("Human.eyebrow001", (0.20, 0.15, 0.12))
studio.studio()
studio.camera((1.0, -3.1, 1.18), (0, 0, 0.88), lens=55)
if mode == "preview":
    scene = studio.render_setup(540, 960, 12)
    out = os.path.join(HERE, "variant_preview.png")
else:
    scene = studio.render_setup(1080, 1920, 24)
    out = os.path.join(HERE, "variant_character.png")
scene.render.filepath = out
bpy.ops.render.render(write_still=True)
print("RENDERED", out, "%.1fs" % (time.time() - t0))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "variant_character.blend"))
