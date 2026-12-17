# Production Workflow — future 60s video, 17 steps (V14)

Assumes: ₹0, VM only, sequential heavy renders, user supplies topic +
narration script (+ voiceover if the 3D route is to carry audio — see
VOICEOVER_SYNC_GUIDE.md for the audio policy reconciliation). Test clips
stay silent/no-text unless testing sync/captions.

1. **Intake** — topic, script (Tamil/English), target duration (default 60 s),
   voice file if supplied. Confirm receipt + approximate finish (IST),
   front-loading any approval before the user's 22:00 shutdown.
2. **Fact check** — verify the science/history; flag anything unprovable
   before building visuals around it.
3. **Voice sync** — `voiceover_sync.py` → shot timeline JSON; resolve any
   over-target overrun with the user (never time-stretch).
4. **Beat sheet** — one hero visual per narration segment; label/arrow cues
   from the timeline; camera move per shot (Spidercam continuity).
5. **Asset selection** — library-first; inspect close-up candidates; assume
   nothing is hero-approved; check licences/attribution.
6. **Scene build** — isolated project dir; never overwrite concurrent
   library work; config dict frozen (feeds the manifest config hash).
7. **Layer previews** — environment, character, clothing, props, lighting:
   render stills/short previews, inspect actual frames, fix defects at the
   source. One major layer at a time.
8. **Capability gate** — short silent test clips for any unproven element;
   no full render while critical visual defects remain.
9. **Timing lock** — animation/camera keyed to shot timeline; timing hash
   recorded in config.
10. **Bench** — 24-frame profile of the real scene; estimate total from
    measured s/frame (see PERFORMANCE_REPORT.md); report honestly if the
    2 h target is at risk before starting.
11. **Full render** — frame sequence into manifest-tracked directory,
    300-frame segments, sequential only, SS1.0, shadow 1536.
12. **Recovery watch** — on interruption: scan → resume exact missing
    frames (RECOVERY_GUIDE.md); never re-render valid frames.
13. **Assembly** — `recovery.assemble()`; require ffprobe verified
    (frames/duration/resolution/fps) before proceeding.
14. **Audio** (only if voice supplied) — mix voice + optional original
    SFX/music; loudness check; captions SRT from `captions.py`
    (burn-in only if requested). Otherwise final MP4 has no audio track.
15. **QA gate** — contact sheet + frame inspection: consistency, grip/
    contact, text legibility, caption safe margins, no flicker/morphing;
    score honestly against the benchmark; fix or disclose.
16. **Delivery** — playable-size MP4 in chat + SRT/timing sheet as
    applicable; state method, measured render time, and known limits.
17. **Checkpoint** — source (never MP4s/caches) to GitHub on its own branch
    after user approval; verify remote commit; update studio state docs.
