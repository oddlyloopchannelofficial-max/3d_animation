"""Character V3 (V12 studio) — one unified character system.

Replaces the two divergent V2 systems (HumanV2 for quality tests, weaker
person() robe-cone for V11) with a single builder on glb_loader_v3 +
renderer_v3, per HUMAN_CLOTHING_AUDIT.md §4 priority order:

 1. Materials resolved BY NAME/ROLE (female-GLB index bug fixed at the
    loader level; extended here for library humans: Complexion/Cotton/
    Twill/Veshti/Sclera/Iris/Pupil). Teeth/tongue always hidden.
 2. pose() returns joint world MATRICES; headwear/beard/sash follow them.
 3. Palms-up carry via analytic two-bone IK (not fixed quaternions):
    palm targets under the block, forearm roll + wrist orientation so
    palm normals point up, finger curl on MPFB2, block size parameterised,
    contact maintained across walk bob (targets + block follow pelvis).
 4. Skinned Persian robe/tunic via shared-pose retarget on library hosts
    (skeletons measured identical — see clothing_v3.garment_fit_report);
    procedural fold tunic V3 fallback (MPFB2 route / forced).
 5. Headwear/beard sized from measured head bounds, head-matrix oriented.
 6. Face-texture correction hook (detect + blur-patch inpaint cheek mark).
 7. Stride measured from the walk clip; scene speed derived from it;
    ground-contact check; foot-slide estimate.
 8. Pose presets (lift/bend/pour/drinking/idle) as rig-independent
    world-space bone deltas + IK hand targets, blendable.
 9. Variation: height, skin tone, clothing/headwear colours, hair/beard
    style+colour, seed.

Rigs supported (auto-detected by joint names):
 - "library": HUM_IND_001/002 (20 joints, Walk/Greet/Inspect/Bend/Observe)
 - "mpfb":    MPFB2 baked humans (163 joints incl. fingers, 1 s walk)

Forward is +Z, up +Y, character's left +X in local space (both rigs).
items(pos, rot_y, ...) places the character; rot_y=0 faces +Z.

No rendering happens here; this module only builds renderer_v3 Items.
"""
from __future__ import annotations

