# Library status

Asset cards, index, scripts and identity files are in this repository.
Binary GLB models and preview JPGs exist in the local workspace copy of
this folder but could not be pushed: the GitHub connector push path is
UTF-8 text only (verified 2026-12-15, binary push rejected).

Each asset_card.json records source URL, license and acquisition
instructions so every binary can be re-obtained or regenerated:
- CC0/CC BY models: re-download from source URL in card.
- Procedural models: run the included generation script.
- Humans: regenerate from identity.json + bake_export_human.py.
