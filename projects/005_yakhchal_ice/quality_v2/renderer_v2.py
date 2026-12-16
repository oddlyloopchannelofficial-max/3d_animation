"""Renderer V2 (quality correction round, Project 005). Based on engine2; prod.py untouched.
Upgrades: 2048 PCF 3x3 shadows + normal offset, texture-luminance bump (cotangent frame),
animated water ripple normals, fresnel/translucency/spec-boost material controls,
height+distance haze with sun inscatter, split-tone cinematic grade.

Pipeline: shadow map -> HDR MSAA scene pass (PBR-style GGX + environment
gradient reflections + fog + selective yellow highlight) -> bloom ->
ACES tonemap composite.  Every frame is a pure function of its frame index.
"""
import math
import numpy as np
import moderngl

from geometry import mat_look_at, mat_perspective, mat_ortho

YELLOW = (1.0, 0.831, 0.0)  # #FFD400


def srgb_to_linear(c):
    c = np.asarray(c, dtype=np.float64)
    return tuple(np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4))


def hex_color(h):
    h = h.lstrip("#")
    return srgb_to_linear(tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)))


VERT = """
#version 330
in vec3 in_pos;
in vec3 in_norm;
in vec2 in_uv;
uniform mat4 u_mvp;
uniform mat4 u_model;
uniform mat3 u_normal_mat;
uniform vec2 u_uv_scale;
uniform vec2 u_uv_offset;
out vec3 v_world;
out vec3 v_norm;
out vec2 v_uv;
void main() {
    vec4 wp = u_model * vec4(in_pos, 1.0);
    v_world = wp.xyz;
    v_norm = u_normal_mat * in_norm;
    v_uv = in_uv * u_uv_scale + u_uv_offset;
    gl_Position = u_mvp * vec4(in_pos, 1.0);
}
"""