import math
import os
import re
import sys
from dataclasses import dataclass, field

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_STUDIO = os.path.dirname(_HERE)
_REPO = os.path.dirname(_STUDIO)
for _p in (_HERE, os.path.join(_STUDIO, "renderer"),
           os.path.join(_STUDIO, "asset_import"),
           os.path.join(_STUDIO, "clothing")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from renderer_v3 import Item, Material, TextureRef  # noqa: E402
from glb_loader_v3 import (apply_material_roles, classify_human_materials,  # noqa: E402
                           load_glb_v3, slerp, trs_matrix)
import clothing_v3 as clo  # noqa: E402
import hero_human_v4 as hv4  # noqa: E402  (V13 hero correction helpers)

# --------------------------------------------------------------------- sources
SOURCES = {
    "library_001": os.path.join(
        _STUDIO, "asset_import/imported_yakhchal/HUM_IND_001.glb"),
    "library_002": os.path.join(
        _STUDIO, "asset_import/imported_yakhchal/HUM_IND_002.glb"),
    "mpfb_male": os.path.join(
        _REPO, "production_system_v6/human_fixed/human_male_young_walk.glb"),
    "mpfb_female": os.path.join(
        _REPO,
        "production_system_v6/human_fixed/human_female_middleage_walk.glb"),
}
GARMENTS = {
    "persian_robe": os.path.join(
        _STUDIO, "asset_import/imported_yakhchal/"
        "CLO_039_Historical_Persian_robe.glb"),
    "persian_tunic": os.path.join(
        _STUDIO, "asset_import/imported_yakhchal/"
        "CLO_040_Historical_Persian_tunic.glb"),
}
# Default standing heights (m). MPFB male GLB is baked at 1.457 m (V2 used
# scale 1.16); library hosts are true-size (1.737 / 1.606 m).
DEFAULT_HEIGHTS = {"mpfb_male": 1.70, "mpfb_female": 1.68,
                   "library_001": 1.737, "library_002": 1.606}

# Canonical joint -> rig joint name. Canonical names are the public API
# (overrides, presets, IK, clothing all speak canonical).
RIG_LIBRARY = {
    "root": "root", "pelvis": "pelvis", "spine_low": "spine-3",
    "chest": "spine-1", "neck": "neck", "head": "head",
    "shoulder_L": "l-shoulder", "elbow_L": "l-elbow", "wrist_L": "l-hand",
    "shoulder_R": "r-shoulder", "elbow_R": "r-elbow", "wrist_R": "r-hand",
    "hip_L": "l-upper-leg", "knee_L": "l-knee", "ankle_L": "l-ankle",
    "toe_L": "l-foot-2",
    "hip_R": "r-upper-leg", "knee_R": "r-knee", "ankle_R": "r-ankle",
    "toe_R": "r-foot-2",
}
RIG_MPFB = {
    "root": "root", "pelvis": "spine05", "spine_low": "spine03",
    "chest": "spine01", "neck": "neck01", "head": "head",
    "shoulder_L": "upperarm01.L", "elbow_L": "lowerarm01.L",
    "wrist_L": "wrist.L",
    "shoulder_R": "upperarm01.R", "elbow_R": "lowerarm01.R",
    "wrist_R": "wrist.R",
    "hip_L": "upperleg01.L", "knee_L": "lowerleg01.L", "ankle_L": "foot.L",
    "toe_L": "toe1-1.L",
    "hip_R": "upperleg01.R", "knee_R": "lowerleg01.R", "ankle_R": "foot.R",
    "toe_R": "toe1-1.R",
    "clavicle_L": "clavicle.L", "clavicle_R": "clavicle.R",
}
# Garment (library skeleton) joint -> MPFB joint, for delta retarget only.
GARMENT_TO_MPFB = {
    "root": "root", "pelvis": "spine05", "spine-3": "spine03",
    "spine-1": "spine01", "neck": "neck01", "head": "head",
    "l-shoulder": "upperarm01.L", "l-elbow": "lowerarm01.L",
    "l-hand": "wrist.L", "r-shoulder": "upperarm01.R",
    "r-elbow": "lowerarm01.R", "r-hand": "wrist.R",
    "l-upper-leg": "upperleg01.L", "l-knee": "lowerleg01.L",
    "l-ankle": "foot.L", "l-foot-2": "toe1-1.L",
    "r-upper-leg": "upperleg01.R", "r-knee": "lowerleg01.R",
    "r-ankle": "foot.R", "r-foot-2": "toe1-1.R",
}

CLIP_ALIASES = {"walk": ("Walk", "Human.rigAction"),
                "observe": ("Observe",), "greet": ("Greet",),
                "inspect": ("Inspect",), "bend": ("Bend",),
                "rest": (None,)}

SKIN_TONES = {  # albedo multipliers (linear-ish tints applied to texture)
    "deep": (0.52, 0.40, 0.34), "brown": (0.72, 0.58, 0.50),
    "medium": (0.88, 0.76, 0.68), "light": (1.05, 0.98, 0.92),
    "native": (1.0, 1.0, 1.0),
}

_ASSET_CACHE = {}


def _load(path):
    path = os.path.abspath(path)
    if path not in _ASSET_CACHE:
        _ASSET_CACHE[path] = load_glb_v3(path)
    return _ASSET_CACHE[path]


# --------------------------------------------------------------------- quat math
def quat_axis(axis, angle):
    a = np.asarray(axis, float)
    a = a / max(np.linalg.norm(a), 1e-12)
    return np.array([a[0] * math.sin(angle / 2), a[1] * math.sin(angle / 2),
                     a[2] * math.sin(angle / 2), math.cos(angle / 2)])


def quat_mul(a, b):
    x1, y1, z1, w1 = a
    x2, y2, z2, w2 = b
    return np.array([w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
                     w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
                     w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
                     w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2])


def quat_conj(q):
    return np.array([-q[0], -q[1], -q[2], q[3]])


def quat_from_R(R):
    R = np.asarray(R, float)
    tr = np.trace(R)
    if tr > 0:
        s = math.sqrt(tr + 1) * 2
        q = np.array([(R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s,
                      (R[1, 0] - R[0, 1]) / s, s / 4])
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = math.sqrt(1 + R[0, 0] - R[1, 1] - R[2, 2]) * 2
        q = np.array([s / 4, (R[0, 1] + R[1, 0]) / s,
                      (R[0, 2] + R[2, 0]) / s, (R[2, 1] - R[1, 2]) / s])
    elif R[1, 1] > R[2, 2]:
        s = math.sqrt(1 + R[1, 1] - R[0, 0] - R[2, 2]) * 2
        q = np.array([(R[0, 1] + R[1, 0]) / s, s / 4,
                      (R[1, 2] + R[2, 1]) / s, (R[0, 2] - R[2, 0]) / s])
    else:
        s = math.sqrt(1 + R[2, 2] - R[0, 0] - R[1, 1]) * 2
        q = np.array([(R[0, 2] + R[2, 0]) / s, (R[1, 2] + R[2, 1]) / s,
                      s / 4, (R[1, 0] - R[0, 1]) / s])
    return q / max(np.linalg.norm(q), 1e-12)


def R_from_quat(q):
    return trs_matrix((0, 0, 0), q, (1, 1, 1))[:3, :3]


def _norm(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


def _rot_axis_angle(axis, angle):
    return R_from_quat(quat_axis(axis, angle))


def _align_R(from_dir, to_dir):
    """Shortest-arc rotation matrix taking unit from_dir to unit to_dir."""
    f, t = _norm(from_dir), _norm(to_dir)
    d = float(np.dot(f, t))
    if d > 0.99999:
        return np.eye(3)
    if d < -0.99999:
        axis = _norm(np.cross(f, (0, 1, 0))) \
            if abs(f[1]) < 0.9 else _norm(np.cross(f, (1, 0, 0)))
        return _rot_axis_angle(axis, math.pi)
    axis = _norm(np.cross(f, t))
    return _rot_axis_angle(axis, math.acos(max(-1, min(1, d))))


# --------------------------------------------------------------------- IK
def two_bone_ik(root_pos, target, len1, len2, pole_dir):
    """Analytic two-bone IK. Returns dict with elbow/wrist positions.

    wrist is clamped to reach (len1+len2, keeping a small bend reserve);
    `extension` = |target-root|/(len1+len2) (>1 means unreachable);
    elbow placed in the plane spanned by the root->target axis and
    pole_dir (elbow offset toward pole_dir).
    """
    root = np.asarray(root_pos, float)
    tgt = np.asarray(target, float)
    to_tgt = tgt - root
    dist = np.linalg.norm(to_tgt)
    max_reach = (len1 + len2) * 0.999
    min_reach = abs(len1 - len2) * 1.001 + 1e-6
    clamped = min(max(dist, min_reach), max_reach)
    axis = to_tgt / dist if dist > 1e-9 else np.array([0.0, 0, 1])
    wrist = root + axis * clamped
    # law of cosines: distance from root along axis to elbow plane
    a = (len1 ** 2 - len2 ** 2 + clamped ** 2) / (2 * clamped)
    h = math.sqrt(max(len1 ** 2 - a ** 2, 0.0))
    pole = np.asarray(pole_dir, float)
    pole = pole - axis * np.dot(pole, axis)
    if np.linalg.norm(pole) < 1e-9:
        pole = np.array([0.0, -1, 0]) - axis * (-axis[1])
    pole = _norm(pole)
    elbow = root + axis * a + pole * h
    return {"elbow": elbow, "wrist": wrist, "reachable": dist <= max_reach,
            "extension": dist / max(len1 + len2, 1e-9),
            "target_error": float(np.linalg.norm(wrist - tgt))}


# --------------------------------------------------------------------- face texture
def _box_blur(img, radius):
    return clo._blur2d(img, radius)


def detect_cheek_mark(texture_array, region=None, threshold=0.16):
    """Detect a dark blotch (cheek mark) in a skin texture array.

    region: (u0, v0, u1, v1) normalised UV box to search (default whole).
    Method: residual = luminance - large-radius blur luminance; mark
    pixels are residual < -threshold * local luminance. Returns report
    dict with score (fraction of region marked), bbox in px, mask.
    Pure array math — testable without rendering.
    """
    arr = np.asarray(texture_array)
    if arr.ndim != 3 or arr.shape[2] < 3:
        raise ValueError("texture_array must be HxWx3/4")
    H, W = arr.shape[:2]
    if region is None:
        x0, y0, x1, y1 = 0, 0, W, H
    else:
        u0, v0, u1, v1 = region
        x0, x1 = int(u0 * W), int(u1 * W)
        y0, y1 = int(v0 * H), int(v1 * H)
    crop = arr[y0:y1, x0:x1, :3].astype(np.float64) / 255.0
    lum = crop @ np.array([0.299, 0.587, 0.114])
    radius = max(4, min(crop.shape[:2]) // 12)
    base = _box_blur(lum, radius)
    residual = lum - base
    mask = residual < -threshold * np.maximum(base, 0.08)
    # clean isolated specks: keep pixels whose neighbourhood is also marked
    density = _box_blur(mask.astype(np.float64), 2)
    mask = mask & (density > 0.25)
    ys, xs = np.nonzero(mask)
    bbox = None
    if len(xs):
        bbox = (int(xs.min() + x0), int(ys.min() + y0),
                int(xs.max() + x0), int(ys.max() + y0))
    return {"score": float(mask.mean()), "marked_px": int(mask.sum()),
            "bbox_px": bbox, "mask": mask, "region_px": (x0, y0, x1, y1),
            "residual_min": float(residual.min()) if residual.size else 0.0}


def repair_skin_texture(texture_array, region=None, threshold=0.16,
                        strength=1.0):
    """Inpainting-ish blur-patch repair of a cheek mark.

    Marked pixels are replaced by the large-radius blurred base colour
    plus a fraction of the original high-frequency detail, feathered by a
    blurred mask — the mark's colour/relief goes, skin grain stays.
    Returns (new_uint8_array, report). Input is not modified.
    """
    arr = np.asarray(texture_array)
    report = detect_cheek_mark(arr, region=region, threshold=threshold)
    out = arr.astype(np.float64).copy()
    if report["marked_px"] == 0:
        report["repaired"] = False
        return arr.copy(), report
    x0, y0, x1, y1 = report["region_px"]
    crop = out[y0:y1, x0:x1, :3] / 255.0
    # Base colour by masked normalised convolution: blur only UNmarked
    # pixels (a plain blur is contaminated by the mark itself and the
    # patch stays dark — measured in unit test). Large radius so the
    # estimate comes from surrounding clean skin.
    keep = (~report["mask"]).astype(np.float64)[..., None]
    radius = max(8, min(crop.shape[:2]) // 4)
    denom = np.maximum(_box_blur(keep, radius), 1e-6)
    base = _box_blur(crop * keep, radius) / denom
    detail = crop - _box_blur(crop, 2)
    patched = base + detail * 0.15
    # Dilate the detected core: thresholding only catches the darkest
    # centre of a soft blotch, the ring around it must be patched too.
    dilate_r = max(4, min(crop.shape[:2]) // 14)
    feather = np.clip(_box_blur(report["mask"].astype(np.float64), dilate_r)
                      * 2.2, 0, 1)[..., None] * strength
    out[y0:y1, x0:x1, :3] = (crop * (1 - feather)
                             + patched * feather) * 255.0
    report["repaired"] = True
    return np.clip(out, 0, 255).astype(np.uint8), report


# --------------------------------------------------------------------- spec
@dataclass
class CharacterSpec:
    source: str = "library_001"        # key in SOURCES or a GLB path
    height_m: float = None             # None -> DEFAULT_HEIGHTS/native
    width_scale: float = 1.0           # non-uniform bulk (x/z)
    skin_tone: object = "native"       # SKIN_TONES key or (r,g,b) multiplier
    clothing: str = "persian_robe"     # persian_robe|persian_tunic|
                                       # procedural|default|none
    garment_mode: str = "auto"         # auto|shared|delta|procedural
    garment_inflate_m: float = 0.004   # anti-poke-through normal offset
    robe_color: tuple = (52, 74, 104)
    sash_color: tuple = (146, 52, 44)
    trouser_color: tuple = (198, 180, 148)
    headwear: str = "turban"           # turban|scarf|cap|None
    headwear_color: tuple = (216, 204, 178)
    beard: str = "full"                # full|short|long|None
    beard_color: tuple = (46, 32, 24)
    hair_color: tuple = (36, 26, 18)
    hide_hair_under_headwear: bool = True
    hide_suit_under_tunic: bool = False  # MPFB male body prim has NO legs
    # (suit prim is torso+legs); hiding it leaves gaps. Default keeps it
    # retextured as an under-layer. Library bodies are complete, so their
    # default clothes are always hidden when dressed.
    face_correction: bool = True       # V4: default ON — with no
    # face_region it runs the safe global skin cleanup (low-frequency
    # blotch/seam compression, hero_human_v4.clean_skin_texture); with a
    # face_region it runs the targeted cheek-mark inpaint instead.
    face_region: tuple = None          # (u0,v0,u1,v1) UV box for the mark
    skin_cleanup_strength: float = 0.55
    face_detail: bool = True           # eyelid crescents (+ brow/lip
    # overlays only where the asset lacks those prims), landmark-placed
    seed: int = 1


@dataclass
class CarrySpec:
    """Ice-block carry parameters (character-local metres, at mean pelvis
    height; actual targets follow walk bob so contact is maintained)."""
    block_w: float = 0.52
    block_h: float = 0.36
    block_d: float = 0.40
    bottom_y: float = None             # None -> pelvis_mean_y + 0.10
    forward: float = 0.36              # block centre z
    inset: float = 0.075               # palm inset from block sides
    palm_drop: float = 0.018           # palm plane below block bottom
    bob_follow: float = 1.0
    lean: float = 0.09                 # spine load-lean (rad)
    finger_curl: float = 0.85          # 0..1 (MPFB fingers only)
    finger_spread: float = 1.0         # V4 per-finger spread scale
    thumb_oppose: float = 0.7          # V4 thumb opposition 0..1


# --------------------------------------------------------------------- character
class CharacterV3:
    def __init__(self, spec=None, **kw):
        self.spec = spec or CharacterSpec(**kw)
        sp = self.spec
        path = SOURCES.get(sp.source, sp.source)
        self.asset = _load(path)
        self.warnings = list(self.asset.warnings)
        names = set(self.asset.node_names)
        if "l-shoulder" in names:
            self.rig_name, self.rig = "library", dict(RIG_LIBRARY)
        elif "upperarm01.L" in names:
            self.rig_name, self.rig = "mpfb", dict(RIG_MPFB)
        else:
            raise ValueError(f"{path}: unrecognised human rig "
                             f"(joints: {sorted(names)[:8]}...)")
        self.roles = self._classify_roles()
        self.native_height = self._measure_height()
        target = sp.height_m or DEFAULT_HEIGHTS.get(sp.source,
                                                    self.native_height)
        self.scale = target / self.native_height
        self.height_m = target
        self.body_scale = target / 1.70     # clothing radii reference
        self.head_bounds = clo.measure_head_bounds(
            self.asset, self.rig["head"],
            {self.roles[r] for r in ("body",) if r in self.roles})
        self.palm_axes = {side: self._measure_palm_axis(side)
                          for side in ("L", "R")}
        self._garment_asset = None
        self.garment_mode_used = None
        self.garment_fit = None
        self._setup_garment()
        self.materials, self.hidden = self._build_materials()
        self.garment_materials = self._build_garment_materials()
        self.cloth_mats = {
            "robe": clo.fabric_material(
                f"robe_{sp.seed}", sp.robe_color, seed=sp.seed,
                trim_rgb=(150, 118, 76)),
            "sash": clo.fabric_material(
                f"sash_{sp.seed}", sp.sash_color, seed=sp.seed + 2),
            "trouser": clo.fabric_material(
                f"trouser_{sp.seed}", sp.trouser_color, seed=sp.seed + 4),
            "headwear": clo.fabric_material(
                f"headwear_{sp.seed}", sp.headwear_color, seed=sp.seed + 6),
            "beard": clo.hair_material(
                "beard", sp.beard_color, seed=sp.seed + 8),
        }
        self.face_report = None
        if sp.face_correction:
            self._apply_face_correction()
        # V4 face landmarks + overlay meshes (built once, head-local)
        self.face_landmarks = hv4.measure_face_landmarks(
            self.asset, self.roles, self.head_bounds)
        self._face_overlay = {}
        if sp.face_detail:
            parts = hv4.face_overlay_parts(self.face_landmarks,
                                           self.head_bounds)
            # overlay colour from measured median skin tone when the
            # cleanup measured one (MPFB bake), else from the tint
            median = (self.face_report or {}).get("median_skin_rgb")
            if median and (self.face_report or {}).get(
                    "warm_px_frac", 0) > 0.05:
                base = (np.array(median, float) / 255.0) ** 2.2
                base = base * np.array(self._skin_tint(), float)
            else:
                base = np.array(self._skin_tint(), float) \
                    * np.array([0.42, 0.26, 0.18])
            skin_shadow = Material(
                color=tuple(base * 0.72), roughness=0.62,
                translucency=0.10, name="eyelid_v4")
            lip_mat = Material(
                color=tuple(base * np.array([1.05, 0.45, 0.42])),
                roughness=0.48, clearcoat=0.25, translucency=0.10,
                name="lips_v4")
            brow_mat = clo.hair_material("brow_v4", sp.hair_color,
                                         seed=sp.seed + 12)
            for kind, mat in (("eyelid", skin_shadow), ("brow", brow_mat),
                              ("lips", lip_mat)):
                if parts[kind]:
                    self._face_overlay[kind] = (
                        clo._merge(parts[kind], f"face_{kind}_v4"), mat)
        # limb measurements from rest pose (gait / sit / leg IK)
        rest = clo.rest_world_matrices(self.asset)
        def _rp(canonical):
            return rest[self._joint(canonical)][:3, 3]
        self.limb_lengths = {}
        for side in ("L", "R"):
            self.limb_lengths[f"thigh_{side}"] = float(
                np.linalg.norm(_rp(f"knee_{side}") - _rp(f"hip_{side}")))
            self.limb_lengths[f"shin_{side}"] = float(
                np.linalg.norm(_rp(f"ankle_{side}") - _rp(f"knee_{side}")))
            self.limb_lengths[f"ankle_h_{side}"] = float(
                _rp(f"ankle_{side}")[1])
        self._prim_keep_cache = {}
        self._pose_cache = {}
        self._walk_info = None

    # ---------------------------------------------------------- setup
    def _classify_roles(self):
        """Material roles by name — loader classifier + library extensions."""
        roles = classify_human_materials(self.asset)
        extra = {
            "default_clothes": r"cotton|twill|veshti|woven border",
            "sclera": r"sclera", "iris": r"iris", "pupil": r"pupil",
            "ears": r"ears",
        }
        claimed = set(roles.values())
        for role, pat in extra.items():
            if role in roles:
                continue
            for name in self.asset.material_names:
                if name not in claimed and re.search(pat, name, re.I):
                    roles[role] = name
                    claimed.add(name)
                    break
        # library default clothes are several materials: collect all
        dc = [n for n in self.asset.material_names
              if re.search(r"cotton|twill|veshti|woven border", n, re.I)]
        if dc:
            roles["default_clothes_all"] = dc
        return roles

    def _measure_height(self):
        pts = [p["pos"] for p in self.asset.skinned_prims]
        allp = np.vstack(pts)
        return float(allp[:, 1].max() - allp[:, 1].min())

    def _measure_palm_axis(self, side):
        """Palm normal + finger direction in wrist-local space, from PCA of
        hand-weighted body verts. Hand is flat: smallest PCA axis = palm
        normal; largest = finger direction. Signs: palm faces down/back at
        rest, fingers point away from wrist."""
        joint = self.rig[f"wrist_{side}"]
        rest = clo.rest_world_matrices(self.asset)
        wrist_m = rest[joint]
        R_rest = wrist_m[:3, :3] / np.maximum(
            np.linalg.norm(wrist_m[:3, :3], axis=0), 1e-12)
        # Preferred: finger-joint anatomy (MPFB2). Lateral = thumb->pinky,
        # finger dir = wrist->middle fingertip; palm normal sign flips by
        # side (mirror rig). Verified against rest geometry in unit tests
        # via palms-up carry result.
        thumb, pinky = f"finger1-1.{side}", f"finger5-1.{side}"
        fingertip = f"finger3-3.{side}"
        if thumb in rest and pinky in rest and fingertip in rest:
            lateral = rest[pinky][:3, 3] - rest[thumb][:3, 3]
            finger_world = _norm(rest[fingertip][:3, 3] - wrist_m[:3, 3])
            palm_world = _norm(np.cross(lateral, finger_world))
            if side == "R":
                palm_world = -palm_world
            return {"palm_local": R_rest.T @ palm_world,
                    "finger_local": R_rest.T @ finger_world,
                    "measured": True, "method": "finger_joints"}
        # Fallback: PCA of hand-weighted body verts (library rig, no
        # fingers). Weight > 0.3 (hand verts rarely exceed 0.6 there).
        # Palm sign: palms face inward+down at rest on both rigs.
        skin = self.asset.g.skins[0]
        joint_names = [self.asset.node_names[j] for j in skin.joints]
        ji = joint_names.index(joint)
        body_name = self.roles.get("body")
        pts = []
        for prim in self.asset.skinned_prims:
            mat_name = (self.asset.material_names[prim["material"]]
                        if prim["material"] is not None else "")
            if body_name and mat_name != body_name:
                continue
            w = np.zeros(len(prim["pos"]))
            for k in range(4):
                m = prim["jidx"][:, k] == ji
                w[m] = np.maximum(w[m], prim["jw"][m, k])
            sel = w > 0.3
            if sel.sum() > 20:
                pts.append(prim["pos"][sel])
        if not pts:
            return {"palm_local": np.array([0.0, -1, 0]),
                    "finger_local": np.array([0.0, 0, 1]),
                    "measured": False}
        p = np.vstack(pts)
        centroid = p.mean(axis=0)
        cov = np.cov((p - centroid).T)
        evals, evecs = np.linalg.eigh(cov)     # ascending
        palm_world = evecs[:, 0]
        finger_world = evecs[:, 2]
        sign_x = 1.0 if side == "L" else -1.0
        if np.dot(palm_world, (-sign_x * 0.7, -0.7, -0.2)) < 0:
            palm_world = -palm_world
        if np.dot(finger_world, centroid - wrist_m[:3, 3]) < 0:
            finger_world = -finger_world
        return {"palm_local": R_rest.T @ palm_world,
                "finger_local": R_rest.T @ finger_world,
                "measured": True, "method": "pca",
                "vert_count": int(len(p))}

    def _setup_garment(self):
        sp = self.spec
        if sp.clothing not in GARMENTS:
            self.garment_mode_used = ("procedural"
                                      if sp.clothing == "procedural"
                                      else sp.clothing)
            return
        self._garment_asset = _load(GARMENTS[sp.clothing])
        self.garment_fit = clo.garment_fit_report(self._garment_asset,
                                                  self.asset)
        mode = sp.garment_mode
        if mode == "auto":
            if self.garment_fit["shared_pose_ok"]:
                mode = "shared"
            else:
                # Mismatched rig (MPFB2): delta retarget is approximate and
                # garment proportions differ; procedural tunic is the
                # designed fallback (audit §4). Force with garment_mode.
                mode = "procedural"
                self.warnings.append(
                    f"{sp.clothing} skeleton does not match {self.rig_name} "
                    f"rig (fit={self.garment_fit}); using procedural tunic "
                    "fallback (garment_mode='delta' to force retarget)")
        self.garment_mode_used = mode

    def _skin_tint(self):
        t = self.spec.skin_tone
        if isinstance(t, str):
            return SKIN_TONES[t]
        return tuple(t)

    def _build_materials(self):
        """(materials_by_name, hidden_names) with role retunes. Copies —
        the shared asset's canonical materials are never mutated."""
        sp = self.spec
        mats = {n: m.copy() for n, m in self.asset.materials_by_name.items()}
        hidden = set()
        for role in ("teeth", "tongue"):
            if role in self.roles:
                hidden.add(self.roles[role])
        # skin retune (audit §4: bump <=0.03 — V2 0.12 turned the cheek
        # mark into relief; translucency <=0.12)
        if "body" in self.roles:
            skin = mats[self.roles["body"]]
            tint = np.array(self._skin_tint(), float)
            skin.color = tuple(np.array(skin.color, float) * tint)
            skin.roughness = 0.52
            # V4: pore detail via a weak albedo-independent normal map
            # (cannot amplify a cheek mark the way luminance bump did);
            # bump_strength 0 because the shader skips bump when a
            # normal texture is present. Wrap-lighting translucency
            # stays at the audit cap 0.12 (subsurface-like terminator).
            skin.normal_texture = clo.fab4.skin_normal_texture(
                f"skin_{sp.seed}", seed=sp.seed + 14)
            skin.normal_strength = 0.35
            skin.bump_strength = 0.0
            skin.translucency = 0.12
            skin.spec_boost = 0.9
            skin.fresnel_strength = 0.9
            skin.reflect_strength = 0.7
        for role in ("lips", "ears", "nails"):
            if role in self.roles:
                m = mats[self.roles[role]]
                m.bump_strength = 0.0
                if role == "lips":
                    m.roughness = 0.46
                    m.clearcoat = 0.3
                    m.translucency = 0.10
                elif role == "ears":
                    m.roughness = 0.58
                    m.translucency = 0.18   # backlit ear glow
                else:
                    m.roughness = 0.42
                    m.clearcoat = 0.35
                    m.translucency = 0.05
        if "eyes" in self.roles:      # MPFB low-poly eye prim
            mats[self.roles["eyes"]] = Material(
                color="#241610", roughness=0.14, spec_boost=1.8,
                clearcoat=0.6, name=self.roles["eyes"])
        # V4 eye materials: sclera was tan (0.745,0.666,0.56 linear);
        # whiten it, gloss iris/pupil with clearcoat (wet eye).
        if "sclera" in self.roles:
            m = mats[self.roles["sclera"]]
            m.color = (0.82, 0.80, 0.76)
            m.roughness = 0.22
            m.clearcoat = 0.5
            m.spec_boost = 1.5
        if "iris" in self.roles:
            m = mats[self.roles["iris"]]
            m.roughness = 0.12
            m.clearcoat = 0.7
            m.spec_boost = 1.7
        if "pupil" in self.roles:
            m = mats[self.roles["pupil"]]
            m.color = (0.004, 0.003, 0.003)
            m.roughness = 0.10
            m.clearcoat = 0.7
            m.spec_boost = 1.7
        for role in ("brows", "lashes"):
            if role in self.roles:
                m = mats[self.roles[role]]
                m.roughness = 0.92
                m.bump_strength = 0.0
                m.color = tuple(np.array(m.color, float) * 0.55)
        if "hair" in self.roles:
            hair = mats[self.roles["hair"]]
            hair.texture = clo.hair_texture(
                f"hair_{sp.seed}", sp.hair_color, seed=sp.seed + 10)
            hair.normal_texture = clo.fab4.hair_normal_texture(
                f"hair_{sp.seed}", seed=sp.seed + 10)
            hair.normal_strength = 0.8
            hair.color = (1, 1, 1)
            hair.roughness = 0.92
            hair.bump_strength = 0.0
            # V4: do NOT hide the hair material under headwear — on the
            # library rig the brow strips share this material, so hiding
            # it erased the brows (face defect). Scalp prims are filtered
            # per-prim in pose_local (_prim_filter); brow strips stay.
        if "brows" in self.roles:
            mats[self.roles["brows"]].roughness = 0.9
        # default clothes: hidden under garment/procedural dress (kills the
        # V2 double-layer poke-through); kept only for clothing='default'
        dressed = self.garment_mode_used in ("shared", "delta",
                                             "procedural")
        if dressed:
            if "suit" in self.roles and (self.rig_name != "mpfb"
                                         or sp.hide_suit_under_tunic):
                hidden.add(self.roles["suit"])
            for n in self.roles.get("default_clothes_all", []):
                # Twill prim IS the legs on library hosts (measured
                # 2026-12-16 preview: hiding it leaves detached feet
                # below a tunic hem). Keep it, retextured as trousers
                # below; hide only shirt/veshti/woven layers.
                keep_legs = "twill" in n.lower() or (
                    "veshti" in n.lower()
                    and sp.clothing != "persian_robe")
                if not keep_legs:
                    hidden.add(n)
        if "suit" in self.roles and self.roles["suit"] not in hidden:
            suit = mats[self.roles["suit"]]
            suit.texture = clo.fabric_texture(
                f"suit_{sp.seed}", sp.robe_color, seed=sp.seed + 1)
            suit.normal_texture = clo.fab4.fabric_normal_texture(
                f"suit_{sp.seed}", seed=sp.seed + 1)
            suit.normal_strength = 0.6
            suit.bump_strength = 0.0
            suit.color = (1, 1, 1)
            suit.roughness = 0.94
        for n in self.roles.get("default_clothes_all", []):
            if ("twill" in n.lower() or "veshti" in n.lower()) \
                    and n not in hidden:
                tr = mats[n]
                tr.texture = clo.fabric_texture(
                    f"trouser_{sp.seed}", sp.trouser_color,
                    seed=sp.seed + 4)
                tr.normal_texture = clo.fab4.fabric_normal_texture(
                    f"trouser_{sp.seed}", seed=sp.seed + 4)
                tr.normal_strength = 0.6
                tr.color = (1, 1, 1); tr.roughness = 0.94
                tr.bump_strength = 0.0
        if "shoes" in self.roles:
            shoes = mats[self.roles["shoes"]]
            shoes.color = tuple(np.array(shoes.color) * 0.55
                                + np.array([0.16, 0.09, 0.04]))
            shoes.roughness = 0.85
        return mats, frozenset(hidden)

    def _build_garment_materials(self):
        if self._garment_asset is None:
            return None
        sp = self.spec
        mats = {}
        base = np.array(sp.robe_color, float) / 255.0
        # linear-ish tint multipliers over the authored weave texture
        tint = tuple(np.power(base, 2.2) * 2.4)
        for m in self._garment_asset.materials:
            mm = m.copy()
            lname = m.name.lower()
            if "weave" in lname or "lining" in lname:
                # authored weave is saturated blue/teal; a tint multiplier
                # cannot re-hue it (round2 robe rendered near-black).
                # Replace with woven fabric texture in robe_color.
                mm.texture = clo.fabric_texture(
                    f"garment_{sp.seed}_{sp.clothing}", sp.robe_color,
                    seed=sp.seed + 20, trim_rgb=(150, 118, 76))
                mm.normal_texture = clo.fab4.fabric_normal_texture(
                    f"garment_{sp.seed}_{sp.clothing}", seed=sp.seed + 20)
                mm.normal_strength = 0.65
                mm.color = (1, 1, 1)
                mm.roughness = 0.92
                mm.bump_strength = 0.0
                mm.translucency = 0.06
                mm.double_sided = True
            elif "edging" in lname:
                mm.color = (0.52, 0.42, 0.32); mm.roughness = 0.8
            elif "piping" in lname:
                mm.roughness = 0.85
            mats[m.name] = mm
        return mats

    def _apply_face_correction(self):
        """V4 skin cleanup on COPIES of body/lips/ears albedo.

        With spec.face_region: targeted cheek-mark inpaint (old hook).
        Without: global low-frequency blotch/seam compression
        (hero_human_v4.clean_skin_texture) — safe by construction, so
        it is now default-on. Small tiled textures (<256 px, library
        128 px Complexion) get a milder strength so the tile pattern
        is not washed out."""
        if "body" not in self.roles:
            self.face_report = {"repaired": False, "reason": "no body role"}
            return
        reports = {}
        for role in ("body", "lips", "ears"):
            if role not in self.roles:
                continue
            mat = self.materials[self.roles[role]]
            tex = mat.texture
            if tex is None or getattr(tex, "array", None) is None:
                continue
            if self.spec.face_region is not None and role == "body":
                fixed, report = repair_skin_texture(
                    tex.array, region=self.spec.face_region)
                report = {k: v for k, v in report.items() if k != "mask"}
                changed = bool(report.get("repaired"))
            else:
                strength = self.spec.skin_cleanup_strength
                if min(tex.array.shape[:2]) < 256:
                    strength *= 0.45
                fixed, report = hv4.clean_skin_texture(
                    tex.array, strength=strength)
                changed = strength > 0
                report["repaired"] = changed
            reports[role] = report
            if changed:
                mat.texture = TextureRef(
                    name=tex.name + ":skinfix_v4", array=fixed,
                    wrap_s=tex.wrap_s, wrap_t=tex.wrap_t, srgb=tex.srgb)
        self.face_report = reports.get("body", {"repaired": False})
        self.face_report["roles"] = reports

    def _prim_filter(self, asset, prim, mat_name):
        """Per-prim keep filter for body skinning (V4).

        Under turban/scarf, hide scalp-hair prims but KEEP brow strips
        that share the Hair material on the library rig (thin wide
        prims near eye height). MPFB2 scalp hair is one tall prim and
        brows are a separate material, so this also does the right
        thing there."""
        sp = self.spec
        if mat_name != self.roles.get("hair"):
            return True
        if sp.headwear not in ("turban", "scarf") \
                or not sp.hide_hair_under_headwear:
            return True
        pos = prim["pos"]
        lo, hi = pos.min(axis=0), pos.max(axis=0)
        key = (mat_name, tuple(np.round(lo, 3)), tuple(np.round(hi, 3)))
        if key not in self._prim_keep_cache:
            size = hi - lo
            is_brow_strip = size[1] < 0.02 and size[0] > 0.02
            self._prim_keep_cache[key] = bool(is_brow_strip)
        return self._prim_keep_cache[key]

    # ---------------------------------------------------------- pose core
    def resolve_clip(self, clip):
        if clip is None:
            return None
        if clip in self.asset.clips:
            return clip
        for cand in CLIP_ALIASES.get(str(clip).lower(), ()):
            if cand is None or cand in self.asset.clips:
                return cand
        raise KeyError(f"clip {clip!r} not in {self.spec.source}; "
                       f"available: {sorted(self.asset.clips)}")

    def _sample_trs(self, clip, t):
        trs = {name: [v[0].copy(), v[1].copy(), v[2].copy()]
               for name, v in
               ((self.asset.node_names[i], self.asset.base_trs[i])
                for i in range(len(self.asset.node_names)))}
        if clip:
            anim = self.asset.clips[clip]
            tt = t % anim.duration if anim.duration > 0 else 0.0
            for track in anim.tracks:
                slot = {"translation": 0, "rotation": 1,
                        "scale": 2}[track.path]
                trs[self.asset.node_names[track.node]][slot] = \
                    np.asarray(track.sample(tt), float)
        return trs

    def _world(self, trs):
        world = {}

        def compute(name):
            if name not in world:
                local = trs_matrix(*trs[name])
                pi = self.asset.parents.get(self.asset.node_by_name[name])
                if pi is not None:
                    world[name] = compute(self.asset.node_names[pi]) @ local
                else:
                    world[name] = local
            return world[name]

        for name in self.asset.node_names:
            compute(name)
        return world

    def _joint(self, canonical_or_name):
        return self.rig.get(canonical_or_name, canonical_or_name)

    def _set_world_rotation(self, trs, joint_name, R_desired):
        """Set a joint's local quaternion so its world rotation = R_desired
        (parent world rotation accounted; bone scale assumed ~uniform)."""
        world = self._world(trs)
        pi = self.asset.parents.get(self.asset.node_by_name[joint_name])
        if pi is not None:
            R_parent = world[self.asset.node_names[pi]][:3, :3]
            R_parent = R_parent / np.maximum(
                np.linalg.norm(R_parent, axis=0), 1e-12)
        else:
            R_parent = np.eye(3)
        R_local = R_parent.T @ R_desired
        trs[joint_name][1] = quat_from_R(R_local)

    def _world_delta(self, trs, canonical, axis, angle):
        """Premultiply a joint's world rotation by axis/angle (character
        space) — rig-independent preset primitive."""
        if abs(angle) < 1e-9:
            return
        joint = self._joint(canonical)
        if joint not in trs:
            return
        world = self._world(trs)
        R = world[joint][:3, :3]
        R = R / np.maximum(np.linalg.norm(R, axis=0), 1e-12)
        self._set_world_rotation(trs, joint,
                                 _rot_axis_angle(axis, angle) @ R)

    def _apply_overrides(self, trs, overrides):
        """overrides: {canonical_or_joint: (quat, blend) absolute local |
        {"mode": "abs"|"delta_local"|"world_delta", "quat"/"axis"+"angle",
          "blend": f, "trans": vec}}"""
        for key, ov in (overrides or {}).items():
            joint = self._joint(key)
            if joint not in trs:
                self.warnings.append(f"override for unknown joint {key!r}")
                continue
            if isinstance(ov, dict):
                mode = ov.get("mode", "abs")
                blend = ov.get("blend", 1.0)
                if mode == "world_delta":
                    self._world_delta(trs, key, ov["axis"],
                                      ov["angle"] * blend)
                elif mode == "delta_local":
                    q = quat_axis(ov["axis"], ov["angle"] * blend) \
                        if "axis" in ov else ov["quat"]
                    trs[joint][1] = quat_mul(q, trs[joint][1])
                else:
                    trs[joint][1] = slerp(trs[joint][1],
                                          np.asarray(ov["quat"], float),
                                          blend)
                if "trans" in ov:
                    trs[joint][0] = trs[joint][0] + np.asarray(ov["trans"],
                                                               float)
            else:
                quat, blend = ov
                trs[joint][1] = slerp(trs[joint][1],
                                      np.asarray(quat, float), blend)

    # ---------------------------------------------------------- IK arms
    def _solve_arm_ik(self, trs, side, wrist_target, pole_dir,
                      palm_up=False, finger_dir=None):
        """Two-bone IK for one arm + optional palms-up roll. Mutates trs.
        Returns info dict (elbow/wrist achieved, palm normal, extension)."""
        sh = self._joint(f"shoulder_{side}")
        el = self._joint(f"elbow_{side}")
        wr = self._joint(f"wrist_{side}")
        world = self._world(trs)
        p_sh = world[sh][:3, 3]
        p_el = world[el][:3, 3]
        p_wr = world[wr][:3, 3]
        len1 = np.linalg.norm(p_el - p_sh)
        len2 = np.linalg.norm(p_wr - p_el)
        sol = two_bone_ik(p_sh, wrist_target, len1, len2, pole_dir)
        # --- upper arm: align direction + twist to bend plane
        d1_cur, d1_des = _norm(p_el - p_sh), _norm(sol["elbow"] - p_sh)
        d2_des = _norm(sol["wrist"] - sol["elbow"])
        R_sh = world[sh][:3, :3]
        R_sh = R_sh / np.maximum(np.linalg.norm(R_sh, axis=0), 1e-12)
        R_align = _align_R(d1_cur, d1_des)
        n_cur = _norm(np.cross(d1_cur, _norm(p_wr - p_el)))
        n_des = _norm(np.cross(d1_des, d2_des))
        if np.linalg.norm(n_cur) > 0.1 and np.linalg.norm(n_des) > 0.1:
            n_rot = R_align @ n_cur
            # twist about d1_des from n_rot to n_des
            cos_a = max(-1, min(1, float(np.dot(n_rot, n_des))))
            sin_a = float(np.dot(d1_des, np.cross(n_rot, n_des)))
            R_twist = _rot_axis_angle(d1_des, math.atan2(sin_a, cos_a))
            R_align = R_twist @ R_align
        self._set_world_rotation(trs, sh, R_align @ R_sh)
        # --- forearm: align to wrist target
        world = self._world(trs)
        p_el2, p_wr2 = world[el][:3, 3], world[wr][:3, 3]
        R_el = world[el][:3, :3]
        R_el = R_el / np.maximum(np.linalg.norm(R_el, axis=0), 1e-12)
        R_align2 = _align_R(p_wr2 - p_el2, sol["wrist"] - p_el2)
        self._set_world_rotation(trs, el, R_align2 @ R_el)
        # --- palm orientation: roll forearm+wrist about forearm axis
        palm_normal = None
        if palm_up:
            world = self._world(trs)
            forearm_dir = _norm(world[wr][:3, 3] - world[el][:3, 3])
            axes = self.palm_axes[side]
            R_wr = world[wr][:3, :3]
            R_wr = R_wr / np.maximum(np.linalg.norm(R_wr, axis=0), 1e-12)
            palm_cur = _norm(R_wr @ axes["palm_local"])
            up = np.array([0.0, 1, 0])
            # project current/desired palm normals perpendicular to forearm
            pc = palm_cur - forearm_dir * np.dot(palm_cur, forearm_dir)
            pd = up - forearm_dir * np.dot(up, forearm_dir)
            if np.linalg.norm(pc) > 0.05 and np.linalg.norm(pd) > 0.05:
                pc, pd = _norm(pc), _norm(pd)
                cos_a = max(-1, min(1, float(np.dot(pc, pd))))
                sin_a = float(np.dot(forearm_dir, np.cross(pc, pd)))
                roll = math.atan2(sin_a, cos_a)
                # split roll: 55% forearm (pronation), 45% wrist
                for joint, frac in ((el, 0.55), (wr, 0.45)):
                    w2 = self._world(trs)
                    Rj = w2[joint][:3, :3]
                    Rj = Rj / np.maximum(np.linalg.norm(Rj, axis=0), 1e-12)
                    self._set_world_rotation(
                        trs, joint,
                        _rot_axis_angle(forearm_dir, roll * frac) @ Rj)
            # wrist pitch: fingers toward finger_dir (default forward)
            if finger_dir is not None:
                world = self._world(trs)
                R_wr = world[wr][:3, :3]
                R_wr = R_wr / np.maximum(np.linalg.norm(R_wr, axis=0),
                                         1e-12)
                f_cur = _norm(R_wr @ axes["finger_local"])
                f_des = _norm(np.asarray(finger_dir, float))
                # rotate about palm lateral axis only (no extra roll)
                lateral = _norm(np.cross(up, f_des)) \
                    if abs(np.dot(up, f_des)) < 0.95 else np.array([1., 0, 0])
                fc = f_cur - lateral * np.dot(f_cur, lateral)
                fd = f_des - lateral * np.dot(f_des, lateral)
                if np.linalg.norm(fc) > 0.05 and np.linalg.norm(fd) > 0.05:
                    fc, fd = _norm(fc), _norm(fd)
                    cos_a = max(-1, min(1, float(np.dot(fc, fd))))
                    sin_a = float(np.dot(lateral, np.cross(fc, fd)))
                    pitch = math.atan2(sin_a, cos_a)
                    pitch = max(-1.1, min(1.1, pitch))  # wrist limit
                    self._set_world_rotation(
                        trs, wr, _rot_axis_angle(lateral, pitch) @ R_wr)
            world = self._world(trs)
            R_wr = world[wr][:3, :3]
            R_wr = R_wr / np.maximum(np.linalg.norm(R_wr, axis=0), 1e-12)
            palm_normal = _norm(R_wr @ self.palm_axes[side]["palm_local"])
        world = self._world(trs)
        return {"elbow": world[el][:3, 3].copy(),
                "wrist": world[wr][:3, 3].copy(),
                "palm_normal": palm_normal,
                "extension": sol["extension"],
                "reachable": sol["reachable"],
                "target_error": float(np.linalg.norm(
                    world[wr][:3, 3] - np.asarray(wrist_target, float)))}

    def _solve_leg_ik(self, trs, side, ankle_target, pole_dir=(0, 0, 1),
                      foot_pitch=None):
        """Two-bone IK for one leg (hip/knee/ankle) + foot orientation.

        Same align+twist construction as the arm solver, pole forward
        so knees bend anatomically. foot_pitch: desired toe-down angle
        (rad, + = toe down / heel raised); None keeps current pitch.
        Returns info dict. This is the foot-planting primitive: solve
        ankles to planted targets after pelvis/spine motion and the
        feet stay put instead of skating with the root."""
        hip = self._joint(f"hip_{side}")
        knee = self._joint(f"knee_{side}")
        ank = self._joint(f"ankle_{side}")
        world = self._world(trs)
        p_hip, p_knee, p_ank = (world[hip][:3, 3], world[knee][:3, 3],
                                world[ank][:3, 3])
        len1 = np.linalg.norm(p_knee - p_hip)
        len2 = np.linalg.norm(p_ank - p_knee)
        sol = two_bone_ik(p_hip, ankle_target, len1, len2, pole_dir)
        d1_cur, d1_des = _norm(p_knee - p_hip), _norm(sol["knee"]
                                                      if "knee" in sol
                                                      else sol["elbow"] - p_hip)
        d2_des = _norm(sol["wrist"] - sol["elbow"])
        R_hip = world[hip][:3, :3]
        R_hip = R_hip / np.maximum(np.linalg.norm(R_hip, axis=0), 1e-12)
        R_align = _align_R(d1_cur, d1_des)
        n_cur = _norm(np.cross(d1_cur, _norm(p_ank - p_knee)))
        n_des = _norm(np.cross(d1_des, d2_des))
        if np.linalg.norm(n_cur) > 0.1 and np.linalg.norm(n_des) > 0.1:
            n_rot = R_align @ n_cur
            cos_a = max(-1, min(1, float(np.dot(n_rot, n_des))))
            sin_a = float(np.dot(d1_des, np.cross(n_rot, n_des)))
            R_align = _rot_axis_angle(
                d1_des, math.atan2(sin_a, cos_a)) @ R_align
        self._set_world_rotation(trs, hip, R_align @ R_hip)
        world = self._world(trs)
        p_knee2, p_ank2 = world[knee][:3, 3], world[ank][:3, 3]
        R_knee = world[knee][:3, :3]
        R_knee = R_knee / np.maximum(np.linalg.norm(R_knee, axis=0), 1e-12)
        R_align2 = _align_R(p_ank2 - p_knee2, sol["wrist"] - p_knee2)
        self._set_world_rotation(trs, knee, R_align2 @ R_knee)
        if foot_pitch is not None:
            toe = self._joint(f"toe_{side}")
            if toe in trs:
                world = self._world(trs)
                d = world[toe][:3, 3] - world[ank][:3, 3]
                cur = math.atan2(-d[1], d[2])   # + = toe down
                delta = max(-1.2, min(1.2, foot_pitch - cur))
                self._world_delta(trs, f"ankle_{side}", (1, 0, 0), delta)
        world = self._world(trs)
        return {"knee": world[knee][:3, 3].copy(),
                "ankle": world[ank][:3, 3].copy(),
                "extension": sol["extension"],
                "reachable": sol["reachable"],
                "target_error": float(np.linalg.norm(
                    world[ank][:3, 3]
                    - np.asarray(ankle_target, float)))}


    def _finger_curl(self, trs, side, amount, spread=1.0,
                     thumb_oppose=0.7):
        """MPFB2 palms-up grip curl (V4 profile). Library rig has no
        finger joints — no-op (returns False).

        Per-finger/per-segment angles from hero_human_v4 (index flatter
        under the load, pinky curls most), slight finger spread about
        the palm normal, metacarpal arch, and thumb opposition toward
        the palm centre instead of in-plane curl."""
        if self.rig_name != "mpfb" or amount <= 0:
            return False
        world = self._world(trs)
        wr = self._joint(f"wrist_{side}")
        R_wr = world[wr][:3, :3]
        R_wr = R_wr / np.maximum(np.linalg.norm(R_wr, axis=0), 1e-12)
        finger_dir = _norm(R_wr @ self.palm_axes[side]["finger_local"])
        palm_n = _norm(R_wr @ self.palm_axes[side]["palm_local"])
        lateral = _norm(np.cross(palm_n, finger_dir))
        side_sign = 1.0 if side == "L" else -1.0
        for f in range(1, 6):
            for seg_i in range(1, 4):
                joint = f"finger{f}-{seg_i}.{side}"
                if joint not in trs:
                    continue
                ang = hv4.finger_curl_angles(amount, f, seg_i)
                self._world_delta(trs, joint, lateral, -ang)
            # spread at the base joint, fanning away from middle finger
            base = f"finger{f}-1.{side}"
            if base in trs and spread:
                self._world_delta(
                    trs, base, palm_n,
                    hv4.FINGER_SPREAD.get(f, 0.0) * amount * spread
                    * side_sign)
            meta = f"metacarpal{f}.{side}"
            if meta in trs:
                self._world_delta(trs, meta, lateral,
                                  -0.10 * amount
                                  * hv4.FINGER_CURL.get(f, 0.9))
        # thumb opposition: rotate thumb base about the finger axis so
        # the thumb pad turns toward the load / palm centre
        thumb = f"finger1-1.{side}"
        if thumb in trs and thumb_oppose:
            self._world_delta(trs, thumb, finger_dir,
                              thumb_oppose * 0.55 * amount * side_sign)
        return True

    # ---------------------------------------------------------- presets
    def gait_params(self, style="walk"):
        """Procedural gait parameters at this character's scale.
        Translate the root at root_speed_m_s and advance preset t in
        seconds: stance feet then plant with zero slide by construction
        (hero_human_v4.gait_cycle)."""
        # step length from measured leg length: a fixed 0.68 m step
        # over-extends the library leg (ankle target unreachable at
        # heel strike, foot floats). 0.58x leg = brisk walk matching
        # the authored clip speed; run strides longer with flight.
        leg = float(np.mean([self.limb_lengths[f"thigh_{sd}"]
                             + self.limb_lengths[f"shin_{sd}"]
                             for sd in ("L", "R")]))
        step_local = leg * (0.58 if style == "walk" else 1.15)
        cadence = 1.80 if style == "walk" else 2.90
        return {"style": style, "step_length_local_m": step_local,
                "step_length_m": step_local * self.scale,
                "cadence_steps_s": cadence,
                "cycle_duration_s": 2.0 / cadence,
                "root_speed_m_s": step_local * self.scale * cadence}

    def gait_phase_for_distance(self, distance_m, style="walk"):
        """Preset t (s) after travelling distance_m at gait speed."""
        gp = self.gait_params(style)
        return distance_m / gp["root_speed_m_s"]

    def _plant_feet(self, trs, ankle_targets, foot_pitch=0.0):
        """Leg-IK both ankles to planted targets (foot planting)."""
        return {side: self._solve_leg_ik(
            trs, side, ankle_targets[side], pole_dir=(0, 0, 1),
            foot_pitch=foot_pitch) for side in ("L", "R")}

    def _apply_gait_preset(self, trs, style, amount, t, planted):
        gp = self.gait_params(style)
        phase = (t / gp["cycle_duration_s"]) % 1.0
        g = hv4.gait_cycle(phase, style=style,
                           step_length=gp["step_length_local_m"])
        a = amount
        root = self._joint("root")
        # gait crouch: hip height is ~leg length standing, so without
        # a pelvis drop the heel-strike ankle target is unreachable
        # and the foot floats (measured leg IK error 28 mm).
        crouch = (-0.034 if style == "walk" else -0.048) \
            * (self.native_height / 1.70)
        trs[root][0] = trs[root][0] + np.array(
            [g["pelvis"]["x"] * a, (g["pelvis"]["y"] + crouch) * a, 0])
        self._world_delta(trs, "pelvis", (0, 0, 1), g["pelvis"]["roll"] * a)
        self._world_delta(trs, "pelvis", (0, 1, 0), g["pelvis"]["yaw"] * a)
        self._world_delta(trs, "chest", (0, 1, 0), g["shoulder_yaw"] * a)
        self._world_delta(trs, "chest", (1, 0, 0), g["spine_pitch"] * a)
        self._world_delta(trs, "head", (1, 0, 0), g["head_pitch"] * a)
        world = self._world(trs)
        pelvis_p = world[self._joint("pelvis")][:3, 3]
        info = {"gait": g, "gait_params": gp, "phase": phase,
                "root_speed_m_s": gp["root_speed_m_s"]}
        info["legs"] = {}
        for side in ("L", "R"):
            hip_p = world[self._joint(f"hip_{side}")][:3, 3]
            foot = g["feet"][side]
            target = np.array([
                pelvis_p[0] + (hip_p[0] - pelvis_p[0]) * 0.72,
                self.limb_lengths[f"ankle_h_{side}"] + foot["y"],
                pelvis_p[2] + foot["z"]])
            target = planted[side] * (1 - a) + target * a
            info["legs"][side] = self._solve_leg_ik(
                trs, side, target, pole_dir=(0, 0, 1),
                foot_pitch=foot["pitch"] * a)
            # arm swing opposite same-side leg (carry overrides later);
            # adduction brings rest/observe A-pose arms to the body
            self._world_delta(trs, f"shoulder_{side}", (0, 0, 1),
                              (-0.30 if side == "L" else 0.30) * a)
            self._world_delta(trs, f"shoulder_{side}", (1, 0, 0),
                              -g["arm_swing"][side] * a)
            self._world_delta(trs, f"elbow_{side}", (1, 0, 0),
                              -g["elbow_bend"][side] * 0.55 * a)
        return info

    def _apply_preset(self, trs, preset, amount, t):
        """Rig-independent pose presets (V4 expanded).

        idle/stand | bend | lift | pour | drinking (V3) plus
        walk_cycle | run_cycle (procedural gait, foot-planted; use with
        clip="observe" (library) / "rest" (MPFB), root at root_speed_m_s,
        t in seconds) | walk_enhance (weight-transfer overlay on the
        authored walk clip) | sit | turn (amount = turn progress for a
        90-degree stepping turn) | gesture (raised-hand wave/point).
        bend/lift/sit/stand plant the feet with leg IK after pelvis
        motion, so feet do not skate or sink with the root drop.
        Returns extra info dict."""
        info = {}
        a = max(0.0, min(1.0, amount))
        X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
        if preset is None or a == 0:
            return info
        world0 = self._world(trs)
        planted = {side: world0[self._joint(f"ankle_{side}")][:3, 3].copy()
                   for side in ("L", "R")}
        wrist0 = {side: world0[self._joint(f"wrist_{side}")][:3, 3].copy()
                  for side in ("L", "R")}
        pelvis0 = world0[self._joint("pelvis")][:3, 3].copy()
        lf = self.native_height / 1.70
        root = self._joint("root")

        if preset in ("idle", "stand"):
            breathe = math.sin(t * 2 * math.pi * 0.22)
            sway = math.sin(t * 2 * math.pi * 0.07)
            self._world_delta(trs, "chest", X, 0.018 * breathe * a)
            self._world_delta(trs, "head", X, -0.015 * breathe * a)
            # weight shift onto one leg + pelvis roll (standing, not
            # a frozen T-pose mannequin)
            shift = (0.030 * lf if preset == "stand" else 0.014 * lf)
            trs[root][0] = trs[root][0] + np.array(
                [shift * a + 0.010 * sway * a, 0.004 * breathe * a, 0])
            self._world_delta(trs, "pelvis", Z, -0.045 * a)
            self._world_delta(trs, "chest", Z, 0.030 * a)
            info["legs"] = self._plant_feet(trs, planted)
            info["weight_shift_m"] = shift * a
        elif preset == "bend":
            self._world_delta(trs, "pelvis", X, 0.22 * a)
            self._world_delta(trs, "spine_low", X, 0.30 * a)
            self._world_delta(trs, "chest", X, 0.34 * a)
            self._world_delta(trs, "neck", X, -0.18 * a)
            self._world_delta(trs, "head", X, -0.10 * a)
            trs[root][0] = trs[root][0] + np.array([0, -0.10 * a, -0.03 * a])
            info["legs"] = self._plant_feet(trs, planted)
            # arms hang toward the ground in front (IK, not fixed quats)
            world = self._world(trs)
            for side, sign in (("L", 1), ("R", -1)):
                sh = world[self._joint(f"shoulder_{side}")][:3, 3]
                goal = sh + np.array([sign * 0.05, -0.54 * lf, 0.10 * lf])
                info.setdefault("arms", {})[side] = self._solve_arm_ik(
                    trs, side, wrist0[side] * (1 - a) + goal * a,
                    pole_dir=(sign * 0.7, -1, -0.4))
        elif preset == "lift":
            self._world_delta(trs, "pelvis", X, 0.30 * a)
            self._world_delta(trs, "spine_low", X, 0.22 * a)
            self._world_delta(trs, "chest", X, 0.20 * a)
            self._world_delta(trs, "neck", X, -0.28 * a)
            self._world_delta(trs, "head", X, -0.14 * a)
            trs[root][0] = trs[root][0] + np.array([0, -0.30 * a, -0.06 * a])
            info["legs"] = self._plant_feet(trs, planted)
            # hands reach down-forward to the load at ground level
            for side, sign in (("L", 1), ("R", -1)):
                goal = np.array([sign * 0.27 * lf, 0.30 * lf,
                                 pelvis0[2] + 0.40 * lf])
                info.setdefault("arms", {})[side] = self._solve_arm_ik(
                    trs, side, wrist0[side] * (1 - a) + goal * a,
                    pole_dir=(sign * 0.8, -1, -0.3), palm_up=True,
                    finger_dir=(0, -0.3, 1))
                self._finger_curl(trs, side, 0.7 * a)
        elif preset in ("walk_cycle", "run_cycle"):
            info.update(self._apply_gait_preset(
                trs, "walk" if preset == "walk_cycle" else "run",
                a, t, planted))
        elif preset == "walk_enhance":
            # weight-transfer overlay on the authored walk clip
            clip = self.resolve_clip("walk")
            dur = self.asset.clips[clip].duration or 1.0
            g = hv4.gait_cycle((t / dur) % 1.0, style="walk",
                               step_length=self.gait_params(
                                   "walk")["step_length_local_m"])
            trs[root][0] = trs[root][0] + np.array(
                [g["pelvis"]["x"] * 0.8 * a, 0, 0])
            self._world_delta(trs, "pelvis", Z, g["pelvis"]["roll"] * a)
            self._world_delta(trs, "chest", Y, g["shoulder_yaw"] * 0.7 * a)
            self._world_delta(trs, "head", X, g["head_pitch"] * a)
            for side in ("L", "R"):
                self._world_delta(trs, f"shoulder_{side}", X,
                                  -g["arm_swing"][side] * 0.35 * a)
            info["gait"] = g
        elif preset == "sit":
            seat_y = 0.50 * lf
            drop = max(0.0, pelvis0[1] - seat_y) * a
            trs[root][0] = trs[root][0] + np.array([0, -drop, -0.04 * a])
            self._world_delta(trs, "pelvis", X, 0.10 * a)
            self._world_delta(trs, "chest", X, 0.08 * a)
            self._world_delta(trs, "head", X, -0.06 * a)
            targets = {}
            for side, sign in (("L", 1), ("R", -1)):
                targets[side] = planted[side] * (1 - a) + np.array([
                    sign * 0.11 * lf,
                    self.limb_lengths[f"ankle_h_{side}"],
                    pelvis0[2] + 0.42 * lf]) * a
            info["legs"] = self._plant_feet(trs, targets)
            info["seat_y_local"] = seat_y
            # hands rest on thighs
            for side, sign in (("L", 1), ("R", -1)):
                goal = np.array([sign * 0.15 * lf, seat_y + 0.16 * lf,
                                 pelvis0[2] + 0.26 * lf])
                info.setdefault("arms", {})[side] = self._solve_arm_ik(
                    trs, side, wrist0[side] * (1 - a) + goal * a,
                    pole_dir=(sign * 0.9, -1, -0.2), palm_up=False)
        elif preset == "turn":
            # 90-degree stepping turn; amount = progress 0..1. Head
            # leads, pelvis follows, stepping foot arcs around, pivot
            # foot stays planted (caller eases root rot_y to match).
            ang = a * math.pi / 2
            lead = math.sin(min(a * 1.4, 1.0) * math.pi / 2)
            self._world_delta(trs, "head", Y, 0.55 * lead)
            self._world_delta(trs, "chest", Y, 0.38 * ang)
            self._world_delta(trs, "pelvis", Y, 0.30 * ang)
            trs[root][0] = trs[root][0] + np.array(
                [0, -0.018 * math.sin(math.pi * a), 0])
            # stepping foot (R) arcs from planted to turned stance
            start = planted["R"]
            rel = start - np.array([pelvis0[0], start[1], pelvis0[2]])
            ca, sa = math.cos(ang), math.sin(ang)
            turned = np.array([pelvis0[0] + rel[0] * ca + rel[2] * sa,
                               start[1],
                               pelvis0[2] - rel[0] * sa + rel[2] * ca])
            step_target = start * (1 - a) + turned * a
            step_target[1] += 0.07 * lf * math.sin(math.pi * a)
            info["legs"] = {
                "L": self._solve_leg_ik(trs, "L", planted["L"],
                                        foot_pitch=0.0),
                "R": self._solve_leg_ik(trs, "R", step_target,
                                        foot_pitch=0.15
                                        * math.sin(math.pi * a))}
            self._world_delta(trs, "ankle_L", Y, 0.5 * ang)
            for side, sign in (("L", 1), ("R", -1)):
                self._world_delta(trs, f"shoulder_{side}", X,
                                  sign * 0.22 * math.sin(math.pi * a))
            info["turn_angle_rad"] = ang
        elif preset == "gesture":
            # raised right hand wave/point, head + chest turn to it
            world = self._world(trs)
            head_p = world[self._joint("head")][:3, 3]
            wave = math.sin(t * 2 * math.pi * 1.5)
            goal = head_p + np.array([-0.34 * lf,
                                      (0.16 + 0.035 * wave) * lf,
                                      0.20 * lf])
            info["arms"] = {"R": self._solve_arm_ik(
                trs, "R", wrist0["R"] * (1 - a) + goal * a,
                pole_dir=(-0.9, -0.6, -0.3), palm_up=True,
                finger_dir=(wave * 0.25, 1, 0.15))}
            self._finger_curl(trs, "R", 0.12 * a)
            self._world_delta(trs, "chest", Y, -0.20 * a)
            self._world_delta(trs, "head", Y, -0.28 * a)
            self._world_delta(trs, "head", X, -0.10 * a)
            self._world_delta(trs, "shoulder_L", X, 0.15 * a)
            info["hand_target"] = goal
        elif preset in ("pour", "drinking"):
            side = "R"
            world = self._world(trs)
            head_p = world[self._joint("head")][:3, 3]
            chest_p = world[self._joint("chest")][:3, 3]
            if preset == "drinking":
                target = head_p + np.array([-0.05, -0.10, 0.17]) \
                    * self.body_scale
                pole = np.array([-0.6, -1.0, -0.2])
            else:
                target = chest_p + np.array([-0.16, 0.16, 0.42]) \
                    * self.body_scale
                pole = np.array([-0.8, -1.0, 0.1])
            trs_ik = {k: [v[0].copy(), v[1].copy(), v[2].copy()]
                      for k, v in trs.items()}
            info["ik"] = self._solve_arm_ik(
                trs_ik, side, target, pole, palm_up=(preset == "drinking"),
                finger_dir=(0, 0.3, 1) if preset == "drinking"
                else (0, -0.4, 1))
            for joint in (self._joint(f"shoulder_{side}"),
                          self._joint(f"elbow_{side}"),
                          self._joint(f"wrist_{side}")):
                trs[joint][1] = slerp(trs[joint][1], trs_ik[joint][1], a)
            self._world_delta(trs, "chest", X,
                              (0.10 if preset == "pour" else -0.06) * a)
            self._world_delta(trs, "head", X,
                              (0.16 if preset == "pour" else -0.22) * a)
            if preset == "pour":
                self._world_delta(trs, f"wrist_{side}", Z, 0.85 * a)
            self._finger_curl(trs, side, 0.8 * a)
            info["hand_target"] = target
        else:
            raise ValueError(
                f"unknown preset {preset!r}; use idle|stand|bend|lift|"
                "pour|drinking|walk_cycle|run_cycle|walk_enhance|sit|"
                "turn|gesture")
        return info

    # ---------------------------------------------------------- carry
    def _apply_carry(self, trs, carry, pelvis_y, pelvis_mean_y):
        """Palms-up IK carry. Returns info with palm/block geometry in
        character-local space. Contact: palm plane = block bottom -
        palm_drop at every walk phase (both follow pelvis bob)."""
        bob = (pelvis_y - pelvis_mean_y) * carry.bob_follow
        bottom_y = (carry.bottom_y if carry.bottom_y is not None
                    else pelvis_mean_y + 0.10 * self.body_scale) + bob
        # load lean + head counter-pitch + shoulder protraction
        X, Y = (1, 0, 0), (0, 1, 0)
        self._world_delta(trs, "spine_low", X, carry.lean * 0.5)
        self._world_delta(trs, "chest", X, carry.lean * 0.7)
        self._world_delta(trs, "neck", X, -carry.lean * 0.55)
        self._world_delta(trs, "head", X, -carry.lean * 0.35)
        info = {"block_bottom_y": bottom_y, "bob_offset": bob, "arms": {}}
        palm_y = bottom_y - carry.palm_drop
        for side, sign in (("L", 1), ("R", -1)):
            palm = np.array([sign * (carry.block_w / 2 - carry.inset),
                             palm_y,
                             carry.forward - carry.block_d * 0.08])
            # wrist behind/below palm centre (fingers forward under block)
            wrist_target = palm + np.array([sign * 0.012, -0.028, -0.085])
            pole = np.array([sign * 0.85, -1.0, -0.35])
            arm = self._solve_arm_ik(trs, side, wrist_target, pole,
                                     palm_up=True,
                                     finger_dir=(sign * 0.08, 0.06, 1))
            arm["palm_target"] = palm
            # achieved palm centre estimate: wrist + finger_dir*0.075 + up
            world = self._world(trs)
            wr = self._joint(f"wrist_{side}")
            R_wr = world[wr][:3, :3]
            R_wr = R_wr / np.maximum(np.linalg.norm(R_wr, axis=0), 1e-12)
            fdir = _norm(R_wr @ self.palm_axes[side]["finger_local"])
            wrist_p = world[wr][:3, 3]
            arm["palm_center"] = wrist_p + fdir * 0.075 \
                + np.array([0, 0.012, 0])
            arm["finger_dir"] = fdir
            # V4 contact points under the block (for contact shadow /
            # focus placement): heel, palm centre, fingertips, thumb.
            lateral = _norm(np.cross((0, 1, 0), fdir)) \
                if abs(fdir[1]) < 0.95 else np.array([1.0, 0, 0])
            arm["contact_points"] = {
                "palm_heel": wrist_p + fdir * 0.025
                + np.array([0, 0.010, 0]),
                "palm_center": arm["palm_center"].copy(),
                "fingertips": wrist_p + fdir * 0.165
                + np.array([0, 0.014, 0]),
                "thumb": wrist_p + fdir * 0.070
                + lateral * sign * 0.045 + np.array([0, 0.016, 0]),
            }
            # curl by fingertip reach: if fingertips pass the block's
            # front edge they curl up around it; if they end under the
            # block they stay flatter, pressing the underside.
            front_edge_z = carry.forward + carry.block_d / 2
            reach = arm["contact_points"]["fingertips"][2] - front_edge_z
            curl = carry.finger_curl * float(
                np.clip(0.72 + reach * 3.2, 0.55, 1.15))
            arm["finger_curl_applied"] = curl
            arm["fingers_curled"] = self._finger_curl(
                trs, side, curl, spread=carry.finger_spread,
                thumb_oppose=carry.thumb_oppose)
            info["arms"][side] = arm
        # block matrix (local): rests on palm planes, slight pitch from
        # achieved palm height difference
        pl = info["arms"]["L"]["palm_center"]
        pr = info["arms"]["R"]["palm_center"]
        roll = math.atan2(pl[1] - pr[1],
                          max(abs(pl[0] - pr[0]), 1e-6))
        M = np.eye(4)
        M[:3, :3] = _rot_axis_angle((0, 0, 1), -roll * 0.7)
        M[:3, 3] = [0, bottom_y + carry.block_h / 2, carry.forward]
        info["block_matrix_local"] = M
        info["block_center_local"] = M[:3, 3].copy()
        info["contact_gap_m"] = float(
            bottom_y - max(pl[1], pr[1]))   # ~palm_drop - palm offset
        return info

    # ---------------------------------------------------------- walk metrics
    def walk_info(self, samples=81):
        """Measured stride/cadence/speed from the walk clip (joint-only
        sampling, no skinning). Stance = toe near ground & moving backward;
        stance travel per foot -> cycle distance = 2x travel."""
        if self._walk_info is not None:
            return self._walk_info
        clip = self.resolve_clip("walk")
        dur = self.asset.clips[clip].duration
        traj = {c: [] for c in ("ankle_L", "ankle_R", "toe_L", "toe_R",
                                "pelvis", "head")}
        for i in range(samples):
            t = i / (samples - 1) * dur
            world = self._world(self._sample_trs(clip, t))
            for c in traj:
                traj[c].append(world[self._joint(c)][:3, 3])
        traj = {c: np.array(v) for c, v in traj.items()}
        travels, methods = [], []
        for side in ("L", "R"):
            toe = traj[f"toe_{side}"]
            ankle = traj[f"ankle_{side}"]
            ground = toe[:, 1].min()
            # Stance: toe at ground AND ankle moving backward (-Z, body
            # travelling +Z). Tight height threshold: a loose one catches
            # the descending swing foot and understates travel ~20%.
            dz = np.gradient(ankle[:, 2])
            stance = (toe[:, 1] < ground + 0.006) & (dz < 0)
            # longest contiguous stance run (wrap-aware via doubling)
            st = np.concatenate([stance, stance])
            best, run = (0, 0), 0
            for i, v in enumerate(st):
                run = run + 1 if v else 0
                if run > best[1] - best[0]:
                    best = (i - run + 1, i + 1)
            i0, i1 = best
            travel = None
            if i1 - i0 > 4:
                z = np.concatenate([ankle[:, 2], ankle[:, 2]])
                travel = abs(z[i0] - z[i1 - 1])
            ankle_range = float(np.ptp(ankle[:, 2]))
            if travel is None or travel < 0.55 * ankle_range:
                # Detection unreliable — measured on MPFB2: its low-foot
                # phase moves FORWARD (+Z), i.e. the baked clip runs
                # reversed vs facing, so no backward stance exists.
                # Fall back to ankle range (stance travel is ~0.90x range
                # on the clean library clip: 0.535/0.576=0.93).
                travel = 0.90 * ankle_range
                methods.append("range_fallback")
            else:
                methods.append("stance")
            travels.append(travel)
        stance_travel = float(np.mean(travels))
        cycle_dist_local = 2 * stance_travel
        info = {
            "clip": clip, "duration_s": dur,
            "stance_travel_local_m": stance_travel,
            "cycle_distance_local_m": cycle_dist_local,
            "ankle_z_range_local_m": float(np.ptp(traj["ankle_L"][:, 2])),
            "pelvis_y_mean_local": float(traj["pelvis"][:, 1].mean()),
            "pelvis_y_range_local": float(np.ptp(traj["pelvis"][:, 1])),
            "toe_ground_y_local": float(min(traj["toe_L"][:, 1].min(),
                                            traj["toe_R"][:, 1].min())),
            # world values at character scale:
            "speed_m_s": cycle_dist_local * self.scale / dur,
            "cadence_steps_s": 2.0 / dur,
            "stride_length_m": stance_travel * self.scale,
            "method": methods[0] if methods else "none",
            # MPFB2 clip appears time-reversed vs facing (see above):
            # play with t decreasing, or accept backward-walk look.
            "clip_reversed_vs_facing": bool(
                methods and methods[0] == "range_fallback"),
        }
        self._walk_info = info
        return info

    def phase_for_distance(self, distance_m):
        """Walk clip time (s) after travelling distance_m at stride speed."""
        wi = self.walk_info()
        cycles = distance_m / (wi["cycle_distance_local_m"] * self.scale)
        return cycles * wi["duration_s"]

    def ground_contact(self, joints_local, ground_y=0.0):
        """Foot contact check from canonical joint positions (local space,
        before character scale/placement; ground_y in same space)."""
        out = {}
        for side in ("L", "R"):
            toe_y = joints_local[f"toe_{side}"][1] * self.scale
            ankle_y = joints_local[f"ankle_{side}"][1] * self.scale
            out[side] = {
                "toe_height_m": float(toe_y - ground_y),
                "ankle_height_m": float(ankle_y - ground_y),
                "contact": bool(toe_y - ground_y < 0.03),
                "penetration_m": float(max(0.0, ground_y - toe_y)),
            }
        out["any_contact"] = out["L"]["contact"] or out["R"]["contact"]
        return out

    def foot_slide_estimate(self, scene_speed_m_s):
        """Slide = scene speed - stride-matched speed (m/s, + = skating
        forward). Zero when scene speed comes from walk_info()."""
        return scene_speed_m_s - self.walk_info()["speed_m_s"]

    # ---------------------------------------------------------- build pose
    def pose_local(self, clip="walk", t=0.0, preset=None, preset_amount=1.0,
                   carry=None, overrides=None, hem_sway=(0, 0, 0)):
        """Build character-local items + info for one pose (cached).

        carry: CarrySpec or dict of CarrySpec kwargs or True for defaults.
        Returns (items_local, info). Items share meshes across cache hits;
        treat as read-only.
        """
        try:
            clip_name = self.resolve_clip(clip) if clip else None
        except KeyError:
            # procedural presets (gait/sit/turn/...) build the pose from
            # rest; MPFB2 has no Observe clip to start from.
            if preset in ("walk_cycle", "run_cycle", "sit", "turn",
                          "gesture", "stand", "idle", "bend", "lift"):
                clip_name = None
            else:
                raise
        if carry is True:
            carry = CarrySpec()
        elif isinstance(carry, dict):
            carry = CarrySpec(**carry)
        # bucket on absolute t: time-dependent presets (gait/gesture)
        # must not collide in cache when clip is rest (dur=0)
        bucket = int(round(t * 120))
        key = (clip_name, bucket, preset, round(preset_amount, 3),
               None if carry is None else tuple(sorted(
                   vars(carry).items())),
               repr(sorted((overrides or {}).items(),
                           key=lambda kv: kv[0])),
               tuple(np.round(hem_sway, 3)))
        if key in self._pose_cache:
            return self._pose_cache[key]

        trs = self._sample_trs(clip_name, t)
        info = {"clip": clip_name, "t": t, "rig": self.rig_name,
                "garment_mode": self.garment_mode_used,
                "warnings": list(self.warnings)}
        if preset:
            info["preset"] = self._apply_preset(trs, preset,
                                                preset_amount, t)
        if overrides:
            self._apply_overrides(trs, overrides)
        if carry is not None:
            wi = self.walk_info()
            world0 = self._world(trs)
            pelvis_y = world0[self._joint("pelvis")][:3, 3][1]
            info["carry"] = self._apply_carry(
                trs, carry, pelvis_y, wi["pelvis_y_mean_local"])
        world = self._world(trs)
        joints = {c: world[self._joint(c)][:3, 3].copy()
                  for c in self.rig if self._joint(c) in world}
        info["joints_local"] = joints
        info["joint_matrices_local"] = world
        info["ground_contact"] = self.ground_contact(joints)

        items = []
        # body (prim filter keeps library brow strips under headwear)
        items += clo.skin_prims(self.asset, world,
                                materials_by_name=self.materials,
                                hidden_names=self.hidden,
                                prim_filter=self._prim_filter)
        # garment
        if self.garment_mode_used == "shared":
            items += clo.skin_prims(
                self._garment_asset, world,
                materials_by_name=self.garment_materials,
                mode="shared",
                inflate_m=self.spec.garment_inflate_m)
        elif self.garment_mode_used == "delta":
            items += clo.skin_prims(
                self._garment_asset, world,
                materials_by_name=self.garment_materials,
                bone_map=GARMENT_TO_MPFB, mode="delta",
                host_rest_by_name=clo.rest_world_matrices(self.asset),
                inflate_m=self.spec.garment_inflate_m)
        elif self.garment_mode_used == "procedural":
            items += clo.procedural_tunic_items(
                joints, self.cloth_mats, body_scale=self.body_scale,
                hem_sway=hem_sway)
        # headwear + beard + face overlays follow head matrix
        sp = self.spec
        if sp.headwear or sp.beard or self._face_overlay:
            attach = clo.head_attachment_matrix(
                world[self._joint("head")], self.head_bounds)
            info["head_center_local"] = attach[:3, 3].copy()
            if sp.headwear:
                mesh = clo.turban_mesh(self.head_bounds,
                                       style=sp.headwear)
                items.append(Item(mesh, self.cloth_mats["headwear"],
                                  attach))
            if sp.beard:
                mesh = clo.beard_mesh(self.head_bounds, style=sp.beard)
                items.append(Item(mesh, self.cloth_mats["beard"], attach))
            for kind, (mesh, mat) in self._face_overlay.items():
                items.append(Item(mesh, mat, attach))
        if len(self._pose_cache) > 240:
            self._pose_cache.clear()
        self._pose_cache[key] = (items, info)
        return items, info

    def items(self, pos=(0, 0, 0), rot_y=0.0, clip="walk", t=0.0,
              preset=None, preset_amount=1.0, carry=None, overrides=None,
              hem_sway=(0, 0, 0), scale=None):
        """Placed items + world-space info.

        Returns (items, info) where info adds joints_world, and for carry:
        block_matrix (place the ice block with exactly this), palm centers/
        normals in world space. Character feet at pos y (ground), facing
        +Z rotated by rot_y around Y.
        """
        local_items, info = self.pose_local(
            clip=clip, t=t, preset=preset, preset_amount=preset_amount,
            carry=carry, overrides=overrides, hem_sway=hem_sway)
        s = self.scale if scale is None else scale
        ws = self.spec.width_scale
        c, sn = math.cos(rot_y), math.sin(rot_y)
        R = np.array([[c, 0, sn], [0, 1, 0], [-sn, 0, c]])
        base = np.eye(4)
        base[:3, :3] = R @ np.diag([s * ws, s, s * ws])
        base[:3, 3] = pos
        out = [Item(it.mesh, it.material, base @ it.matrix,
                    cast_shadow=it.cast_shadow, dynamic=it.dynamic,
                    name=it.name) for it in local_items]

        def to_world(p):
            return (base @ np.array([p[0], p[1], p[2], 1.0]))[:3]

        winfo = dict(info)
        winfo["base_matrix"] = base
        winfo["joints_world"] = {k: to_world(v)
                                 for k, v in info["joints_local"].items()}
        if "head_center_local" in info:
            winfo["head_center_world"] = to_world(info["head_center_local"])
        if carry is not None and "carry" in info:
            ci = dict(info["carry"])
            ci["block_matrix"] = base @ ci["block_matrix_local"]
            ci["block_center_world"] = to_world(ci["block_center_local"])
            for side in ("L", "R"):
                arm = dict(ci["arms"][side])
                arm["palm_center_world"] = to_world(arm["palm_center"])
                if "contact_points" in arm:
                    arm["contact_points_world"] = {
                        k: to_world(v)
                        for k, v in arm["contact_points"].items()}
                if arm.get("palm_normal") is not None:
                    arm["palm_normal_world"] = _norm(R @ arm["palm_normal"])
                ci["arms"][side] = arm
            winfo["carry"] = ci
        return out, winfo


def variant_presets():
    """Crowd variation starting points (specs only; caller tweaks)."""
    return [
        CharacterSpec(source="library_001", clothing="persian_robe",
                      robe_color=(52, 74, 104), headwear="turban",
                      beard="full", skin_tone="brown", seed=1),
        CharacterSpec(source="library_001", clothing="persian_tunic",
                      robe_color=(122, 84, 52), headwear="cap",
                      beard="short", skin_tone="medium", seed=2,
                      height_m=1.68),
        CharacterSpec(source="library_002", clothing="persian_tunic",
                      robe_color=(96, 52, 60), headwear="scarf",
                      headwear_color=(150, 64, 52), beard=None,
                      skin_tone="brown", seed=3),
        CharacterSpec(source="library_002", clothing="persian_robe",
                      robe_color=(64, 88, 66), headwear="scarf",
                      beard=None, skin_tone="deep", seed=4, height_m=1.66),
        CharacterSpec(source="mpfb_male", clothing="procedural",
                      robe_color=(52, 74, 104), headwear="turban",
                      beard="long", beard_color=(120, 112, 104),
                      skin_tone="medium", seed=5),
        CharacterSpec(source="mpfb_female", clothing="procedural",
                      robe_color=(110, 60, 72), headwear="scarf",
                      beard=None, skin_tone="brown", seed=6),
    ]
