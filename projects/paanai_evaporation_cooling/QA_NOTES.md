# QA Notes
Preview defects fixed before full render: camera too close/cropping (pulled
back, reframed), vapour foam too large/opaque (smaller, alpha .12), seep/pore
dots too large/regular (smaller), lid floating too far (reduced offset), sun
out of frame (moved in), washed wall (deepened), tick clipped (moved in),
jug oversized (reduced), heat wisps smoke-like (alpha reduced), ice cube
white (blue tint), empty lower frame (camera/target reframed).
Verified: master 1080x1920 60fps 3600 frames 60.000000s H.264 audio 0,
40,781,091 bytes; light 720x1280 60fps 3600 frames 60.000000s audio 0,
8,023,267 bytes; full decode OK both; pix_fmt yuvj420p (full-range from JPEG
frames, plays normally). Motion mean abs diff per segment 15.06-47.03, all
12 segments genuine motion. Render 3600 frames mean 0.575s/frame wall 2163s.
Limits: stylized below Zack/AI benchmark, zero hero, vapour bubble-like,
steel vessel simple, no score claimed. Silent, no text/captions/watermark.
