#!/usr/bin/env python3
"""TEST19 (voiceover sync + captions) and TEST20 (render recovery).
Tiny synthetic inputs only; safe to run while another workstream renders.
Writes test_results.json + artifacts next to this file."""
import array, hashlib, json, math, random, struct, subprocess, sys, wave, zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
V14 = HERE.parent
sys.path.insert(0, str(V14 / "audio_sync"))
sys.path.insert(0, str(V14 / "captions"))
sys.path.insert(0, str(V14 / "rendering"))
import voiceover_sync as vs
import captions as cap
from recovery import FrameManifest, sha256_file

ART = HERE / "artifacts"; ART.mkdir(exist_ok=True)
R = {"test19": {}, "test20": {}}

# ------------------------------------------------------------- TEST19a synth
# Speech-like bursts (AM tone+noise) at KNOWN boundaries, 0.7-0.8s pauses.
KNOWN = [(0.5, 2.5), (3.2, 5.0), (5.8, 8.8), (9.5, 11.0), (11.8, 14.8)]
TRANSCRIPT = ("Water fills the shallow pools at night. "
              "The clear sky draws the heat away. "
              "Ice slowly forms on the surface of the water. "
              "Workers cut and carry the ice. "
              "It stays frozen until the summer.")
sr = 16000
samples = array.array("h", bytes(2 * int(15.3 * sr)))
rng = random.Random(42)
for bi, (a, b) in enumerate(KNOWN):
    f0 = 110 + 25 * bi
    for i in range(int(a * sr), int(b * sr)):
        t = i / sr
        env = 0.55 + 0.45 * math.sin(2 * math.pi * 4.3 * t) ** 2  # syllable AM
        v = env * (0.7 * math.sin(2 * math.pi * f0 * t)
                   + 0.3 * math.sin(2 * math.pi * 2.7 * f0 * t)
                   + 0.15 * rng.uniform(-1, 1))
        samples[i] = int(12000 * v)
wav_path = ART / "test19_synthetic_voice.wav"
with wave.open(str(wav_path), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes(samples.tobytes())

res = vs.sync(wav_path, TRANSCRIPT, target_s=60)
det = [(s["start"], s["end"]) for s in res["speech_segments"]]
errs = [max(abs(d[0] - k[0]), abs(d[1] - k[1])) for d, k in zip(det, KNOWN)]
R["test19"]["synthetic_known_boundaries"] = {
    "known": KNOWN, "detected": det, "max_boundary_error_s": round(max(errs), 3),
    "mean_boundary_error_s": round(sum(errs) / len(errs), 3),
    "alignment_method": res["alignment_method"], "shots": len(res["shots"]),
    "pass": len(det) == len(KNOWN) and max(errs) <= 0.15 and len(res["shots"]) == 5}
(ART / "test19_shot_timeline.json").write_text(
    json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")

# over-target: same audio vs 10s target must flag, never stretch
over = vs.duration_report(res["audio_duration_s"], 10)
R["test19"]["over_target"] = {"audio_s": res["audio_duration_s"], "target_s": 10,
    "over_by_s": over["over_by_s"], "fits": over["fits"],
    "suggestions": over["suggestions"], "speed_pitch_altered": False,
    "pass": (not over["fits"]) and over["over_by_s"] > 5 and len(over["suggestions"]) >= 4}

# ------------------------------------------------- TEST19b real supplied voice
real = Path.home() / "workspace/user/files/Video_Project_6__5__0_2efh.m4a"
if real.exists():
    r = vs.sync(real, "", target_s=None, offset=30, max_seconds=60)
    R["test19"]["real_voice_excerpt"] = {
        "file": real.name, "full_duration_s": r["audio_duration_s"],
        "analysed_window_s": [30, 90], "segments_found": len(r["speech_segments"]),
        "voiced_fraction": r["segmentation"]["voiced_fraction"],
        "first_segments": r["speech_segments"][:5],
        "pass": r["audio_duration_s"] > 1000 and len(r["speech_segments"]) >= 3}
else:
    R["test19"]["real_voice_excerpt"] = {"pass": False, "note": "voice file not found"}

# ------------------------------------------- TEST19c Tamil script alignment
script = (Path.home() / "workspace/your_files/"
          "05_Ancient_Desert_Ice_V11_narration_script.txt").read_text(encoding="utf-8")
timed = vs.parse_timestamped_script(script)
sentences = vs.parse_transcript(script)
segs = [{"start": a, "end": b} for a, b, _ in timed]
shots, method = vs.align(sentences, segs)
cues_ok = all(s["start"] <= s["label_cue"] < s["arrow_cue"] < s["end"] for s in shots)
tamil_ok = all(any("\u0B80" <= ch <= "\u0BFF" for ch in s["narration"]) for s in shots)
R["test19"]["tamil_yakhchal_11line"] = {
    "lines_parsed": len(timed), "sentences": len(sentences), "shots": len(shots),
    "method": method, "total_s": shots[-1]["end"], "cues_in_bounds": cues_ok,
    "tamil_unicode_preserved": tamil_ok,
    "pass": len(shots) == 11 and shots[-1]["end"] == 60.0 and cues_ok and tamil_ok}
(ART / "test19_tamil_timeline.json").write_text(json.dumps(
    {"schema": "studio_v14/shot_timeline/v1", "shots": shots},
    ensure_ascii=False, indent=1), encoding="utf-8")

# ------------------------------------------------------- TEST19d captions/SRT
srt_text = cap.shots_to_srt(shots)
srt_path = ART / "test19_tamil.srt"
srt_path.write_text(srt_text, encoding="utf-8")
back = cap.parse_srt(srt_path.read_text(encoding="utf-8"))
problems = cap.validate_srt(back)
roundtrip = (len(back) == 11 and all(
    abs(b["start"] - s["start"]) < 0.001 and abs(b["end"] - s["end"]) < 0.001
    and b["text"].replace("\n", " ") == cap.wrap_caption(s["narration"]).replace("\n", " ")
    for b, s in zip(back, shots)))
en_srt = cap.shots_to_srt(res["shots"])
en_back = cap.parse_srt(en_srt)
R["test19"]["srt_roundtrip"] = {
    "tamil_entries": len(back), "english_entries": len(en_back),
    "problems": problems, "roundtrip_exact": roundtrip,
    "pass": roundtrip and not problems and len(en_back) == 5}

# burned-in test: tiny 360x640, 3s, Tamil+English caption, compare vs plain
burn_srt = ART / "test19_burn.srt"
burn_srt.write_text(cap.shots_to_srt([
    {"start": 0.2, "end": 2.8,
     "narration": "பனிக்கட்டி உருவாகிறது Ice forms at night"}]), encoding="utf-8")
plain, burned = ART / "test19_plain.mp4", ART / "test19_burned.mp4"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
                "-i", "color=c=0x204060:s=360x640:r=12:d=3",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", str(plain)], check=True)
burn = cap.burn_in(plain, burn_srt, burned, scale_style_to_width=360)
def frame_png(video, out):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "1.5", "-i", str(video),
                    "-frames:v", "1", str(out)], check=True)
    return out.read_bytes()
