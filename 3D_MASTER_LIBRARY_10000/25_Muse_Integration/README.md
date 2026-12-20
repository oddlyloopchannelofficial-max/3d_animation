# Offline Muse integration checkpoint
This is a searchable retrieval index and integrity gate, not an actual Muse AI integration or training run. Runtime is unavailable. No records are production-ready.

Examples (from master root):
- `python 25_Muse_Integration/find_assets.py "Indian farmer walking" --origin Indian --include-pending`
- `python 25_Muse_Integration/find_assets.py "cow" --animation Walk --include-pending`
- `python 25_Muse_Integration/find_assets.py --verify-id V20-MINT-INDIAN-FARMER-CHARACTER`

Default selection **rejects** unapproved candidates. With explicit `--include-pending`, results are trials only. `--retrieve-id` downloads only missing source bytes at recorded provider URLs, not new paid assets. It verifies all constituent SHA-256 digests; a changed upstream file fails rather than being silently substituted. Poly Haven normalized GLBs may be regenerated offline from validated original glTF dependencies. Powered by Poly Haven.

Do not treat the 2 sampled pose playback trials as visual locomotion approval. Production workflow must check compatible rigs, contact, deformation, material resolution, scale and target runtime before scene assembly.
