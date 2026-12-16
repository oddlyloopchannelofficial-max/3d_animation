#!/usr/bin/env python3
"""Narration -> cinematic beat timeline generator for 3D explainer production.

Input: JSON list of narration segments:
  [{"text": "...", "hero": "yakhchal_dome", "label": "YAKHCHĀL",
    "camera": "descend", "effect": "outline", "slowmo": false,
    "cue_word": "யக்சால்", "duration": 6.0}, ...]
duration optional: estimated from word count at --wps words/second.
Output: timeline JSON with per-beat start/end, word-level cue time for the
cue_word (proportional position inside the segment), camera target, label
window, slow-motion flag, and an SRT subtitle file.

Concept adapted (own implementation) from word-timed visual hits in
Moh4696/cinematic-skill (MIT). No code copied.
"""
import argparse, json, sys

def est_duration(text, wps):
    words = max(1, len(text.split()))
    return round(words / wps, 3)

def cue_offset(text, cue_word, duration):
    if not cue_word:
        return 0.0
    words = text.split()
    for i, w in enumerate(words):
        if cue_word in w:
            return round(duration * i / max(1, len(words)), 3)
    return 0.0

def fmt_srt(t):
    h, rem = divmod(t, 3600); m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{s:06.3f}".replace(".", ",")

def build(segments, wps=2.4, total=None):
    beats, t = [], 0.0
    for i, seg in enumerate(segments):
        dur = seg.get("duration") or est_duration(seg["text"], wps)
        beat = {
            "index": i, "start": round(t, 3), "end": round(t + dur, 3),
            "duration": dur, "text": seg["text"],
            "hero": seg.get("hero"), "label": seg.get("label"),
            "camera": seg.get("camera", "travel"),
            "effect": seg.get("effect"), "slowmo": bool(seg.get("slowmo")),
            "cue_time": round(t + cue_offset(seg["text"], seg.get("cue_word"), dur), 3),
            "cue_word": seg.get("cue_word"),
        }
        beats.append(beat); t += dur
    if total and beats:
        scale = total / t
        for b in beats:
            for k in ("start", "end", "duration", "cue_time"):
                b[k] = round(b[k] * scale, 3)
        t = total
    return {"total_duration": round(t, 3), "beats": beats}

def to_srt(timeline):
    out = []
    for b in timeline["beats"]:
        out.append(f"{b['index']+1}\n{fmt_srt(b['start'])} --> {fmt_srt(b['end'])}\n{b['text']}\n")
    return "\n".join(out)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("input"); ap.add_argument("--wps", type=float, default=2.4)
    ap.add_argument("--total", type=float); ap.add_argument("--srt")
    a = ap.parse_args()
    segs = json.load(open(a.input, encoding="utf-8"))
    tl = build(segs, a.wps, a.total)
    json.dump(tl, sys.stdout, ensure_ascii=False, indent=1); print()
    if a.srt:
        open(a.srt, "w", encoding="utf-8").write(to_srt(tl))
