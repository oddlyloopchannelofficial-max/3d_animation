# V18 production review • Batch 175

The master directory remains 3d designs. The active index and manifest contain 750 matching ID, path and digest records across 15 groups. There are 728 pending records and 22 named rework records. Trials do not add to inventory. Counts below concern the named gate only. A dash in the failure or blocked column means no complete tally was established. Failed and blocked items are subsets of remaining items and may overlap.

| Stage | Total | Done | Remaining | Known failures | Blocked | Done % | Evidence and next work |
|---|---:|---:|---:|---:|---:|---:|---|
| Inventory |750|750|0|0|0|100|V17 audit168, retain paths |
| Primary bytes rechecked in V18 workspace |750|63|687|0|0|8.4|integrity175, compare remaining primaries to pinned index |
| Initial geometry |700|700|0|0|0|100|asset_manifest stage, preserve |
| Human anatomy |100|0|100|—|—|0|cmp169 and compare172, refine face, hands and hair |
| Human rigging |100|0|100|—|—|0|review169, inspect shoulder and pelvis |
| Human animation |100|0|100|1|—|0|travel172, address planted toe drift and hip strain |
| Animal anatomy |50|0|50|—|—|0|dog171, V17 dolphin166, improve shoulders, coat and fins |
| Animal animation |50|0|50|—|—|0|idle171, travel172, spine rig and species movement |
| Bird anatomy |50|0|50|—|—|0|V17 fauna166, inspect eagle feather layering |
| Bird animation |50|0|50|—|—|0|V17 fauna166, inspect wing roots and folding |
| Clothing geometry |50|0|50|—|—|0|fitted170 and outfits174, resolve hems |
| Clothing fitting |50|0|50|5|—|0|crossing170 and validation174, inspect moving gaps |
| Clothing deformation |50|0|50|—|—|0|validation174, check compression and seams |
| Environment including furniture and objects |350|0|350|—|—|0|manifest, review primary assets separately from the courtyard |
| Vehicles |50|0|50|—|—|0|manifest, validate steering and rolling pivots |
| Mechanical functionality |50|0|50|—|—|0|manifest, test linkage and travel limits |
| Blender surface screening |50|50|0|—|0|100|V17 surface163, validate physical scale next |
| Material quality and APPROVED_MATERIAL |50|0|50|16|—|0|V17 review163, metal165, inspect under grazing light |
| Render quality |1|0|1|1|0|0|benchmark172, shadow grain and texture loss |
| APPROVED_HERO |700|0|700|6|—|0|V17 audit168, resolve flagged human and five garments |
| Offline catalogue metadata |750|750|0|0|0|100|runtime168, actions173, validate evidence before release |
| Muse runtime compatibility |750|0|750|—|750|0|No connected runtime, follow Muse Integration/review168.md |
| Human and dog benchmark acceptance |2|0|2|1|1|0|A rendered and failed quality review. B scene prepared, render gated |
| Final demonstration |1|0|1|—|1|0|45 seconds, 2700 frames, requires qualified cast and runtime |
| GitHub sync through 174 |6|6|0|0|0|100|Commits below, verify 175 after publishing |
| V18 recovery notes |1|1|0|0|0|100|This record and Quality Reports/resume.json |
| Production-ready |750|0|750|22|750|0|Keep automatic selection disabled |

The 63 checks include 50 packs, five animal or bird files, three humans and five outfits. They are local byte comparisons to the indexed hashes. The 687 remaining files were not rehashed in this pass. This is independent of the existing inventory and previous technical checks.

## Recovery

Read the current branch SHA first. The permanent identifier for this snapshot is available with git log -1 --format=%H -- "3d designs/Quality Reports/V18/tracker175.md". Previous checkpoints follow in order.

- 3232e6c83072b1e2e08baa0f548c9ce8f104f376 • 169 • human169.glb and sampled self-intersection checks.
- 0213e465f2438fb7a85abfb88be5ef1e6bde6e58 • 170 • coat170.glb on HUM_IND_013.
- d22f649e99d55faa9047da188bf522decea445f0 • 171 • dog171.glb and idle171.glb.
- 374ec1c1c3758692052e548905b3572cd759202c • 172 • StageA172.mp4 and packed Blender scenes.
- db938524afd95d8cfecbc71e9a5afcff1bf24118 • 173 • 889 primary action bindings across 315 assets.
- d18afa9ae27a7158f539990004d5b70434980e29 • 174 • scrubs, doctor, scientist and business suit fit trials.

Batch 176 starts at HUM_AME_001. Work on human169.glb in scratch. Use review169.json and the time ranges in travel172.json. First resolve the flared underarm cuff and Walk minimum edge ratio regression from 0.479 to 0.447. Preserve zero sampled nonadjacent trouser self-crossings in SitStand. Inspect heel strike, toe roll, facial and hair details. Recheck contact and the garment trials before changing any active GLB. Continue dog shoulder and spine work, the eagle, and the remaining rework IDs in Quality Reports/V17/audit168.json. Use the scene inputs and commands in benchmark172.md. Do not render Stage B until the diagnostic clears visual review. No paid resources or personal devices were used. No unattended execution is implied.
