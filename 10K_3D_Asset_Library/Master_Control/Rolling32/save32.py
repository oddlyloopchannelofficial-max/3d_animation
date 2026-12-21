from pathlib import Path as P
import shutil
d=P('central/10K_3D_Asset_Library/Master_Control/Rolling32');d.mkdir(exist_ok=True)
for f in 'rollSK32 stageSK32 stageSKrun audit32.py reconcile32.py publishSK32 prepSK32 ccby32 render32.py save32.py discover32 listSK32'.split():shutil.copyfile(f,d/f)
(d/'README.md').write_text("""# CC BY 4.0 scan intake

Use the Rolling31 dependencies and working directory plus these files. Use shallow sparse clones called obj32 and arch32 for objects and architecture. Check all ten remote heads against the live checkpoint and recover unindexed packages before starting. Use a new batch number N and unused staging directory bN.

Save public Sketchfab API v3 downloadable search results as JSON. Read creator descriptions and use listSK32 with Python to find candidates. Use discover32 with Python, the search filename and selected zero-based indices to check public ArtHéon mirrors. Verify the source license against the current Sketchfab license endpoint and ccby32. Use an indian array containing only string indices of documented Indian items. Missing indices default to international. Respect original attribution and additional notices. Reject ambiguous rights.

Run `flock v29.lock bash stageSKrun N searchfile indices...`. Review the Blender images in passN order alongside the creator and GLB metadata. Write notesN JSON with contexts keyed by the search index, omit as one-based preview positions and refs as an empty array. Exclude components, variants and suspect geometry. Run `python rollSK32 N obj32` or use arch32. This acquires its own lock. Preserve notices alongside packages. Independent retrieval compares both files. If interrupted, use the pinned category commit message and the master receipt to complete missing steps without replaying a push. Always use ordinary fast-forward pushes. The source GLB may be a converted copy. The receipt SHA256 describes that exact download.
""")