FRAG = """
#version 330
in vec3 v_world;
in vec3 v_norm;
in vec2 v_uv;
out vec4 f_color;

uniform vec3 u_cam;
uniform vec3 u_color;
uniform float u_roughness;
uniform float u_metalness;
uniform float u_alpha;
uniform vec3 u_emissive;
uniform float u_emissive_strength;
uniform float u_clearcoat;
uniform float u_highlight;      // 0..1 golden-yellow highlight amount
uniform vec3 u_highlight_color;
uniform sampler2D u_tex;
uniform float u_use_tex;
uniform float u_alpha_test;
uniform vec4 u_clip;            // xyz normal, w constant; discard if dot<0 when u_clip_on
uniform float u_clip_on;
uniform vec3 u_sun_dir;
uniform vec3 u_sun_color;
uniform vec3 u_fill_dir;
uniform vec3 u_fill_color;
uniform vec3 u_sky_color;
uniform vec3 u_ground_color;
uniform vec3 u_fog_color;
uniform float u_fog_density;
uniform sampler2D u_shadow_map;
uniform sampler2D u_env_tex;
uniform float u_use_env;
uniform mat4 u_shadow_vp;
uniform float u_shadow_strength;
uniform float u_time;
uniform float u_bump_strength;
uniform float u_fresnel_strength;
uniform float u_translucency;
uniform float u_spec_boost;
uniform float u_ripple;
uniform float u_reflect_strength;

vec3 env_gradient(vec3 dir) {
    if (u_use_env > 0.5) {
        vec2 euv = vec2(atan(dir.z, dir.x) / 6.28318 + 0.5,
                        acos(clamp(dir.y, -1.0, 1.0)) / 3.14159);
        return pow(texture(u_env_tex, euv).rgb, vec3(2.2)) * 0.5;
    }
    float t = clamp(dir.y * 0.5 + 0.5, 0.0, 1.0);
    vec3 col = mix(u_ground_color, u_sky_color, pow(t, 1.4));
    float sun = pow(max(dot(dir, u_sun_dir), 0.0), 90.0);
    col += u_sun_color * sun * 1.6;
    float horizon = pow(1.0 - abs(dir.y), 6.0);
    col += u_fog_color * horizon * 0.55;
    return col;
}

float shadow_factor(vec3 wp, vec3 n) {
    vec4 sp = u_shadow_vp * vec4(wp, 1.0);
    vec3 proj = sp.xyz / sp.w * 0.5 + 0.5;
    if (proj.z > 1.0 || proj.x < 0.0 || proj.x > 1.0 || proj.y < 0.0 || proj.y > 1.0)
        return 1.0;
    float bias = max(0.0009 * (1.0 - dot(n, u_sun_dir)), 0.00025);
    float sum = 0.0;
    vec2 texel = 1.0 / vec2(textureSize(u_shadow_map, 0));
    for (int x = -1; x <= 1; x++)
        for (int y = -1; y <= 1; y++) {
            float d = texture(u_shadow_map, proj.xy + vec2(x, y) * texel * 1.6).r;
            sum += (proj.z - bias > d) ? 0.0 : 1.0;
        }
    float s = sum / 9.0;
    return mix(1.0, s, u_shadow_strength);
}

void main() {
    if (u_clip_on > 0.5 && dot(u_clip.xyz, v_world) + u_clip.w < 0.0) discard;
    vec3 base = u_color;
    if (u_use_tex > 0.5) {
        vec4 tex = texture(u_tex, v_uv);
        if (u_alpha_test > 0.0 && tex.a < u_alpha_test) discard;
        base *= pow(tex.rgb, vec3(2.2));
    }
    vec3 n = normalize(v_norm);
    vec3 v = normalize(u_cam - v_world);
    if (dot(n, v) < 0.0) n = -n;
    // procedural bump from texture luminance (cotangent frame)
    if (u_use_tex > 0.5 && u_bump_strength > 0.001) {
        float e = 1.5 / 512.0;
        float h0 = dot(texture(u_tex, v_uv).rgb, vec3(0.333));
        float hx = dot(texture(u_tex, v_uv + vec2(e, 0.0)).rgb, vec3(0.333)) - h0;
        float hy = dot(texture(u_tex, v_uv + vec2(0.0, e)).rgb, vec3(0.333)) - h0;
        vec3 dpdx = dFdx(v_world); vec3 dpdy = dFdy(v_world);
        vec2 duvdx = dFdx(v_uv); vec2 duvdy = dFdy(v_uv);
        vec3 t = dpdx * duvdy.y - dpdy * duvdx.y;
        vec3 b = dpdy * duvdx.x - dpdx * duvdy.x;
        float tl = length(t); float bl = length(b);
        if (tl > 1e-6 && bl > 1e-6) {
            n = normalize(n - (t / tl * hx + b / bl * hy) * u_bump_strength * 14.0);
        }
    }
    // animated water ripple normals (world-space waves)
    if (u_ripple > 0.001) {
        vec2 q = v_world.xz;
        float w1 = sin(q.x * 6.1 + u_time * 2.6) * cos(q.y * 5.3 - u_time * 2.1);
        float w2 = sin((q.x + q.y) * 11.7 - u_time * 3.7);
        float w3 = sin(q.x * 23.0 - q.y * 17.0 + u_time * 5.2);
        n = normalize(n + vec3(w1 * 0.55 + w3 * 0.18, 0.0, w2 * 0.55 - w3 * 0.15) * u_ripple);
    }

    float rough = clamp(u_roughness, 0.04, 1.0);
    float metal = clamp(u_metalness, 0.0, 1.0);
    vec3 f0 = mix(vec3(0.04), base, metal);

    // hemisphere ambient + environment reflection
    vec3 ambient = mix(u_ground_color, u_sky_color, n.y * 0.5 + 0.5);
    vec3 col = base * ambient * (1.0 - metal * 0.85);
    vec3 refl = reflect(-v, n);
    float fres = pow(1.0 - max(dot(n, v), 0.0), 5.0);
    vec3 env = env_gradient(refl);
    col += env * mix(f0, vec3(1.0), clamp(fres * u_fresnel_strength, 0.0, 1.0)) * (1.0 - rough * 0.82) * (0.16 + 0.72 * metal + 0.5 * u_clearcoat) * u_reflect_strength;

    // sun (GGX-ish)
    vec3 l = u_sun_dir;
    vec3 h = normalize(l + v);
    float ndl = max(dot(n, l), 0.0);
    float ndh = max(dot(n, h), 0.0);
    float a = rough * rough;
    float denom = ndh * ndh * (a * a - 1.0) + 1.0;
    float ggx = (a * a) / (3.14159 * denom * denom + 1e-5);
    float sh = shadow_factor(v_world + n * 0.025, n);
    vec3 spec = u_sun_color * ggx * ndl * mix(f0, vec3(1.0), pow(1.0 - max(dot(h, v), 0.0), 5.0)) * u_spec_boost;
    float wrap = u_translucency * 0.65;
    float ndl_w = clamp((dot(n, l) + wrap) / (1.0 + wrap), 0.0, 1.0);
    float back = pow(max(dot(v, -l), 0.0), 3.0) * u_translucency;
    col += (base * u_sun_color * mix(ndl, ndl_w, u_translucency) * (1.0 - metal) + spec) * sh;
    col += base * u_sun_color * back * 0.85 * sh;   // light transmitted through ice/foliage edges
    // clearcoat lobe
    float cc = pow(ndh, 240.0) * u_clearcoat * ndl;
    col += u_sun_color * cc * sh * 0.9;

    // fill / rim
    float ndl2 = max(dot(n, u_fill_dir), 0.0);
    col += base * u_fill_color * ndl2 * (1.0 - metal * 0.6);
    float rim = pow(1.0 - max(dot(n, v), 0.0), 3.0);
    col += u_fill_color * rim * 0.16;

    col += u_emissive * u_emissive_strength;

    // golden-yellow highlight: emissive lift + fresnel rim, geometry stays readable
    if (u_highlight > 0.001) {
        float pulse = 0.85 + 0.15 * sin(u_time * 7.0);
        col = mix(col, col * 0.72 + u_highlight_color * 0.85, u_highlight * 0.30 * pulse);
        col += u_highlight_color * rim * u_highlight * 0.85 * pulse;
        col += u_highlight_color * u_highlight * 0.12 * pulse;
    }

    // atmospheric depth: distance haze + low height haze + sun inscatter
    vec3 to_frag = v_world - u_cam;
    float dist = length(to_frag);
    float fog = 1.0 - exp(-u_fog_density * u_fog_density * dist * dist);
    float height_haze = exp(-max(v_world.y, 0.0) * 0.10) * (1.0 - exp(-dist * 0.010)) * 0.20;
    float inscatter = pow(max(dot(normalize(to_frag), u_sun_dir), 0.0), 6.0);
    vec3 haze_col = mix(u_fog_color, u_sun_color * 0.42, inscatter * 0.65);
    col = mix(col, haze_col, clamp(fog + height_haze * (1.0 - fog), 0.0, 0.92));

    f_color = vec4(col, u_alpha);
}
"""