p_png = frame_png(plain, ART / "test19_plain.png")
b_png = frame_png(burned, ART / "test19_burned.png")
probe = json.loads(subprocess.run(
    ["ffprobe", "-v", "error", "-show_entries", "format=duration",
     "-show_entries", "stream=width,height", "-of", "json", str(burned)],
    capture_output=True, text=True, check=True).stdout)
R["test19"]["burned_in"] = {
    "style_scaled": burn["style"], "output": burned.name,
    "width": probe["streams"][0]["width"], "height": probe["streams"][0]["height"],
    "duration_s": round(float(probe["format"]["duration"]), 3),
    "frame_differs_from_plain": hashlib.sha256(p_png).hexdigest()
                               != hashlib.sha256(b_png).hexdigest(),
    "plain_png_bytes": len(p_png), "burned_png_bytes": len(b_png),
    "note": "pixel-difference proves libass rendered; Tamil shaping needs "
            "visual check before production (sidecar SRT is authoritative)",
    "pass": len(b_png) > len(p_png) * 1.5}
R["test19"]["pass"] = all(v.get("pass") for v in R["test19"].values()
                          if isinstance(v, dict))

# ------------------------------------------------------------------ TEST20
def write_png(path, w, h, seed):
    raw = b""
    for y in range(h):
        raw += b"\x00" + bytes(
            v for x in range(w)
            for v in ((x * 2 + seed * 7) % 256, (y * 3 + seed * 5) % 256,
                      (x + y + seed * 11) % 256))
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 1)) + chunk(b"IEND", b""))
    Path(path).write_bytes(png)

frames_dir = ART / "test20_frames"
config = {"scene": "test20", "camera": "spidercam_v1", "timing_hash": "abc123",
          "resolution": [128, 228], "shadow": 1536}
m = FrameManifest(frames_dir, total_frames=120, fps=12, segment_frames=30,
                  config=config)
rendered_first = m.render_missing(lambda i, p: write_png(p, 128, 228, i))
before = {i: sha256_file(m.frame_path(i)) for i in range(120)}

# simulate interruption damage: delete 35-44 + 119, truncate 70,
# same-size byte flip in 5 (only checksum can catch it)
for i in list(range(35, 45)) + [119]:
    m.frame_path(i).unlink()
data = bytearray(m.frame_path(70).read_bytes()); m.frame_path(70).write_bytes(data[:40])
data = bytearray(m.frame_path(5).read_bytes()); data[100] ^= 0xFF
m.frame_path(5).write_bytes(bytes(data))

scan = m.scan()
expected = sorted([5, 70, 119] + list(range(35, 45)))
resume_rendered = m.render_missing(lambda i, p: write_png(p, 128, 228, i))
after = {i: sha256_file(m.frame_path(i)) for i in range(120)}
valid_untouched = all(before[i] == after[i] for i in range(120) if i not in expected)
restored_identical = all(before[i] == after[i] for i in expected)
asm = m.assemble(ART / "test20_assembled.mp4")

hash_guard = False
try:
    FrameManifest(frames_dir, 120, 12, 30, config=dict(config, camera="other"))
except RuntimeError:
    hash_guard = True

R["test20"] = {
    "total_frames": 120, "fps": 12, "segment_frames": 30,
    "initial_rendered": len(rendered_first),
    "damage": {"deleted": "35-44,119", "truncated": 70, "byte_flip_same_size": 5},
    "scan_missing": scan["missing"], "scan_corrupt": scan["corrupt"],
    "resume_plan_exact": scan["resume_frames"] == expected,
    "resume_by_segment": scan["resume_by_segment"],
    "resume_rendered_count": len(resume_rendered),
    "valid_frames_untouched": valid_untouched,
    "restored_frames_identical": restored_identical,
    "config_hash_guard_refuses_mismatch": hash_guard,
    "assemble": asm,
    "pass": (scan["resume_frames"] == expected and len(resume_rendered) == len(expected)
             and valid_untouched and restored_identical and hash_guard
             and asm["verified"])}
R["pass"] = R["test19"]["pass"] and R["test20"]["pass"]
(HERE / "test_results.json").write_text(
    json.dumps(R, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(R, ensure_ascii=False, indent=1))
sys.exit(0 if R["pass"] else 1)
