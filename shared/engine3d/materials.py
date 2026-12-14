"""Material definition for the explainer renderer.

Colours are linear-ish RGB in 0..1, tuned by eye against preview stills.
`spec`/`shininess` drive a Blinn specular term; `emissive` is added after
lighting (window panes, fluid glow, force indicators); `alpha` < 1 puts
the item in the transparent pass.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Material:
    color: tuple
    spec: float = 0.0
    shininess: float = 24.0
    emissive: tuple = (0.0, 0.0, 0.0)
    alpha: float = 1.0


def hexcol(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
