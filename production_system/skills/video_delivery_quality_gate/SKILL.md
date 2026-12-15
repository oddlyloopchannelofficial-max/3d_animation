# Video Delivery Quality Gate

## Gate artistic quality separately from technical specs

- Treat correct duration, resolution, frame rate and frame count as necessary and never as proof of quality, since a video can pass every spec and still read as primitive or unfinished.

- Score modelling detail, materials, lighting and shadows, environment depth, composition, mechanical clarity and pacing as separate categories from inspected frames, and fail the gate when any one category is weak instead of averaging it away.

- Compare preview frames side by side with the reference the user approved or with the version the user rejected, at similar framing, and name what visibly improved in each weak category before you render in full.

- Inspect asset and environment previews before the full render and rebuild the weak assets first, because a full render on weak assets only makes the rejection more expensive.

- Apply the gate internally and more strictly when the user asks for only the final file with no previews, since no user checkpoint will catch a weak category before delivery.

- Check pacing for understanding at phone size, including hold time or slow motion on the key mechanism and captions and labels that stay readable, instead of judging pacing only by scene count.

- Say plainly when the available engine cannot reach the requested quality level and name the ceiling, instead of delivering a primitive result as finished or quietly lowering the target.

## Plan a playable delivery file before rendering

- Estimate the file size before rendering from the requested bitrate and duration, using megabytes equals megabits per second times seconds divided by eight, so a size problem is planned for rather than discovered after delivery.

- Plan two encodes when that estimate is large, keeping a master at the requested bitrate and preparing a smaller chat encode for delivery.

- Treat about 50 MB as a working ceiling for the chat encode until the user confirms a larger file plays, since on 2026-12-14 a 143 MB file at about 23 Mbps failed to play in chat while a re-encode near 48 MB at about 7.7 Mbps was the recovery, and that smaller size is not yet confirmed playable.

- Encode the chat file as H.264 with yuv420p, a capped maximum bitrate and faststart placement of the index, keeping the requested resolution, frame rate and duration unchanged.

- State the tradeoff in the delivery message when the chat encode uses a lower bitrate than the user specified, and say where the full bitrate master is kept.

- Probe the actual chat file with `ffprobe` for duration, resolution, frame rate, codec, bitrate and byte size before attaching it, and take every number you report from that output.

## Verify the file you actually deliver

- Extract and inspect frames from the chat encode itself and not only from the master, so compression damage to captions, labels, highlights and fine geometry is caught in the file the user receives.

- Decode the delivered file end to end with `ffmpeg` and check for errors, black frames and missing frames before you call it playable.

- Attach the playable encode in the same message that announces the video, and keep any large master secondary instead of making the user ask for a version that plays.

- Report the quality gate result by category with the defects you fixed and any category that still falls short, instead of a single claim that quality checks passed.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Deliver a short representative preview clip first when the user allows previews, so the artistic gate gets a real verdict before the full render budget is spent.

- Offer a hosted link for the full bitrate master when the user wants the master itself.

## Reference

- No detail files sit beside this skill, and `skill.yaml` in the same folder holds the descriptor, evidence and review date to open with `muse.read` when checking why this gate exists.

## System context

- Part of the V6.0 universal production system; master skill is stylized_3d_explainer_video. Semi-realistic benchmark quality (not low-poly) is the gate standard; measured render costs live in rendering_optimization.