SHADOW_VERT = """
#version 330
in vec3 in_pos;
uniform mat4 u_mvp;
void main() { gl_Position = u_mvp * vec4(in_pos, 1.0); }
"""
SHADOW_FRAG = """
#version 330
out vec4 f;
void main() { f = vec4(gl_FragCoord.z, 0.0, 0.0, 1.0); }
"""

SKY_VERT = """
#version 330
in vec2 in_pos;
out vec2 v_ndc;
void main() { v_ndc = in_pos; gl_Position = vec4(in_pos, 0.9999, 1.0); }
"""
SKY_FRAG = """
#version 330
in vec2 v_ndc;
out vec4 f;
uniform mat4 u_inv_vp;
uniform vec3 u_cam;
uniform vec3 u_sun_dir;
uniform vec3 u_sun_color;
uniform vec3 u_sky_top;
uniform vec3 u_sky_horizon;
uniform vec3 u_ground_color;
void main() {
    vec4 p = u_inv_vp * vec4(v_ndc, 1.0, 1.0);
    vec3 dir = normalize(p.xyz / p.w - u_cam);
    float t = clamp(dir.y, -1.0, 1.0);
    vec3 col;
    if (t >= 0.0) col = mix(u_sky_horizon, u_sky_top, pow(t, 0.62));
    else col = mix(u_sky_horizon, u_ground_color, pow(-t, 0.5));
    float sd = max(dot(dir, u_sun_dir), 0.0);
    col += u_sun_color * (pow(sd, 600.0) * 5.0 + pow(sd, 90.0) * 0.85 + pow(sd, 18.0) * 0.34 + pow(sd, 3.0) * 0.12);
    // soft stylized clouds: layered value bands
    float cl = sin(dir.x * 7.0 + dir.y * 22.0) * sin(dir.z * 5.0 - dir.y * 14.0);
    float cloud = smoothstep(0.55, 0.95, cl) * smoothstep(0.02, 0.22, dir.y) * 0.16;
    col = mix(col, vec3(1.05, 1.03, 1.0), cloud);
    f = vec4(col, 1.0);
}
"""

