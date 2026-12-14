"""Shared code-based 3D engine for educational explainer videos.

Modules:
- geometry:  procedural meshes (chamfered boxes, lathes, extrusions, lofts)
- materials: material definition (colour, specular, emissive, alpha)
- renderer:  perspective camera, Lambert+Blinn lighting, planar soft
             shadows, supersampled rasterisation
- animation: easing curves and exact-frame keyframe tracks
"""
from . import geometry, materials, renderer, animation  # noqa: F401
