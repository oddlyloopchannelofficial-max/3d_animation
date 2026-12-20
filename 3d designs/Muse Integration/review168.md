# Runtime review procedure

Keep 3d designs as the sole master. Run these commands at its root using Python 3.10 or newer.

```sh
python Tools/runtime168.py --audit
python Tools/runtime168.py --search "dog walk"
python Tools/runtime168.py --review ANM_007_Dog --clip Walk
python Tools/test168.py
```

The audit compares catalogue metadata only. Search results include unapproved records. The review command requires an explicit ID and reads the primary file to compare SHA-256. No command issues approval. Source and preview fields indicate references, not proof that those files exist. Batch 168 checked the current dog file and tested bad IDs through duplicate detection, mismatched digests, traversal, catalogue clip drift and unsupported clip selection.

For a review use the active uri. Keep trial paths from review fields separate. The V17 proof GLBs do not replace the active human or dolphin. For an isolated experiment record the trial SHA separately. Use the playback167 scene instructions for parent travel and camera setup. Compare the same pose under neutral and grazing light. Log runtime version, import settings, exact clip and frame times, rig, bounds, viewport dimensions, shader mapping and playback failures. Save reference images before adjudication. Preserve host IDs and outfit IDs together.

| Field | Interpretation |
|---|---|
| TECHNICAL_PASS | File-specific technical evidence has passed named checks. |
| VISUAL_PASS | Reviewed images pass defined views and scale. |
| ANIMATION_PASS | Applicable motion, contact and host tests pass. |
| REWORK_REQUIRED | Failure remains open even if another check succeeds. |
| APPROVED_HERO or APPROVED_MATERIAL | Existing evidence-based quality decisions only. |
| MUSE_RUNTIME_PENDING | Legacy muse PENDING. No runtime acceptance. |
| BLOCKED | A named dependency prevents that test. |
| MUSE_COMPATIBILITY_APPROVED | Verified playback result with runtime evidence for the exact asset bytes. |

Preserve existing catalogue fields. The V17 review fields add evidence links only. Missing tests remain pending. Exclude all trials from automatic selection. Current blockers include missing runtime access and failed closeups. Keep the cinematic sequence gated until the cast and props pass.