PART_VERT = """
#version 330
in vec2 in_corner;
in vec3 in_center;
in float in_size;
in vec4 in_color;
uniform mat4 u_vp;
uniform vec3 u_cam_right;
uniform vec3 u_cam_up;
out vec2 v_uv;
out vec4 v_color;
void main() {
    v_uv = in_corner * 0.5 + 0.5;
    v_color = in_color;
    vec3 wp = in_center + (u_cam_right * in_corner.x + u_cam_up * in_corner.y) * in_size;
    gl_Position = u_vp * vec4(wp, 1.0);
}
"""
PART_FRAG = """
#version 330
in vec2 v_uv;
in vec4 v_color;
out vec4 f;
void main() {
    float d = length(v_uv - 0.5) * 2.0;
    float a = smoothstep(1.0, 0.15, d) * v_color.a;
    if (a < 0.003) discard;
    f = vec4(v_color.rgb, a);
}
"""

POST_VERT = """
#version 330
in vec2 in_pos;
out vec2 v_uv;
void main() { v_uv = in_pos * 0.5 + 0.5; gl_Position = vec4(in_pos, 0.0, 1.0); }
"""
BLUR_FRAG = """
#version 330
in vec2 v_uv;
out vec4 f;
uniform sampler2D u_tex;
uniform vec2 u_dir;
uniform float u_threshold;
void main() {
    vec3 c = texture(u_tex, v_uv).rgb;
    if (u_threshold > 0.0) {
        float lum = max(c.r, max(c.g, c.b));
        float k = smoothstep(u_threshold, u_threshold + 0.55, lum);
        c *= k;
    }
    vec2 o1 = u_dir * 1.3846;
    vec2 o2 = u_dir * 3.2308;
    vec3 s = c * 0.2270;
    s += texture(u_tex, v_uv + o1).rgb * 0.3162;
    s += texture(u_tex, v_uv - o1).rgb * 0.3162;
    s += texture(u_tex, v_uv + o2).rgb * 0.0703;
    s += texture(u_tex, v_uv - o2).rgb * 0.0703;
    if (u_threshold > 0.0) {
        // neighbours were not thresholded; approximate by scaling
        s = c * 0.2270 + (s - c * 0.2270) * clamp(max(c.r, max(c.g, c.b)), 0.0, 1.0);
    }
    f = vec4(s, 1.0);
}
"""
COMPOSITE_FRAG = """
#version 330
in vec2 v_uv;
out vec4 f;
uniform sampler2D u_scene;
uniform sampler2D u_bloom;
uniform float u_bloom_strength;
uniform float u_exposure;
uniform float u_vignette;
vec3 aces(vec3 x) {
    return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
}
void main() {
    vec2 px = 1.0 / vec2(textureSize(u_scene, 0));
    vec3 col = (texture(u_scene, v_uv + px * vec2(-0.5, -0.5)).rgb
              + texture(u_scene, v_uv + px * vec2(0.5, -0.5)).rgb
              + texture(u_scene, v_uv + px * vec2(-0.5, 0.5)).rgb
              + texture(u_scene, v_uv + px * vec2(0.5, 0.5)).rgb) * 0.25;
    col += texture(u_bloom, v_uv).rgb * u_bloom_strength;
    col *= u_exposure;
    col = aces(col);
    float lum = dot(col, vec3(0.299, 0.587, 0.114));
    col = mix(vec3(lum), col, 1.04);           // controlled saturation (was 1.10)
    // split tone: warm highlights, cool teal shadows; gentle S-curve
    col += vec3(0.028, 0.012, -0.018) * smoothstep(0.45, 1.0, lum);
    col += vec3(-0.012, 0.006, 0.026) * (1.0 - smoothstep(0.0, 0.45, lum));
    col = mix(col, col * col * (3.0 - 2.0 * col), 0.22);
    col = pow(col, vec3(1.0 / 2.2));
    float d = distance(v_uv, vec2(0.5, 0.52));
    col *= 1.0 - u_vignette * smoothstep(0.55, 1.05, d);
    f = vec4(col, 1.0);
}
"""


class Material:
    def __init__(self, color="#ffffff", roughness=0.55, metalness=0.0,
                 emissive="#000000", emissive_strength=0.0, alpha=1.0,
                 clearcoat=0.0, texture=None, tex_repeat=(1.0, 1.0), alpha_test=0.0):
        self.color = hex_color(color) if isinstance(color, str) else color
        self.roughness = roughness
        self.metalness = metalness
        self.emissive = hex_color(emissive) if isinstance(emissive, str) else emissive
        self.emissive_strength = emissive_strength
        self.alpha = alpha
        self.clearcoat = clearcoat
        self.texture = texture
        self.tex_repeat = tex_repeat
        self.alpha_test = alpha_test

    def copy(self, **kw):
        m = Material.__new__(Material)
        m.__dict__.update(self.__dict__)
        m.__dict__.update(kw)
        return m


