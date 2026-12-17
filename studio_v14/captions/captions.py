#!/usr/bin/env python3
"""V14 captions: shot timeline / transcript timings -> SRT (Tamil Unicode +
English), SRT round-trip validation, and optional burned-in captions via the
ffmpeg subtitles (libass) filter with mobile-safe margins.

Safe-margin defaults for 1080x1920 vertical mobile:
  Alignment=2 (bottom-centre), MarginV=140 (~7% height, above platform UI),
  MarginL/R=60, FontSize=54 at 1080 wide, white text, black outline 3,
  semi-transparent box (BorderStyle=3) optional.
Font: Noto Sans Tamil is installed on this VM (fc-list verified 2026-12-17);
libass falls back per-glyph for English. Tamil shaping depends on libass/
HarfBuzz — visually verify a burned frame before production use; the SRT
sidecar is always the authoritative caption deliverable.
"""
import argparse, json, re, subprocess, sys
from pathlib import Path

def fmt_srt(t):
    h, rem = divmod(max(0.0, t), 3600)
    m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{s:06.3f}".replace(".", ",")

def _parse_ts(ts):
    h, m, rest = ts.split(":")
    s, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000.0

def wrap_caption(text, max_chars=32, max_lines=2):
    """Word-wrap; Tamil words are long, so max_chars is generous. Lines past
    max_lines are folded into the last line (never truncated/lost)."""
    words, lines, cur = text.split(), [], ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if len(cand) <= max_chars or not cur:
            cur = cand
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    if len(lines) > max_lines:
        lines = lines[:max_lines - 1] + [" ".join(lines[max_lines - 1:])]
    return "\n".join(lines)

def shots_to_srt(shots, wrap=True, max_chars=32):
    out = []
    for i, sh in enumerate(shots):
        text = sh["narration"].strip()
        if wrap:
            text = wrap_caption(text, max_chars=max_chars)
        out.append(f"{i + 1}\n{fmt_srt(sh['start'])} --> {fmt_srt(sh['end'])}\n{text}\n")
    return "\n".join(out)

def parse_srt(text):
    entries = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [l for l in block.splitlines() if l.strip()]
        if len(lines) < 3 or "-->" not in lines[1]:
            continue
        a, b = [p.strip() for p in lines[1].split("-->")]
        entries.append({"index": int(lines[0]), "start": _parse_ts(a),
                        "end": _parse_ts(b), "text": "\n".join(lines[2:])})
    return entries

def validate_srt(entries):
    problems = []
    prev_end = -1.0
    for e in entries:
        if e["end"] <= e["start"]:
            problems.append(f"entry {e['index']}: end<=start")
        if e["start"] < prev_end - 1e-9:
            problems.append(f"entry {e['index']}: overlaps previous")
        if not e["text"].strip():
            problems.append(f"entry {e['index']}: empty text")
        prev_end = max(prev_end, e["end"])
    return problems

MOBILE_STYLE = {
    "FontName": "Noto Sans Tamil", "FontSize": 54, "PrimaryColour": "&H00FFFFFF",
    "OutlineColour": "&H00000000", "BackColour": "&H80000000",
    "BorderStyle": 3, "Outline": 2, "Shadow": 0, "Alignment": 2,
    "MarginL": 60, "MarginR": 60, "MarginV": 140, "Bold": 1,
}

def burn_in(video_in, srt_path, video_out, style=None, scale_style_to_width=None):
    """Burn SRT into video with libass. style values are ASS force_style;
    FontSize/Margins are in script-resolution pixels — scale_style_to_width
    rescales them proportionally for test clips narrower than 1080."""
    st = dict(MOBILE_STYLE); st.update(style or {})
    if scale_style_to_width and scale_style_to_width != 1080:
        f = scale_style_to_width / 1080.0
        for k in ("FontSize", "MarginL", "MarginR", "MarginV", "Outline"):
            st[k] = max(1, round(st[k] * f))
    force = ",".join(f"{k}={v}" for k, v in st.items())
    srt_esc = str(Path(srt_path).resolve()).replace("\\", "/").replace(":", "\\:")
    vf = f"subtitles='{srt_esc}':force_style='{force}'"
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(video_in),
           "-vf", vf, "-c:a", "copy", str(video_out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg burn-in failed: {r.stderr[-500:]}")
    return {"output": str(video_out), "filter": vf, "style": st}

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("timeline_json", help="shot timeline JSON from voiceover_sync.py")
    ap.add_argument("--out", required=True, help="output .srt")
    ap.add_argument("--max-chars", type=int, default=32)
    ap.add_argument("--no-wrap", action="store_true")
    a = ap.parse_args()
    data = json.loads(Path(a.timeline_json).read_text(encoding="utf-8"))
    shots = data["shots"] if isinstance(data, dict) else data
    srt = shots_to_srt(shots, wrap=not a.no_wrap, max_chars=a.max_chars)
    Path(a.out).write_text(srt, encoding="utf-8")
    problems = validate_srt(parse_srt(srt))
    print(json.dumps({"srt": a.out, "entries": len(shots), "problems": problems},
                     ensure_ascii=False))
    sys.exit(1 if problems else 0)
