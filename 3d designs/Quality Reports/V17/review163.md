# Batch 163 material inspection

All 50 original ZIP digests match the active index. Run Tools/surface163.py in an empty Blender scratch directory with packs copied as MAT_NNN.zip, then Tools/swatches163.py using Python with Pillow. Use the ID keys in surface163.json. Figures are ordered left to right. Each test uses 512 px maps on a sphere and a rounded slab, followed by glTF export, reimport and a 12-sample Cycles render. These are diagnostic fixtures. Source packs remain unchanged.

* 001–002 lack demonstrated skin scattering and anisotropic hair response. 003–006 and 008 show overscale repeated weave. 007 needs smaller grain. 009–011 lack strand, scale and feather structure.
* 012–015 appear as broad bands without distinct leaf veins or growth detail. 016–025 need scale-correct wall and ground trials. Brick and adobe have soft joints. Aggregate appears sparse in concrete and asphalt.
* 026–027 retain transmission in the test shader. Strong water tint and glass noise remain. See higher-sample Batch 160. 028–029 look too similar. 030, 031 and 048 show cell patterns that resemble leather. 032 needs tread scale review. 033–035 read as smooth coatings, awaiting grazing-light closeups.
* 036–046 include visibly repeated fibre and wood patterns. Verify plank joints in 041 and nap on 046. 047 brushed brass needs directional highlight testing. 049 porcelain needs grazing light. 050 requires a tiled host and grout inspection.

No material approval. The two optical hosts use explicit test overrides. Tile scale, UV distortions, film response and runtime acceptance are pending. Reimported map counts do not establish shader parity.

