"""Build semi-realistic human character with MPFB2 (headless bpy).

Character: young adult male, athletic, casual suit + shoes, short hair.
Assets: MakeHuman system assets CC0 pack at ~/workspace/tools/mpfb_assets/system_assets
Saves character.blend next to this script. Run:
  blender -b --python build_character.py
"""
import bpy, importlib, sys, os

bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")

def dynamic_import(pkg, key):
    for amod in sys.modules:
        if amod.endswith(pkg):
            m = importlib.import_module(amod)
            return getattr(m, key)
    raise ValueError(pkg)

HumanService = dynamic_import("mpfb.services.humanservice", "HumanService")
TargetService = dynamic_import("mpfb.services.targetservice", "TargetService")
HumanObjectProperties = dynamic_import("mpfb.entities.objectproperties", "HumanObjectProperties")

ASSETS = os.path.expanduser("~/workspace/tools/mpfb_assets/system_assets")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "character.blend")

# clean scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()

macro = TargetService.get_default_macro_info_dict()
macro.update({"gender": 0.0, "age": 0.35, "muscle": 0.72, "weight": 0.45,
              "height": 0.55, "proportions": 0.5})
macro["race"] = {"asian": 0.6, "caucasian": 0.4, "african": 0.0}

basemesh = HumanService.create_human(macro_detail_dict=macro)
print("BASEMESH", basemesh.name, len(basemesh.data.vertices), "verts")

# skin
skin = os.path.join(ASSETS, "skins/young_asian_male/young_asian_male.mhmat")
HumanService.set_character_skin(skin, basemesh, skin_type="MAKESKIN")

# rig BEFORE assets so clothes/hair get skinned (set_up_rigging needs existing rig)
rig = HumanService.add_builtin_rig(basemesh, "default")
print("RIG", rig.name if rig else None)

def add(rel, atype):
    path = os.path.join(ASSETS, rel)
    if not os.path.exists(path):
        print("MISSING", path); return None
    obj = HumanService.add_mhclo_asset(path, basemesh, asset_type=atype)
    print("ADDED", atype, obj.name if obj else None)
    return obj

add("eyes/low-poly/low-poly.mhclo", "Eyes")
add("eyebrows/eyebrow001/eyebrow001.mhclo", "Eyebrows")
add("eyelashes/eyelashes01/eyelashes01.mhclo", "Eyelashes")
add("teeth/teeth_base/teeth_base.mhclo", "Teeth")
add("tongue/tongue01/tongue01.mhclo", "Tongue")
add("hair/short01/short01.mhclo", "Hair")
add("clothes/male_casualsuit01/male_casualsuit01.mhclo", "Clothes")
add("clothes/shoes01/shoes01.mhclo", "Clothes")

if rig:
    print("BONES", len(rig.data.bones))
for obj in bpy.data.objects:
    if obj.type == 'MESH':
        print("SKINCHECK", obj.name, [m.type for m in obj.modifiers], len(obj.vertex_groups))

# subdivision for render smoothness on body + clothes
# body only: MPFB assets already carry their own subdiv
sub = basemesh.modifiers.new("Subdiv", 'SUBSURF')
sub.levels = 1
sub.render_levels = 2

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", OUT)
for obj in bpy.data.objects:
    print("OBJ", obj.name, obj.type)