class Item:
    __slots__ = ("mesh", "material", "matrix", "highlight", "cast_shadow",
                 "transparent", "additive", "clip", "uv_offset", "depth_write")

    def __init__(self, mesh, material, matrix, highlight=0.0, cast_shadow=True,
                 transparent=False, additive=False, clip=None, uv_offset=(0.0, 0.0),
                 depth_write=True):
        self.mesh = mesh
        self.material = material
        self.matrix = matrix
        self.highlight = highlight
        self.cast_shadow = cast_shadow
        self.transparent = transparent or material.alpha < 0.999
        self.additive = additive
        self.clip = clip
        self.uv_offset = uv_offset
        self.depth_write = depth_write


class Environment:
    def __init__(self):
        self.sun_dir = np.array([-0.45, 0.78, 0.55]); self.sun_dir /= np.linalg.norm(self.sun_dir)
        self.sun_color = tuple(np.array(hex_color("#ffedd0")) * 3.1)
        self.fill_dir = np.array([0.6, 0.35, -0.7]); self.fill_dir /= np.linalg.norm(self.fill_dir)
        self.fill_color = tuple(np.array(hex_color("#bcd6ff")) * 0.38)
        self.sky_top = tuple(np.array(hex_color("#2e6db4")) * 1.25)
        self.sky_horizon = tuple(np.array(hex_color("#cfe4f2")) * 1.05)
        self.sky_ambient = tuple(np.array(hex_color("#9fc3e8")) * 0.46)
        self.ground_ambient = tuple(np.array(hex_color("#6d7a63")) * 0.42)
        self.fog_color = tuple(np.array(hex_color("#c3d9ea")) * 1.02)
        self.fog_density = 0.011
        self.exposure = 1.12
        self.bloom_strength = 0.38
        self.vignette = 0.32
        self.shadow_radius = 16.0
        self.shadow_strength = 0.92


