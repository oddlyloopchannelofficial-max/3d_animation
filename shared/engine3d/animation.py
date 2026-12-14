"""Deterministic easing and keyframe-track helpers (exact frame counts)."""
import numpy as np


def clamp01(x):
    return min(1.0, max(0.0, float(x)))


def lerp(a, b, t):
    if isinstance(a, (tuple, list, np.ndarray)):
        a, b = np.asarray(a, float), np.asarray(b, float)
        return tuple(a + (b - a) * t)
    return a + (b - a) * t


def smooth(t):
    t = clamp01(t)
    return t * t * (3 - 2 * t)


def smoother(t):
    t = clamp01(t)
    return t * t * t * (t * (t * 6 - 15) + 10)


def ease_out(t):
    t = clamp01(t)
    return 1 - (1 - t) ** 3


def ease_in_out(t):
    return smoother(t)


def seg(frame, f0, f1, ease=smoother):
    """Eased 0..1 progress of `frame` across [f0, f1]."""
    if f1 <= f0:
        return 1.0 if frame >= f1 else 0.0
    return ease((frame - f0) / (f1 - f0))


def track(frame, keys, ease=smoother):
    """Interpolate a keyframe track [(frame, value), ...].

    Values may be scalars or equal-length tuples (camera positions).
    Holds the first/last value outside the keyed range.
    """
    if frame <= keys[0][0]:
        return keys[0][1]
    if frame >= keys[-1][0]:
        return keys[-1][1]
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if f0 <= frame <= f1:
            return lerp(v0, v1, ease((frame - f0) / max(f1 - f0, 1)))
    return keys[-1][1]
