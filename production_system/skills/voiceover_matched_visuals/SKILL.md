# Voiceover Matched Visuals

## Lock the look before long production

- Show a small set of style samples first when the user has not locked a look for a long video.

- Ask the user to choose one style and record that choice as the lock for every later clip.

- Define the color meaning before generating clips and keep that meaning fixed for the whole video.

- Confirm the aspect ratio and quality target with the user and use them for every clip.

- Keep the locked style, color meaning and character rules in the project notes so later clips do not drift.

## Map words to beats

- Measure the real section timings from the voice audio before fixing beats, using silence or phrase detection, and compare total voice length against planned visual length so a timing mismatch is caught before generation budget is spent.

- Anchor visual changes to detected onset points in the narration when exact word timings are unavailable, instead of spacing changes on a fixed grid.

- Read the transcript for the exact time window of the next clip before you write any visual idea.

- Fix three main visuals for each ten second clip before you generate anything.

- Match each visual to the words spoken at that moment and change the visual when the words change.

- Prefer a literal visual that shows what the words name over an abstract metaphor when the user asks for context.

- Use one clear image with full meaning in each beat and avoid crowding a frame with many images.

- Keep only meaningful text such as a date, a product name or a label the words refer to and remove text that adds nothing.

- Make calendar or date visuals move to the correct new date and show the new date clearly.

## Generate and check each clip

- Generate one clip at a time and name the three beats to the user before you generate when the user approves clip by clip.

- Check the generated clip against the three fixed beats and redo only the beat that does not match the words.

- When a scene has no connection to the words or to the previous beat, replace it with a literal scene tied to the same subject.

- Keep scenes fast paced with a new visual about every three seconds when the user asks for high energy.

- Record the file path of each approved clip so the next clip can resume from it.

## Keep continuity across joins

- Start each new clip from where the previous clip ended and do not repeat the previous clip ending.

- Carry the same style, color meaning and character look into the next clip without re-asking about basics already locked.

- Check the join between clips for a repeated image, a jump in style or a break in subject before you move on.

- Deliver the finished work as one combined file when the user prefers a single file over separate clips.

- Keep the combined file in the locked aspect ratio and at the highest practical quality the tools allow.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Lock a short test clip first and use it as the reference for every later clip when consistency matters more than speed.

- Fix the three beats in writing before generation when a clip needs a redo so the redo changes only the failed beat.

- Join approved clips into one file at the end of each minute when the user wants progress without waiting for the full video.

## System context

- Part of the V6.0 universal production system; master skill is stylized_3d_explainer_video. For 3D explainer scripts, beats map to continuous-camera shots and annotation events, not only generated clips.
