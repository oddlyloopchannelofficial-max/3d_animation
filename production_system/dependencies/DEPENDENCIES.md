# Dependencies — verified versions (2026-12-15)

Environment: Ubuntu 24.04.5 LTS, AMD EPYC, ~1.5 shared CPU cores effective,
~6 GB RAM cell limit, no GPU, 146 GB disk free at audit time.

| Component | Version | Location / install | Notes |
|---|---|---|---|
| Blender | 5.2.5 LTS (hash 5f2fd03c4701, built 2026-11-24) | `~/workspace/tools/blender-dl/blender-5.2.5-linux-x64/blender` | Official mirror https://ftp.nluug.nl/pub/graphics/blender/release/Blender5.2/blender-5.2.5-linux-x64.tar.xz (download.blender.org + mirror.blender.org 403 this VM). SHA-256 linux tar.xz: `6a93f1316ea794dec3027129fbc05f48b368184be25a8f993dd0301a6020a204`. apt fallback is 4.0.2 (too old). bpy PyPI has no cp312 wheel. |
| MPFB2 | 2.0.18 | `~/.config/blender/5.2/extensions/user_default/mpfb/` | From https://github.com/makehumancommunity/mpfb2 source zip: zip `src/mpfb/` with manifest at root → `blender --command extension install-file -r user_default -e mpfb.zip`. extensions.blender.org 403s this VM. |
| MakeHuman system assets | CC0 pack, 280 MB | `~/workspace/tools/mpfb_assets/system_assets/` | https://files.makehumancommunity.org/asset_packs/makehuman_system_assets/makehuman_system_assets_cc0.zip (browser UA + referer headers needed). |
| Rigify | bundled | Blender `addons_core/rigify` | Human + quadruped/cat/wolf/horse/shark metarigs. |
| Python | 3.12.3 | system | |
| Node | v24.22.1 | system | |
| ffmpeg | 8.1.2 | system | |
| Manim | 0.22.1 | `~/workspace/tools/manim-venv` | Cairo headless, no LaTeX — use Pango Text/typst. |
| Librosa | 0.11.0 (pinned; 1.0.x needs Python 3.13) | `~/workspace/tools/librosa-venv` | Phrase/onset timing only, not transcription. |
| Rapier | @dimforge/rapier3d-compat 0.19.2 | `~/workspace/tools/rapier` | Node headless; React wrapper not installed. |
| three.js | 0.187 (test only) | `production_system_v6/rendering/three-test/` | Software SwiftShader; rejected for production here. |

Not available / not installed, by evidence: Blender MCP (GUI addon,
arbitrary code exec, telemetry default-on — never claim MCP control);
Eevee hardware rendering (no GPU/libEGL; software Eevee 595.6 s/frame,
rejected); Filament (no Vulkan ICD); three.js/react-three-fiber production
route (software rasterizer, below benchmark quality); LuxCore (untested,
parity-class expected).

Restore procedure: `../bootstrap/restore.sh` (idempotent; `--check` verifies
without changing anything). See `../bootstrap/RESTORE.md`.