class Renderer:
    def __init__(self, width, height, supersample=1.25, shadow_size=2048):
        self.w, self.h = width, height
        self.sw = int(round(width * supersample / 2) * 2)
        self.sh = int(round(height * supersample / 2) * 2)
        self.supersample = supersample
        self.ctx = moderngl.create_standalone_context()
        ctx = self.ctx
        self.prog = ctx.program(vertex_shader=VERT, fragment_shader=FRAG)
        self.shadow_prog = ctx.program(vertex_shader=SHADOW_VERT, fragment_shader=SHADOW_FRAG)
        self.sky_prog = ctx.program(vertex_shader=SKY_VERT, fragment_shader=SKY_FRAG)
        self.part_prog = ctx.program(vertex_shader=PART_VERT, fragment_shader=PART_FRAG)
        self.blur_prog = ctx.program(vertex_shader=POST_VERT, fragment_shader=BLUR_FRAG)
        self.comp_prog = ctx.program(vertex_shader=POST_VERT, fragment_shader=COMPOSITE_FRAG)

        quad = np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype="f4")
        self.quad_vbo = ctx.buffer(quad.tobytes())
        self.sky_vao = ctx.vertex_array(self.sky_prog, [(self.quad_vbo, "2f", "in_pos")])
        self.post_vao_blur = ctx.vertex_array(self.blur_prog, [(self.quad_vbo, "2f", "in_pos")])
        self.post_vao_comp = ctx.vertex_array(self.comp_prog, [(self.quad_vbo, "2f", "in_pos")])

        # HDR supersampled target (no MSAA: software-GL resolve is too slow)
        self.msaa_color = ctx.renderbuffer((self.sw, self.sh), components=4, dtype="f2")
        self.msaa_depth = ctx.depth_renderbuffer((self.sw, self.sh))
        self.msaa_fbo = ctx.framebuffer(color_attachments=[self.msaa_color],
                                        depth_attachment=self.msaa_depth)
        self.scene_tex = ctx.texture((self.sw, self.sh), 4, dtype="f2")
        self.scene_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.scene_fbo = ctx.framebuffer(color_attachments=[self.scene_tex])

        # bloom chain
        self.bloom_levels = []
        w, h = self.sw // 2, self.sh // 2
        for _ in range(2):
            tex_a = ctx.texture((w, h), 4, dtype="f2"); tex_a.filter = (moderngl.LINEAR, moderngl.LINEAR)
            tex_b = ctx.texture((w, h), 4, dtype="f2"); tex_b.filter = (moderngl.LINEAR, moderngl.LINEAR)
            self.bloom_levels.append((tex_a, ctx.framebuffer(color_attachments=[tex_a]),
                                      tex_b, ctx.framebuffer(color_attachments=[tex_b])))
            w //= 2; h //= 2

        self.out_tex = ctx.texture((width, height), 4, dtype="f1")
        self.out_fbo = ctx.framebuffer(color_attachments=[self.out_tex])

        # shadow map
        self.shadow_size = shadow_size
        self.shadow_tex = ctx.depth_texture((self.shadow_size, self.shadow_size))
        self.shadow_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.shadow_fbo = ctx.framebuffer(depth_attachment=self.shadow_tex)

        self._vao_cache = {}
        self._tex_cache = {}
        self._env_tex = None
        self.shadow_every = 1
        self._frame_no = 0
        self._part_buffers = None

    # ------------------------------------------------------------ resources
    def vao_for(self, mesh, prog=None):
        prog = prog or self.prog
        key = (id(mesh), id(prog))
        if key in self._vao_cache:
            return self._vao_cache[key]
        ctx = self.ctx
        data = np.hstack([mesh.pos, mesh.norm, mesh.uv]).astype("f4")
        vbo = ctx.buffer(data.tobytes())
        ibo = ctx.buffer(mesh.idx.astype("u4").tobytes())
        if prog is self.shadow_prog:
            vao = ctx.vertex_array(prog, [(vbo, "3f 20x", "in_pos")], ibo)
        else:
            vao = ctx.vertex_array(prog, [(vbo, "3f 3f 2f", "in_pos", "in_norm", "in_uv")], ibo)
        self._vao_cache[key] = vao
        return vao

    def texture_for(self, name, array):
        if name in self._tex_cache:
            return self._tex_cache[name]
        tex = self.ctx.texture((array.shape[1], array.shape[0]), array.shape[2],
                               np.flipud(array).astype("u1").tobytes())
        tex.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        tex.repeat_x = True; tex.repeat_y = True
        tex.build_mipmaps()
        tex.anisotropy = 8.0
        self._tex_cache[name] = tex
        return tex

    def set_env_texture(self, name, array):
        self._env_tex = self.texture_for(name, array)

    @staticmethod
    def _write_mat(uniform, m):
        uniform.write(np.ascontiguousarray(np.asarray(m, dtype=np.float64).T, dtype="f4").tobytes())

    # ------------------------------------------------------------ render
    def render(self, items, particles, cam_pos, cam_target, fov, env, time_s,
               shadow_center=None):
        ctx = self.ctx
        if getattr(self, 'dynamic', False):
            self._vao_cache.clear()
        cam_pos = np.asarray(cam_pos, float); cam_target = np.asarray(cam_target, float)
        view = mat_look_at(cam_pos, cam_target)
        proj = mat_perspective(fov, self.w / self.h, 0.05, 220.0)
        vp = proj @ view

        # ---- shadow pass
        center = np.asarray(shadow_center if shadow_center is not None else cam_target, float)
        r = env.shadow_radius
        light_eye = center + env.sun_dir * 60
        light_view = mat_look_at(light_eye, center)
        light_proj = mat_ortho(-r, r, -r, r, 20, 110)
        self._frame_no += 1
        do_shadow = self.shadow_every <= 1 or (self._frame_no % self.shadow_every == 1) \
            or getattr(self, "_shadow_vp_cache", None) is None
        if do_shadow:
            shadow_vp = light_proj @ light_view
            self._shadow_vp_cache = shadow_vp
        else:
            shadow_vp = self._shadow_vp_cache
        if do_shadow:
            self.shadow_fbo.use()
            ctx.viewport = (0, 0, self.shadow_size, self.shadow_size)
            ctx.clear(depth=1.0)
            ctx.enable(moderngl.DEPTH_TEST)
            ctx.disable(moderngl.BLEND)
        for it in items if do_shadow else []:
            if not it.cast_shadow or it.transparent:
                continue
            self._write_mat(self.shadow_prog["u_mvp"], shadow_vp @ it.matrix)
            self.vao_for(it.mesh, self.shadow_prog).render()

        # ---- scene pass
        self.msaa_fbo.use()
        ctx.viewport = (0, 0, self.sw, self.sh)
        ctx.clear(0.0, 0.0, 0.0, 1.0, depth=1.0)
        # sky
        ctx.disable(moderngl.DEPTH_TEST)
        ctx.depth_mask = False
        inv_vp = np.linalg.inv(vp)
        self._write_mat(self.sky_prog["u_inv_vp"], inv_vp)
        self.sky_prog["u_cam"].value = tuple(cam_pos)
        self.sky_prog["u_sun_dir"].value = tuple(env.sun_dir)
        self.sky_prog["u_sun_color"].value = env.sun_color
        self.sky_prog["u_sky_top"].value = env.sky_top
        self.sky_prog["u_sky_horizon"].value = env.sky_horizon
        self.sky_prog["u_ground_color"].value = env.ground_ambient
        self.sky_vao.render(moderngl.TRIANGLE_STRIP)
        ctx.depth_mask = True
        ctx.enable(moderngl.DEPTH_TEST)
        ctx.enable(moderngl.CULL_FACE)

        p = self.prog
        p["u_cam"].value = tuple(cam_pos)
        p["u_sun_dir"].value = tuple(env.sun_dir)
        p["u_sun_color"].value = env.sun_color
        p["u_fill_dir"].value = tuple(env.fill_dir)
        p["u_fill_color"].value = env.fill_color
        p["u_sky_color"].value = env.sky_ambient
        p["u_ground_color"].value = env.ground_ambient
        p["u_fog_color"].value = env.fog_color
        p["u_fog_density"].value = env.fog_density
        p["u_highlight_color"].value = srgb_to_linear(YELLOW)
        p["u_time"].value = float(time_s)
        p["u_shadow_strength"].value = env.shadow_strength
        self._write_mat(p["u_shadow_vp"], shadow_vp)
        self.shadow_tex.use(location=1)
        p["u_shadow_map"].value = 1
        p["u_tex"].value = 0
        if self._env_tex is not None:
            self._env_tex.use(location=2)
            p["u_env_tex"].value = 2
            p["u_use_env"].value = 1.0
        else:
            p["u_use_env"].value = 0.0

        opaque = [it for it in items if not it.transparent]
        transparent = [it for it in items if it.transparent]
        # sort transparent back-to-front
        transparent.sort(key=lambda it: -np.linalg.norm(it.matrix[:3, 3] - cam_pos))

        ctx.disable(moderngl.BLEND)
        for it in opaque:
            self._draw_item(it, vp)
        # additive hook (outline.py OutlinePass): after opaque depth is
        # populated, before transparent blending.  Highlight tint untouched.
        hook = getattr(self, "outline_hook", None)
        if hook is not None:
            hook(self, vp, cam_pos, fov)
        ctx.enable(moderngl.BLEND)
        for it in transparent:
            ctx.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE) if it.additive else \
                (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)
            ctx.depth_mask = it.depth_write
            self._draw_item(it, vp)
        ctx.depth_mask = True

        # ---- particles (billboards)
        if particles:
            self._draw_particles(particles, vp, view)

        ctx.disable(moderngl.CULL_FACE)
        ctx.disable(moderngl.DEPTH_TEST)
        ctx.disable(moderngl.BLEND)
        ctx.copy_framebuffer(self.scene_fbo, self.msaa_fbo)

        # ---- bloom
        src = self.scene_tex
        for li, (tex_a, fbo_a, tex_b, fbo_b) in enumerate(self.bloom_levels):
            fbo_a.use(); ctx.viewport = (0, 0, tex_a.width, tex_a.height)
            src.use(location=0); self.blur_prog["u_tex"].value = 0
            self.blur_prog["u_dir"].value = (1.0 / tex_a.width, 0.0)
            self.blur_prog["u_threshold"].value = 1.05 if li == 0 else 0.0
            self.post_vao_blur.render(moderngl.TRIANGLE_STRIP)
            fbo_b.use(); ctx.viewport = (0, 0, tex_b.width, tex_b.height)
            tex_a.use(location=0)
            self.blur_prog["u_dir"].value = (0.0, 1.0 / tex_b.height)
            self.blur_prog["u_threshold"].value = 0.0
            self.post_vao_blur.render(moderngl.TRIANGLE_STRIP)
            src = tex_b
        # accumulate coarser levels into level 0 by re-blurring upward is skipped;
        # level-1 result already gives a soft wide glow at quarter res.
        bloom_tex = self.bloom_levels[1][2]

        # ---- composite
        self.out_fbo.use(); ctx.viewport = (0, 0, self.w, self.h)
        self.scene_tex.use(location=0); self.comp_prog["u_scene"].value = 0
        bloom_tex.use(location=1); self.comp_prog["u_bloom"].value = 1
        self.comp_prog["u_bloom_strength"].value = env.bloom_strength
        self.comp_prog["u_exposure"].value = env.exposure
        self.comp_prog["u_vignette"].value = env.vignette
        self.post_vao_comp.render(moderngl.TRIANGLE_STRIP)

        raw = self.out_fbo.read(components=3)
        img = np.frombuffer(raw, dtype=np.uint8).reshape(self.h, self.w, 3)
        return np.flipud(img).copy()

    def _draw_item(self, it, vp):
        p = self.prog
        m = it.material
        self._write_mat(p["u_mvp"], vp @ it.matrix)
        self._write_mat(p["u_model"], it.matrix)
        m3 = it.matrix[:3, :3]
        nm = m3 / np.maximum(np.sum(m3 * m3, axis=0), 1e-12)  # inverse-transpose for R*S
        p["u_normal_mat"].write(np.ascontiguousarray(nm.T, dtype="f4").tobytes())
        p["u_color"].value = tuple(float(c) for c in m.color)
        p["u_roughness"].value = float(m.roughness)
        p["u_metalness"].value = float(m.metalness)
        p["u_alpha"].value = float(m.alpha)
        p["u_alpha_test"].value = float(getattr(m, "alpha_test", 0.0))
        p["u_emissive"].value = tuple(float(c) for c in m.emissive)
        p["u_emissive_strength"].value = float(m.emissive_strength)
        p["u_clearcoat"].value = float(m.clearcoat)
        p["u_highlight"].value = float(it.highlight)
        p["u_bump_strength"].value = float(getattr(m, "bump_strength", 0.0))
        p["u_fresnel_strength"].value = float(getattr(m, "fresnel_strength", 1.0))
        p["u_translucency"].value = float(getattr(m, "translucency", 0.0))
        p["u_spec_boost"].value = float(getattr(m, "spec_boost", 1.0))
        p["u_ripple"].value = float(getattr(m, "ripple", 0.0))
        p["u_reflect_strength"].value = float(getattr(m, "reflect_strength", 1.0))
        p["u_uv_scale"].value = tuple(m.tex_repeat)
        p["u_uv_offset"].value = tuple(it.uv_offset)
        if m.texture is not None:
            name, array = m.texture
            self.texture_for(name, array).use(location=0)
            p["u_use_tex"].value = 1.0
        else:
            p["u_use_tex"].value = 0.0
        if it.clip is not None:
            p["u_clip_on"].value = 1.0
            p["u_clip"].value = tuple(float(c) for c in it.clip)
        else:
            p["u_clip_on"].value = 0.0
        self.vao_for(it.mesh).render()

    def _draw_particles(self, particles, vp, view):
        ctx = self.ctx
        # particles: list of (pos(3), size, rgba_linear)
        centers = np.array([p[0] for p in particles], dtype="f4")
        sizes = np.array([p[1] for p in particles], dtype="f4")
        colors = np.array([p[2] for p in particles], dtype="f4")
        corners = np.array([[-1, -1], [1, -1], [-1, 1], [1, 1]], dtype="f4")
        # expand to 4 verts per particle with index buffer built once per count
        n = len(particles)
        corner_rep = np.tile(corners, (n, 1))
        center_rep = np.repeat(centers, 4, axis=0)
        size_rep = np.repeat(sizes, 4)
        color_rep = np.repeat(colors, 4, axis=0)
        idx = []
        for i in range(n):
            b = i * 4
            idx += [b, b + 1, b + 2, b + 2, b + 1, b + 3]
        ctx.enable(moderngl.BLEND)
        ctx.blend_func = (moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA)
        ctx.depth_mask = False
        vbo_c = ctx.buffer(corner_rep.tobytes())
        vbo_p = ctx.buffer(center_rep.tobytes())
        vbo_s = ctx.buffer(size_rep.tobytes())
        vbo_col = ctx.buffer(color_rep.tobytes())
        ibo = ctx.buffer(np.array(idx, dtype="u4").tobytes())
        vao = ctx.vertex_array(self.part_prog,
                               [(vbo_c, "2f", "in_corner"), (vbo_p, "3f", "in_center"),
                                (vbo_s, "1f", "in_size"), (vbo_col, "4f", "in_color")], ibo)
        self._write_mat(self.part_prog["u_vp"], vp)
        right = view[0, :3]; up = view[1, :3]
        self.part_prog["u_cam_right"].value = tuple(right)
        self.part_prog["u_cam_up"].value = tuple(up)
        vao.render()
        vao.release(); vbo_c.release(); vbo_p.release(); vbo_s.release(); vbo_col.release(); ibo.release()
        ctx.depth_mask = True
        ctx.disable(moderngl.BLEND)
