# Muse V24 · Acquisition and quality review

**Partial delivery** · Batch 002 is the last remotely verified batch. Batch 003 adds 80 local CC0 candidates. No professional or Muse approvals.

| Measure | Evidence |
|---|---|
| Acquisition | 280 / 12,500 (2.24%). 12,220 remain. No surplus. |
| Scene focus | 140 Indian and 140 international. Focus is provisional, not origin. |
| Historical Indian characters | Three royal or military candidates. Zero historically verified reconstructions. |
| Original work | One reproducible wrap study and four motion tests, excluded from acquisition totals |
| Source terms | 270 Mint entries and 10 Poly Haven entries under CC0 |
| Basic technical checks | 273 meshes, 3 HDRIs, 4 PBR sets. 315 files in staged bundles. |
| Remote | 200 master records, 80 local only. 0 of 10 category remotes verified. |
| Production | 0 approved. Overall completion cannot be inferred from acquisition. |
| Spend | ₹0 added. No paid service enabled. |

## Category staging

All byte values exclude Git history, indexes and previews. Each local SHA appears in REPOSITORY_REGISTRY.json. Remote SHA and category usage are unknown.

| Category | Count | Target | Remaining | Payload MB | Projected GB |
|---|---:|---:|---:|---:|---:|
| historical-humans | 13 | 1500 | 1487 | 30.80 | 3.55 |
| modern-humans | 42 | 1500 | 1458 | 72.71 | 2.60 |
| clothing | 16 | 1200 | 1184 | 26.09 | 1.96 |
| animals | 26 | 1000 | 974 | 46.86 | 1.80 |
| birds-aquatic | 23 | 800 | 777 | 40.59 | 1.41 |
| architecture | 67 | 1500 | 1433 | 192.53 | 4.31 |
| environments | 22 | 1500 | 1478 | 67.92 | 4.63 |
| vehicles-machinery | 25 | 1200 | 1175 | 52.86 | 2.54 |
| objects | 42 | 1500 | 1458 | 70.13 | 2.50 |
| materials | 4 | 800 | 796 | 12.83 | 2.57 |

The staged files total 613,320,565 bytes. Recovered originals total 455,081,726 bytes. Three corrected descriptors are 105 bytes smaller in total. Batch 003 adds 158,238,944 bytes.

Sample means project 27.87 GB before overhead. Historical people exceed the 3 GB warning at target. Architecture and environments exceed 4 GB. Reassess before scaling. Use pinned CC0 source links with hash checks for external retrieval and retain generators for procedural content. External availability is separate from GitHub storage. [GitHub repository limits](https://docs.github.com/en/repositories/creating-and-managing-repositories/repository-limits) recommend at most 10 GB on disk and external storage for generated files. This does not promise a free 40 GB allocation.

## A–Z audit

| Gate | Evidence and work remaining |
|---|---|
| A Acquisition | 280 candidates. Original 750 excluded. |
| B Binary integrity | All 315 staged dependencies checked by size and SHA-256. |
| C Cultural accuracy | Period evidence insufficient. No Chola attribution made. |
| D Duplicates | 280 primary hashes and 273 normalized point sets distinct. 39,060 preview pairs screened. Multi-view review pending. |
| E Environments | 22 candidates. Scene-scale review pending. |
| F Organization | Ten local Git repositories. Remote creation blocked. |
| G Geometry | Removed 234 zero-area triangles in 71 review copies. Reimports passed. Originals preserved. |
| H Human anatomy | Head and torso studies only. No anatomy approval. |
| I Integration | Offline adapter tested. No live runtime. |
| J Joints | Four three-bone rigs. Limb, hand and facial controls missing. |
| K Keyframes | Checked 241 frames per rig, including loop endpoint. Worst edge strain reduced from 16.4% to 7.1%. No motion approval. |
| L License | CC0 sources documented. Other rights and AI accuracy remain open. |
| M Materials | Basic image loading checked. Corrected three glTF files. PBR fidelity pending. |
| N Naming | Unique asset IDs retained. |
| O Optimization | Source generators retained. Full LOD and compression work pending. |
| P Production | No sign-offs. |
| Q Quality evidence | Diagnostic images, contact sheet and movement studies only. |
| R Remote | Master payload pinned. No category SHA established. |
| S Scale | Bounds recorded. Scene units and physical dimensions need review. |
| T Textures | 12 repaired image references loaded. UV quality pending. |
| U Usability | Retrieval tested for individual models. Complete scene tests pending. |
| V Visual consistency | Batch 003 contact sheet reviewed. Detailed turntables pending. |
| W Workflow | Rebuild and validation scripts supplied. No automatic reset trigger established. |
| X Cross-repository | Local category verification complete. Live federation pending. |
| Y Performance | 128-frame portrait diagnostic, 270 × 480 at 15 fps. Final 2,700-frame production pending. |
| Z Cost | ₹0 additional expenditure. |
