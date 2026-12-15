#!/usr/bin/env bash
# Restore the V6.0 3D production environment after a VM reset.
# Idempotent: existing installs are verified and skipped.
# Usage: restore.sh [--check]   (--check reports status, changes nothing)
set -u
CHECK=0; [ "${1:-}" = "--check" ] && CHECK=1
TOOLS="$HOME/workspace/tools"
BLENDER_DIR="$TOOLS/blender-dl"
BLENDER="$BLENDER_DIR/blender-5.2.5-linux-x64/blender"
BLENDER_URL="https://ftp.nluug.nl/pub/graphics/blender/release/Blender5.2/blender-5.2.5-linux-x64.tar.xz"
BLENDER_SHA="6a93f1316ea794dec3027129fbc05f48b368184be25a8f993dd0301a6020a204"
MPFB_DIR="$HOME/.config/blender/5.2/extensions/user_default/mpfb"
ASSETS="$TOOLS/assets-test"
fail=0
say() { printf '%s\n' "$*"; }
need() { # name, test-command...
  local name="$1"; shift
  if "$@" >/dev/null 2>&1; then say "OK      $name"; return 0
  else say "MISSING $name"; fail=1; return 1; fi
}

say "== V6.0 production environment restore (check=$CHECK) =="

# --- Blender 5.2.5 LTS ---
if ! need "Blender 5.2.5" test -x "$BLENDER"; then
  if [ "$CHECK" = 0 ]; then
    mkdir -p "$BLENDER_DIR" && cd "$BLENDER_DIR" || exit 1
    curl -fL -o blender-5.2.5-linux-x64.tar.xz "$BLENDER_URL" || exit 1
    echo "$BLENDER_SHA  blender-5.2.5-linux-x64.tar.xz" | sha256sum -c - || exit 1
    tar -xf blender-5.2.5-linux-x64.tar.xz || exit 1
    need "Blender 5.2.5 (installed)" test -x "$BLENDER"
  fi
fi
[ -x "$BLENDER" ] && "$BLENDER" --version | head -1

# --- MPFB2 addon ---
if ! need "MPFB2 addon" test -d "$MPFB_DIR"; then
  if [ "$CHECK" = 0 ] && [ -x "$BLENDER" ]; then
    tmp="$(mktemp -d)"
    curl -fL -o "$tmp/mpfb2.zip" https://github.com/makehumancommunity/mpfb2/archive/refs/heads/master.zip || exit 1
    (cd "$tmp" && unzip -q mpfb2.zip && cd mpfb2-master/src/mpfb && zip -qr "$tmp/mpfb.zip" .) || exit 1
    "$BLENDER" --command extension install-file -r user_default -e "$tmp/mpfb.zip" || exit 1
    need "MPFB2 addon (installed)" test -d "$MPFB_DIR"
  fi
fi

# --- MakeHuman CC0 system assets ---
if ! need "MakeHuman system assets" test -d "$TOOLS/mpfb_assets/system_assets"; then
  if [ "$CHECK" = 0 ]; then
    mkdir -p "$TOOLS/mpfb_assets"
    curl -fL -A "Mozilla/5.0" -e "https://static.makehumancommunity.org/" \
      -o "$TOOLS/mpfb_assets/makehuman_system_assets_cc0.zip" \
      https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip || exit 1
    (cd "$TOOLS/mpfb_assets" && unzip -q makehuman_system_assets_cc0.zip) || exit 1
    need "MakeHuman system assets (installed)" test -d "$TOOLS/mpfb_assets/system_assets"
  fi
fi

# --- CC0 environment assets (Poly Haven) ---
need "HDRI sunny_country_road" test -f "$ASSETS/sunny_country_road_2k.exr" || true
need "Asphalt PBR set" test -f "$ASSETS/asphalt_03_Diffuse_2k.jpg" || true
if [ "$CHECK" = 0 ] && [ ! -f "$ASSETS/sunny_country_road_2k.exr" ]; then
  mkdir -p "$ASSETS"
  say "Download CC0 HDRI/textures via Poly Haven API (named UA required):"
  say "  curl -A 'oddlyloop-production/1.0' https://api.polyhaven.com/files/sunny_country_road"
  say "  curl -A 'oddlyloop-production/1.0' https://api.polyhaven.com/files/asphalt_03"
  say "  (pick 2k exr/jpg URLs from JSON; MD5s are in the API response)"
fi

# --- Licensed models (manifest-driven; not auto-committed) ---
need "Sedan model (CC BY vinish.dev)" test -f "$ASSETS/models/executive-sedan.glb" || true
need "Dog model (CC BY kenchoo/afk.ai)" test -f "$HOME/workspace/3d_animation/production_system_v6/animals/assets/afk_dog.glb" || true
say "Model sources/licenses: production_system/asset_manifests/assets.json"

# --- Python/Node tooling ---
need "Manim venv" test -x "$TOOLS/manim-venv/bin/python" || true
need "Librosa venv" test -x "$TOOLS/librosa-venv/bin/python" || true
need "Rapier" test -d "$TOOLS/rapier/node_modules/@dimforge/rapier3d-compat" || true
if [ "$CHECK" = 0 ]; then
  [ -x "$TOOLS/manim-venv/bin/python" ] || { python3 -m venv "$TOOLS/manim-venv" && "$TOOLS/manim-venv/bin/pip" install -q "manim==0.22.1"; }
  [ -x "$TOOLS/librosa-venv/bin/python" ] || { python3 -m venv "$TOOLS/librosa-venv" && "$TOOLS/librosa-venv/bin/pip" install -q "librosa==0.11.0"; }
  [ -d "$TOOLS/rapier/node_modules/@dimforge/rapier3d-compat" ] || { mkdir -p "$TOOLS/rapier" && cd "$TOOLS/rapier" && npm init -y >/dev/null && npm install "@dimforge/rapier3d-compat@0.19.2"; }
fi

# --- Custom skills ---
for s in stylized_3d_explainer_video realistic_human_and_anatomy animal_animation \
         rendering_optimization voiceover_matched_visuals video_postproduction_qa \
         video_delivery_quality_gate; do
  need "skill $s" test -f "$HOME/workspace/custom-skills/$s/SKILL.md" || true
done
say "If skills are missing, copy production_system/master_skill + production_system/skills/*"
say "from this repo into ~/workspace/custom-skills/ (master_skill -> stylized_3d_explainer_video)."

if [ "$fail" = 0 ]; then say "RESULT: environment complete"; else say "RESULT: missing items above (run without --check to install)"; fi
exit "$fail"
