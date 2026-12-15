"""Procedural synchronized sound design (original synthesis, no samples).

Generates a 50 s stereo 48 kHz WAV: engine/road bed, tire skid, whoosh
transitions, electronic pulses, valve clicks and hydraulic noise, timed
to the V4 storyboard.  Illustrative sound design, not recorded audio.
"""
import math
import wave

import numpy as np

SR = 48000
DUR = 50.0


def _noise(rng, n):
    return rng.standard_normal(n)


def _lowpass(x, alpha):
    y = np.empty_like(x)
    acc = 0.0
    for i, v in enumerate(x):
        acc += alpha * (v - acc)
        y[i] = acc
    return y


def _env(n, attack, release):
    e = np.ones(n)
    a = int(attack * SR); r = int(release * SR)
    if a > 0:
        e[:a] = np.linspace(0, 1, a) ** 1.5
    if r > 0:
        e[-r:] *= np.linspace(1, 0, r) ** 1.5
    return e


def build_sfx(path):
    rng = np.random.default_rng(42)
    n = int(DUR * SR)
    t = np.arange(n) / SR
    mix = np.zeros((n, 2))

    def add(sig, start, gain=1.0, pan=0.0):
        i0 = int(start * SR)
        i1 = min(n, i0 + len(sig))
        if i1 <= i0:
            return
        s = sig[:i1 - i0] * gain
        mix[i0:i1, 0] += s * math.sqrt((1 - pan) / 2) * 1.414
        mix[i0:i1, 1] += s * math.sqrt((1 + pan) / 2) * 1.414

    def bed(start, dur, gain, engine_hz=55.0):
        m = int(dur * SR)
        tt = np.arange(m) / SR
        road = _lowpass(_noise(rng, m), 0.08) * 2.2
        eng = (np.sin(2 * np.pi * engine_hz * tt) * 0.5
               + np.sin(2 * np.pi * engine_hz * 2.02 * tt) * 0.22
               + np.sin(2 * np.pi * engine_hz * 3.01 * tt) * 0.10)
        add((road * 0.35 + eng * 0.30) * _env(m, 0.4, 0.6), start, gain)

    def skid(start, dur, gain=0.5):
        m = int(dur * SR)
        tt = np.arange(m) / SR
        tone = np.sin(2 * np.pi * (1350 + 250 * np.sin(2 * np.pi * 7 * tt)) * tt)
        hiss = _noise(rng, m) - _lowpass(_noise(rng, m), 0.25)
        add((tone * 0.16 + hiss * 0.30) * _env(m, 0.06, 0.35), start, gain)

    def whoosh(start, dur=0.9, gain=0.20):
        m = int(dur * SR)
        x = _lowpass(_noise(rng, m), 0.12)
        sweep = np.sin(np.linspace(0, math.pi, m)) ** 2
        add(x * sweep * 2.4, start, gain)

    def pulse(start, freq=1560.0, dur=0.16, gain=0.16):
        m = int(dur * SR)
        tt = np.arange(m) / SR
        add(np.sin(2 * np.pi * freq * tt) * np.exp(-tt * 22), start, gain)

    def click(start, gain=0.30):
        m = int(0.05 * SR)
        tt = np.arange(m) / SR
        add((np.sin(2 * np.pi * 2400 * tt) * 0.6 + _noise(rng, m) * 0.4)
            * np.exp(-tt * 160), start, gain)

    def hydraulic(start, dur, gain=0.16):
        m = int(dur * SR)
        x = _lowpass(_noise(rng, m), 0.05) * 2.6
        tt = np.arange(m) / SR
        x *= 0.75 + 0.25 * np.sin(2 * np.pi * 3.2 * tt)
        add(x * _env(m, 0.25, 0.4), start, gain)

    # Scene 1: driving, braking, skid
    bed(0.0, 5.2, 0.55)
    skid(3.45, 1.5, 0.55)
    whoosh(4.7, 1.0, 0.16)
    # Scene 2: mechanical reveal
    whoosh(5.6, 1.2, 0.14)
    click(7.6, 0.18); click(9.2, 0.18); click(10.8, 0.22)
    hydraulic(10.6, 1.2, 0.08)
    # Scene 3: sensor pulses accelerating then slowing
    tt = 12.6
    interval = 0.42
    while tt < 18.6:
        pulse(tt, 1480, 0.13, 0.13)
        tt += interval
        interval = min(0.85, interval * 1.07)
    # Scene 4: signal travel
    for i in range(7):
        pulse(19.4 + i * 0.42, 1180 + i * 90, 0.15, 0.15)
    whoosh(22.8, 1.0, 0.13)
    # Scene 5: hold (quiet), reduction (valve clicks + hydraulic), restore
    click(24.3, 0.26)
    hydraulic(24.2, 2.6, 0.05)
    for i in range(9):
        click(27.2 + i * 0.42, 0.30)
    hydraulic(27.0, 4.0, 0.17)
    for i in range(7):
        click(31.3 + i * 0.5, 0.24)
    hydraulic(31.0, 3.8, 0.13)
    whoosh(34.6, 1.0, 0.15)
    # Scene 6: ABS braking + steering
    bed(35.0, 8.2, 0.50)
    for i in range(10):
        click(36.4 + i * 0.16, 0.13)
    skid(37.8, 0.7, 0.16)
    # Scene 7: comparison
    bed(43.0, 7.0, 0.48)
    skid(44.9, 1.8, 0.42)
    for i in range(8):
        click(44.2 + i * 0.16, 0.11)
    whoosh(48.6, 1.3, 0.12)

    # gentle master fade + peak normalize to -3 dBFS
    fade = _env(n, 0.05, 0.8)
    mix *= fade[:, None]
    peak = np.max(np.abs(mix)) or 1.0
    mix *= (10 ** (-3 / 20)) / peak
    pcm = (np.clip(mix, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())
    return path


if __name__ == "__main__":
    import sys
    print(build_sfx(sys.argv[1] if len(sys.argv) > 1 else "sfx.wav"))
