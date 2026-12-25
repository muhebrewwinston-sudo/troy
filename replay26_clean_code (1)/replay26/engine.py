"""Headless, deterministic instanced 3D renderer (ModernGL + EGL).

Coordinates are right-handed: X right, Y up, Z toward the camera. Every object
is an instance of a small mesh library (rounded box, sphere, vinyl record and
shadow-catching floor) with 4x MSAA, soft shadows, rim light and depth fog.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

import moderngl
import numpy as np
from PIL import Image

from artwork import NAMES, SIZE, load_textures

TEX = {name: i for i, name in enumerate(NAMES)}


@dataclass(slots=True)
class Tile:
    p: tuple                      # centre
    s: tuple = (1, 1, .2)         # full size
    r: tuple = (0, 0, 0)          # Euler radians, applied X then Y then Z
    tex: int = -1                 # texture layer, -1 = solid colour
    tint: tuple = (1, 1, 1)       # multiplies the texture, or IS the colour
    uv_offset: tuple = (0, 0)
    uv_scale: tuple = (1, 1)
    radius: float = .06           # corner rounding in world units
    glow: float = 0.0             # 0 = lit, 1 = fully emissive
    gloss: float = .25
    mesh: str = 'box'             # box | sphere | vinyl | floor


@dataclass
class Camera:
    eye: tuple = (0, 0, 25)
    target: tuple = (0, 0, 0)
    fov: float = 42
    shift: tuple = (0, 0)         # lens shift in NDC; -y moves the scene down
    up: tuple = (0, 1, 0)

    def matrix(self, aspect=9 / 16, near=.5, far=250):
        f = 1 / math.tan(math.radians(self.fov) / 2)
        proj = np.zeros((4, 4), 'f4')
        proj[0, 0], proj[1, 1] = f / aspect, f
        proj[0, 2], proj[1, 2] = -self.shift[0], -self.shift[1]
        proj[2, 2] = (far + near) / (near - far)
        proj[2, 3] = 2 * far * near / (near - far)
        proj[3, 2] = -1
        return proj @ look_at(self.eye, self.target, self.up)

    def project(self, point, width=1080, height=1920):
        """World point -> pixel position on the 1080 x 1920 layout grid."""
        v = self.matrix(width / height) @ np.array([*point, 1], 'f4')
        return (float((v[0] / v[3] + 1) / 2 * width), float((1 - v[1] / v[3]) / 2 * height))


@dataclass
class Look:
    top: tuple = (0, 0, 0)        # background gradient
    bottom: tuple = (0, 0, 0)
    light: tuple = (-.45, -.8, -.55)
    ambient: float = .62
    shadow_extent: float = 16
    shadow_strength: float = .75
    fog: tuple = (1000, 1001)     # start / end distance
    vignette: float = .22
    punch: float = 0.0            # beat zoom in post
    aberration: float = 0.0       # RGB split in post


def look_at(eye, target, up=(0, 1, 0)):
    eye, target, up = (np.asarray(v, 'f4') for v in (eye, target, up))
    z = eye - target
    z /= np.linalg.norm(z)
    x = np.cross(up, z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    m = np.eye(4, dtype='f4')
    m[0, :3], m[1, :3], m[2, :3] = x, y, z
    m[:3, 3] = -x @ eye, -y @ eye, -z @ eye
    return m


def _ortho(extent, near=.1, far=120):
    m = np.eye(4, dtype='f4')
    m[0, 0] = m[1, 1] = 1 / extent
    m[2, 2] = -2 / (far - near)
    m[2, 3] = -(far + near) / (far - near)
    return m


# --- meshes: each vertex is (corner sign, direction) ---------------------------

def _rounded_box(segments):
    # Samples across one face: (corner sign, bevel offset).
    bevel = [math.tan(math.pi / 4 * i / segments) for i in range(segments + 1)]
    line = [(-1, k) for k in reversed(bevel)] + [(1, k) for k in bevel]
    out = []
    for axis in range(3):
        u, v = (axis + 1) % 3, (axis + 2) % 3
        for side in (-1, 1):
            def vert(a, b):
                corner, d = [0, 0, 0], [0, 0, 0]
                corner[axis], corner[u], corner[v] = side, a[0], b[0]
                d[axis], d[u], d[v] = side, a[0] * a[1], b[0] * b[1]
                n = math.sqrt(sum(c * c for c in d))
                return (*corner, *(c / n for c in d))
            for i in range(len(line) - 1):
                for j in range(len(line) - 1):
                    q = [vert(line[i], line[j]), vert(line[i + 1], line[j]),
                         vert(line[i + 1], line[j + 1]), vert(line[i], line[j + 1])]
                    order = (0, 1, 2, 0, 2, 3) if side > 0 else (0, 2, 1, 0, 3, 2)
                    out.extend(q[k] for k in order)
    return np.array(out, 'f4')


def _sphere(rings=20, sectors=36):
    def vert(i, j):
        a, b = math.pi * i / rings - math.pi / 2, math.tau * j / sectors
        d = (math.cos(a) * math.sin(b), math.sin(a), math.cos(a) * math.cos(b))
        return (0, 0, 0, *d)
    out = []
    for i in range(rings):
        for j in range(sectors):
            q = [vert(i, j), vert(i, j + 1), vert(i + 1, j + 1), vert(i + 1, j)]
            out.extend(q[k] for k in (0, 1, 2, 0, 2, 3))
    return np.array(out, 'f4')


def _disc(sectors=96):
    """Cylinder along Z. 'corner' carries the position, 'direction' the normal."""
    out = []
    for j in range(sectors):
        a, b = math.tau * j / sectors, math.tau * (j + 1) / sectors
        p, q = (math.cos(a), math.sin(a)), (math.cos(b), math.sin(b))
        out += [(0, 0, 1, 0, 0, 1), (*p, 1, 0, 0, 1), (*q, 1, 0, 0, 1)]
        out += [(0, 0, -1, 0, 0, -1), (*q, -1, 0, 0, -1), (*p, -1, 0, 0, -1)]
        out += [(*p, 1, *p, 0), (*p, -1, *p, 0), (*q, -1, *q, 0),
                (*p, 1, *p, 0), (*q, -1, *q, 0), (*q, 1, *q, 0)]
    return np.array(out, 'f4')


def _floor():
    q = [(-1, 0, 1), (1, 0, 1), (1, 0, -1), (-1, 0, -1)]
    return np.array([(*q[k], 0, 1, 0) for k in (0, 1, 2, 0, 2, 3)], 'f4')


KIND = {'box': 0, 'sphere': 1, 'vinyl': 2, 'floor': 3}

VERTEX = '''#version 330
in vec3 in_corner; in vec3 in_dir;
in vec3 i_pos; in vec3 i_scale; in vec3 i_rot; in vec3 i_tint; in float i_tex;
in vec4 i_uv; in vec3 i_mat;
uniform mat4 view_proj; uniform mat4 light_vp; uniform int kind;
out vec3 v_world; out vec3 v_normal; out vec3 v_local; out vec3 v_lnormal;
out vec3 v_tint; flat out float v_tex; out vec4 v_uv; out vec3 v_mat; out vec4 v_light;

mat3 rotation(vec3 r) {
    vec3 c = cos(r), s = sin(r);
    mat3 rx = mat3(1,0,0,  0,c.x,s.x,  0,-s.x,c.x);
    mat3 ry = mat3(c.y,0,-s.y,  0,1,0,  s.y,0,c.y);
    mat3 rz = mat3(c.z,s.z,0,  -s.z,c.z,0,  0,0,1);
    return rz * ry * rx;
}

void main() {
    vec3 half_size = i_scale * .5;
    vec3 local, ln;
    if (kind == 0) {
        float r = min(i_mat.x, min(half_size.x, min(half_size.y, half_size.z)));
        local = in_corner * (half_size - r) + in_dir * r;
        ln = in_dir;
    } else if (kind == 1) {
        local = in_dir * half_size;
        ln = normalize(in_dir / max(half_size, vec3(1e-4)));
    } else {
        local = in_corner * half_size;
        ln = in_dir;
    }
    mat3 m = rotation(i_rot);
    v_world = m * local + i_pos;
    v_normal = m * ln;
    v_local = local / max(i_scale, vec3(1e-4));
    v_lnormal = ln;
    v_tint = i_tint; v_tex = i_tex; v_uv = i_uv; v_mat = i_mat;
    v_light = light_vp * vec4(v_world + v_normal * .025, 1);
    gl_Position = view_proj * vec4(v_world, 1);
}'''

BACKGROUND_FN = '''
uniform vec3 bg_top; uniform vec3 bg_bottom; uniform vec2 resolution; uniform float vignette;
vec3 background() {
    vec2 p = gl_FragCoord.xy / resolution;
    vec3 c = mix(bg_bottom, bg_top, smoothstep(0.0, 1.0, p.y));
    float spot = 1.0 - smoothstep(0.0, .85, length((p - vec2(.5, .55)) * vec2(.8, 1.25)));
    c = mix(c, c + (1.0 - c) * .16, spot);
    float edge = smoothstep(.35, .95, length((p - .5) * vec2(.9, 1.1)));
    return c * (1.0 - vignette * edge);
}'''

FRAGMENT = '''#version 330
in vec3 v_world; in vec3 v_normal; in vec3 v_local; in vec3 v_lnormal;
in vec3 v_tint; flat in float v_tex; in vec4 v_uv; in vec3 v_mat; in vec4 v_light;
uniform sampler2DArray art; uniform sampler2DShadow shadow_map;
uniform vec3 eye; uniform vec3 light_dir; uniform float ambient; uniform int kind;
uniform float shadow_strength; uniform vec2 fog;
out vec4 frag;
''' + BACKGROUND_FN + '''
float shadow() {
    vec3 p = v_light.xyz / v_light.w * .5 + .5;
    if (p.z > 1.0 || any(lessThan(p.xy, vec2(0))) || any(greaterThan(p.xy, vec2(1)))) return 1.0;
    vec2 texel = 1.0 / vec2(textureSize(shadow_map, 0));
    float sum = 0.0;
    for (int x = -2; x <= 2; x++) for (int y = -2; y <= 2; y++)
        sum += texture(shadow_map, vec3(p.xy + vec2(x, y) * texel * 1.3, p.z - .0009));
    return sum / 25.0;
}

void main() {
    float sh = shadow();
    float dist = length(eye - v_world);
    float haze = smoothstep(fog.x, fog.y, dist);
    if (kind == 3) {
        vec3 c = background() * (1.0 - .34 * shadow_strength * (1.0 - sh) * (1.0 - haze));
        frag = vec4(c, 1);
        return;
    }
    vec3 n = normalize(v_normal);
    vec3 view = normalize(eye - v_world);
    vec3 l = normalize(-light_dir);
    float gloss = v_mat.z;
    vec3 base = v_tint;
    float sheen = 0.0;

    if (kind == 2) {                                    // vinyl record
        float r = length(v_local.xy) * 2.0;
        if (r < .36 && v_tex >= 0.0 && v_lnormal.z > .5) {
            base = texture(art, vec3(v_local.xy / .36 + .5, v_tex)).rgb;
            if (r < .035) base = vec3(.02);
        } else {
            float groove = .5 + .5 * sin(r * 330.0);
            float a = atan(v_local.y, v_local.x);
            sheen = pow(abs(cos(a - .9)), 14.0) * (.20 + .10 * groove) * step(.38, r);
            base = v_tint * (.75 + .45 * groove);
        }
    } else if (v_tex >= 0.0) {
        vec2 uv = v_uv.xy + clamp(v_local.xy + .5, .002, .998) * v_uv.zw;
        vec3 tex = texture(art, vec3(uv, v_tex)).rgb;
        float face = smoothstep(.55, .9, v_lnormal.z);
        base = mix(tex * .55, tex, face) * v_tint;
    }

    float diffuse = max(dot(n, l), 0.0);
    float lit_shadow = mix(1.0, sh, shadow_strength);
    float hemi = .5 + .5 * n.y;
    vec3 col = base * (ambient * (.86 + .14 * hemi) + (1.05 - ambient) * diffuse * lit_shadow
                       + .10 * max(dot(n, view), 0.0));
    float spec = pow(max(dot(reflect(-l, n), view), 0.0), mix(12.0, 90.0, gloss)) * gloss * .75;
    float rim = pow(1.0 - clamp(dot(n, view), 0.0, 1.0), 3.0) * gloss * .45;
    col += (spec * lit_shadow + rim) * vec3(1.0, .97, .92) + sheen;
    col = mix(col, base, v_mat.y);
    frag = vec4(mix(col, background(), haze), 1);
}'''

SCREEN_VS = '''#version 330
void main() { vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); gl_Position = vec4(p * 2.0 - 1.0, 0, 1); }'''


class TileRenderer:
    def __init__(self, width=1080, height=1920, shadow_size=2048, samples=4):
        self.w, self.h = width, height
        try:
            self.ctx = moderngl.create_context(standalone=True, backend='egl')
        except Exception:                       # desktop machines without EGL
            self.ctx = moderngl.create_context(standalone=True)
        ctx = self.ctx
        samples = min(samples, ctx.max_samples)

        self.program = ctx.program(vertex_shader=VERTEX, fragment_shader=FRAGMENT)
        self.shadow_program = ctx.program(vertex_shader=VERTEX,
                                          fragment_shader='#version 330\nvoid main() {}')
        self.bg_program = ctx.program(vertex_shader=SCREEN_VS, fragment_shader='''#version 330
            out vec4 frag;''' + BACKGROUND_FN + '''
            void main() { frag = vec4(background(), 1); }''')
        self.post_program = ctx.program(vertex_shader=SCREEN_VS, fragment_shader='''#version 330
            uniform sampler2D scene; uniform vec2 resolution; uniform float punch; uniform float aberration;
            out vec4 frag;
            void main() {
                vec2 uv = gl_FragCoord.xy / resolution;
                uv = (uv - .5) / (1.0 + punch) + .5;
                vec2 d = (uv - .5) * aberration;
                frag = vec4(texture(scene, uv + d).r, texture(scene, uv).g, texture(scene, uv - d).b, 1);
            }''')

        self.msaa = ctx.framebuffer([ctx.renderbuffer((width, height), 4, samples=samples)],
                                    ctx.depth_renderbuffer((width, height), samples=samples))
        self.scene_tex = ctx.texture((width, height), 4)
        self.scene_tex.repeat_x = self.scene_tex.repeat_y = False
        self.scene_fbo = ctx.framebuffer([self.scene_tex])
        self.out_fbo = ctx.framebuffer([ctx.renderbuffer((width, height), 3)])

        self.shadow_map = ctx.depth_texture((shadow_size, shadow_size))
        self.shadow_map.compare_func = '<='
        self.shadow_map.repeat_x = self.shadow_map.repeat_y = False
        self.shadow_map.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.shadow_fbo = ctx.framebuffer(depth_attachment=self.shadow_map)

        self._load_textures()
        meshes = {'box': _rounded_box(1), 'box_hd': _rounded_box(4), 'sphere': _sphere(),
                  'vinyl': _disc(), 'floor': _floor()}
        self.meshes = {}
        for name, data in meshes.items():
            vbo = ctx.buffer(data.tobytes())
            inst = ctx.buffer(reserve=2048 * 80, dynamic=True)
            content = [(vbo, '3f 3f', 'in_corner', 'in_dir'),
                       (inst, '3f 3f 3f 3f 1f 4f 3f/i', 'i_pos', 'i_scale', 'i_rot', 'i_tint',
                        'i_tex', 'i_uv', 'i_mat')]
            self.meshes[name] = (
                inst, ctx.vertex_array(self.program, content, skip_errors=True),
                ctx.vertex_array(self.shadow_program, content, skip_errors=True))
        self.screen = {p: ctx.vertex_array(p, []) for p in (self.bg_program, self.post_program)}

    def _load_textures(self):
        images = load_textures()
        raw = b''.join(im.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes() for im in images)
        self.art = self.ctx.texture_array((SIZE, SIZE, len(images)), 3, raw)
        self.art.build_mipmaps()
        self.art.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        self.art.anisotropy = 8.0
        self.art.repeat_x = self.art.repeat_y = False

    @staticmethod
    def _set(program, name, value):
        if name in program:
            if isinstance(value, np.ndarray):
                program[name].write(value.T.astype('f4').tobytes())
            else:
                program[name].value = value

    def _batches(self, tiles):
        groups = {}
        for t in tiles:
            if min(t.s[0], t.s[1]) <= .002:
                continue
            key = 'box_hd' if t.mesh == 'box' and t.radius > .12 else t.mesh
            groups.setdefault(key, []).append(
                (*t.p, *t.s, *t.r, *t.tint, t.tex, *t.uv_offset, *t.uv_scale,
                 t.radius, t.glow, t.gloss))
        for key, rows in groups.items():
            buffer, vao, shadow_vao = self.meshes[key]
            data = np.asarray(rows, 'f4')
            buffer.orphan(data.nbytes)
            buffer.write(data.tobytes())
            yield key, len(rows), vao, shadow_vao

    def render(self, tiles, camera: Camera, look: Look) -> Image.Image:
        ctx = self.ctx
        batches = list(self._batches(tiles))
        direction = np.asarray(look.light, 'f4')
        direction /= np.linalg.norm(direction)
        target = np.asarray(camera.target, 'f4')
        light_vp = _ortho(look.shadow_extent) @ look_at(target - direction * 45, target)

        self.shadow_fbo.use()
        ctx.clear(depth=1)
        ctx.enable(moderngl.DEPTH_TEST)
        ctx.disable(moderngl.CULL_FACE)
        for key, n, _, shadow_vao in batches:
            if key == 'floor':
                continue
            self._set(self.shadow_program, 'light_vp', light_vp)
            self._set(self.shadow_program, 'view_proj', light_vp)
            self._set(self.shadow_program, 'kind', KIND.get(key, 0))
            shadow_vao.render(instances=n)

        self.msaa.use()
        ctx.clear(0, 0, 0, 1, depth=1)
        ctx.disable(moderngl.DEPTH_TEST)
        for program in (self.bg_program, self.program):
            self._set(program, 'bg_top', tuple(look.top))
            self._set(program, 'bg_bottom', tuple(look.bottom))
            self._set(program, 'resolution', (self.w, self.h))
            self._set(program, 'vignette', look.vignette)
        self.screen[self.bg_program].render(moderngl.TRIANGLES, vertices=3)

        ctx.enable(moderngl.DEPTH_TEST)
        self.art.use(0)
        self.shadow_map.use(1)
        for name, value in (('art', 0), ('shadow_map', 1), ('view_proj', camera.matrix(self.w / self.h)),
                            ('light_vp', light_vp), ('eye', tuple(camera.eye)),
                            ('light_dir', tuple(float(v) for v in direction)),
                            ('ambient', look.ambient), ('shadow_strength', look.shadow_strength),
                            ('fog', tuple(look.fog))):
            self._set(self.program, name, value)
        for key, n, vao, _ in batches:
            self._set(self.program, 'kind', KIND.get(key, 0))
            vao.render(instances=n)

        ctx.copy_framebuffer(self.scene_fbo, self.msaa)
        self.out_fbo.use()
        ctx.disable(moderngl.DEPTH_TEST)
        self.scene_tex.use(0)
        for name, value in (('scene', 0), ('resolution', (self.w, self.h)),
                            ('punch', look.punch), ('aberration', look.aberration)):
            self._set(self.post_program, name, value)
        self.screen[self.post_program].render(moderngl.TRIANGLES, vertices=3)
        data = self.out_fbo.read(components=3, alignment=1)
        return Image.frombytes('RGB', (self.w, self.h), data).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
