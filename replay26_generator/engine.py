"""Small deterministic, headless 3D tile renderer used by Replay 26.

Coordinates are right-handed: X right, Y up, Z toward the camera. Tiles are
unit cubes with independent position, scale, Euler rotation, texture and tint.
ModernGL/EGL performs instancing, depth testing, lighting and soft shadows.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import math
import numpy as np
import moderngl
from PIL import Image

ROOT = Path(__file__).resolve().parent


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(x):
    x = clamp(x)
    return x * x * (3.0 - 2.0 * x)


def ease_out(x):
    return 1.0 - (1.0 - clamp(x)) ** 3


def ease_back(x):
    x = clamp(x)
    c = 1.70158
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def mix(a, b, p):
    return a + (b - a) * p


def hex_color(value):
    value = value.lstrip('#')
    return tuple(int(value[i:i + 2], 16) / 255 for i in (0, 2, 4))


def perspective(fov_deg, aspect, near=.1, far=200):
    f = 1 / math.tan(math.radians(fov_deg) / 2)
    m = np.zeros((4, 4), dtype='f4')
    m[0, 0] = f / aspect
    m[1, 1] = f
    m[2, 2] = (far + near) / (near - far)
    m[2, 3] = 2 * far * near / (near - far)
    m[3, 2] = -1
    return m


def look_at(eye, target=(0, 0, 0), up=(0, 1, 0)):
    eye, target, up = map(lambda v: np.asarray(v, dtype='f4'), (eye, target, up))
    z = eye - target
    z /= np.linalg.norm(z)
    x = np.cross(up, z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    m = np.eye(4, dtype='f4')
    m[0, :3], m[1, :3], m[2, :3] = x, y, z
    m[0, 3], m[1, 3], m[2, 3] = -x @ eye, -y @ eye, -z @ eye
    return m


def ortho(l, r, b, t, n=-100, f=100):
    m = np.eye(4, dtype='f4')
    m[0, 0], m[1, 1], m[2, 2] = 2 / (r - l), 2 / (t - b), -2 / (f - n)
    m[0, 3], m[1, 3], m[2, 3] = -(r + l) / (r - l), -(t + b) / (t - b), -(f + n) / (f - n)
    return m


def euler_matrix(rx, ry, rz):
    x, y, z = np.eye(3, dtype='f4'), np.eye(3, dtype='f4'), np.eye(3, dtype='f4')
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    x[:3, :3] = ((1, 0, 0), (0, cx, -sx), (0, sx, cx))
    y[:3, :3] = ((cy, 0, sy), (0, 1, 0), (-sy, 0, cy))
    z[:3, :3] = ((cz, -sz, 0), (sz, cz, 0), (0, 0, 1))
    return z @ y @ x


@dataclass
class Tile:
    p: tuple
    s: tuple = (1, 1, .12)
    r: tuple = (0, 0, 0)
    tex: int = 0
    tint: tuple = (1, 1, 1)
    alpha: float = 1
    uv_offset: tuple = (0, 0)
    uv_scale: tuple = (1, 1)


class TileRenderer:
    def __init__(self, width=1080, height=1920, shadow_size=1024):
        self.w, self.h = width, height
        self.ctx = moderngl.create_context(standalone=True, backend='egl')
        self.ctx.enable(moderngl.DEPTH_TEST | moderngl.CULL_FACE)
        self.ctx.cull_face = 'back'
        self.shadow_size = shadow_size
        self.textures = []
        self._load_textures()
        self._make_geometry()
        self._make_programs()
        self.color = self.ctx.texture((width, height), 4)
        self.depth = self.ctx.depth_renderbuffer((width, height))
        self.fbo = self.ctx.framebuffer([self.color], self.depth)
        self.shadow_depth = self.ctx.depth_texture((shadow_size, shadow_size))
        self.shadow_fbo = self.ctx.framebuffer(depth_attachment=self.shadow_depth)
        self.shadow_depth.compare_func = '<='
        self.shadow_depth.repeat_x = self.shadow_depth.repeat_y = False
        self.shadow_depth.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.instances = self.ctx.buffer(reserve=1)
        layout = '3f 3f 2f 16f 3f 3f 1f 3f 1f 2f 2f 4x'
        attrs = ['in_position', 'in_normal', 'in_uv', 'in_model', 'in_scale', 'in_tint',
                 'in_tex', 'in_rotation', 'in_alpha', 'in_uv_offset', 'in_uv_scale']
        self.vao = self.ctx.vertex_array(self.program, [(self.instances, layout, *attrs)])
        self.shadow_vao = self.ctx.vertex_array(self.shadow_program, [(self.instances, layout, *attrs)], skip_errors=True)
        self.shadow_vao.vertices = 36

    def _load_textures(self):
        paths = [ROOT / 'assets' / f'album_{i:02d}.png' for i in range(12)]
        paths += [ROOT / 'assets' / f'artist_{n}.png' for n in ('juno', 'aya', 'ferries', 'kofi', 'mara')]
        paths += [ROOT / 'assets' / f'cover_{n}.png' for n in ('glass', 'wave', 'monsoon', 'ember', 'velvet')]
        self.tex_ids = {p.stem: i for i, p in enumerate(paths)}
        atlas = Image.new('RGB', (128 * 6, 128 * 4))
        for i, p in enumerate(paths):
            im = Image.open(p).convert('RGB').resize((128, 128), Image.Resampling.LANCZOS)
            atlas.paste(im, ((i % 6) * 128, (i // 6) * 128))
        self.atlas = self.ctx.texture(atlas.size, 3, np.asarray(atlas.transpose(Image.Transpose.FLIP_TOP_BOTTOM)).tobytes())
        self.atlas.build_mipmaps()
        self.atlas.anisotropy = 8
        self.atlas.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR)
        self.white = self.ctx.texture((1, 1), 3, b'\xff\xff\xff')

    def _make_geometry(self):
        # position, normal, uv; front is +Z. UVs are atlas-local.
        faces = [
            ((0, 0, 1), [(-.5, -.5, .5), (.5, -.5, .5), (.5, .5, .5), (-.5, .5, .5)]),
            ((0, 0, -1), [(.5, -.5, -.5), (-.5, -.5, -.5), (-.5, .5, -.5), (.5, .5, -.5)]),
            ((1, 0, 0), [(.5, -.5, .5), (.5, -.5, -.5), (.5, .5, -.5), (.5, .5, .5)]),
            ((-1, 0, 0), [(-.5, -.5, -.5), (-.5, -.5, .5), (-.5, .5, .5), (-.5, .5, -.5)]),
            ((0, 1, 0), [(-.5, .5, .5), (.5, .5, .5), (.5, .5, -.5), (-.5, .5, -.5)]),
            ((0, -1, 0), [(-.5, -.5, -.5), (.5, -.5, -.5), (.5, -.5, .5), (-.5, -.5, .5)]),
        ]
        data = []
        for normal, verts in faces:
            for j in (0, 1, 2, 0, 2, 3):
                uv = ((0, 0), (1, 0), (1, 1), (0, 1))[j]
                data.extend((*verts[j], *normal, *uv))
        self.base_vertices = np.asarray(data, dtype='f4').reshape(36, 8)
        self.vbo = self.ctx.buffer(self.base_vertices.tobytes())

    def _make_programs(self):
        instance_vs = '''
            mat4 rotation(vec3 r) {
                vec3 c=cos(r), s=sin(r);
                mat4 rx=mat4(1,0,0,0, 0,c.x,-s.x,0, 0,s.x,c.x,0, 0,0,0,1);
                mat4 ry=mat4(c.y,0,s.y,0, 0,1,0,0, -s.y,0,c.y,0, 0,0,0,1);
                mat4 rz=mat4(c.z,-s.z,0,0, s.z,c.z,0,0, 0,0,1,0, 0,0,0,1);
                return rz*ry*rx;
            }
        '''
        self.program = self.ctx.program(vertex_shader=f'''#version 330
            in vec3 in_position; in vec3 in_normal; in vec2 in_uv;
            in mat4 in_model; in vec3 in_scale; in vec3 in_tint;
            in float in_tex; in vec3 in_rotation; in float in_alpha;
            in vec2 in_uv_offset; in vec2 in_uv_scale;
            uniform mat4 view_proj; uniform mat4 light_vp;
            out vec3 world_pos; out vec3 normal; out vec2 uv;
            out vec3 tint; out float tex_id; out float alpha; out vec4 light_pos;
            {instance_vs}
            void main() {{
                mat4 model=in_model*rotation(in_rotation);
                vec4 wp=model*vec4(in_position*in_scale,1);
                world_pos=wp.xyz; normal=normalize(mat3(model)*in_normal);
                uv=in_uv_offset+in_uv*in_uv_scale; tint=in_tint; tex_id=in_tex; alpha=in_alpha;
                light_pos=light_vp*wp; gl_Position=view_proj*wp;
            }}''', fragment_shader='''#version 330
            in vec3 world_pos; in vec3 normal; in vec2 uv;
            in vec3 tint; in float tex_id; in float alpha; in vec4 light_pos;
            uniform sampler2D atlas; uniform sampler2DShadow shadow_map;
            uniform vec3 eye; uniform vec3 light_dir; uniform float ambient;
            out vec4 frag;
            float shadow() {
                vec3 p=light_pos.xyz/light_pos.w*.5+.5;
                if(p.z>1 || p.x<0 || p.x>1 || p.y<0 || p.y>1) return 1.0;
                float bias=max(.0007*(1-dot(normal,-light_dir)),.00015);
                float sum=0; vec2 texel=1.0/vec2(textureSize(shadow_map,0));
                for(int x=-1;x<=1;x++) for(int y=-1;y<=1;y++)
                    sum+=texture(shadow_map,vec3(p.xy+vec2(x,y)*texel,p.z-bias));
                return sum/9;
            }
            void main() {
                int id=int(tex_id+.5); ivec2 cell=ivec2(id%6,id/6);
                vec2 local_uv=clamp(uv,.006,.994);
                vec2 auv=vec2((cell.x+local_uv.x)/6.0,(3-cell.y+local_uv.y)/4.0);
                vec3 base=texture(atlas,auv).rgb*tint;
                if(tex_id<-.5) base=tint;
                vec3 n=normalize(normal); vec3 l=normalize(-light_dir);
                float diffuse=max(dot(n,l),0);
                float spec=pow(max(dot(reflect(-l,n),normalize(eye-world_pos)),0),36)*.18;
                float sh=shadow();
                vec3 col=base*(ambient+(1-ambient)*diffuse*(.35+.65*sh))+spec*sh;
                col=pow(col,vec3(.94));
                frag=vec4(col,alpha);
            }''')
        self.shadow_program = self.ctx.program(vertex_shader=f'''#version 330
            in vec3 in_position; in vec3 in_normal; in vec2 in_uv;
            in mat4 in_model; in vec3 in_scale; in vec3 in_tint;
            in float in_tex; in vec3 in_rotation; in float in_alpha;
            in vec2 in_uv_offset; in vec2 in_uv_scale;
            uniform mat4 light_vp;
            {instance_vs}
            void main() {{
                vec3 keep=in_normal+vec3(in_uv+in_uv_offset+in_uv_scale,0)+in_tint+vec3(in_tex)+vec3(in_alpha);
                gl_Position=light_vp*in_model*rotation(in_rotation)*vec4(in_position*in_scale,1);
                gl_Position.xyz+=keep*1e-8;
            }}
        ''', fragment_shader='#version 330\nvoid main() {}')

    def upload(self, tiles):
        if not tiles:
            return 0
        data = np.zeros((len(tiles), 32), dtype='f4')
        for i, tile in enumerate(tiles):
            data[i, :16] = np.eye(4, dtype='f4').ravel()
            data[i, 12:15] = tile.p
            data[i, 16:19] = tile.s
            data[i, 19:22] = tile.tint
            data[i, 22] = tile.tex
            data[i, 23:26] = tile.r
            data[i, 26] = tile.alpha
            data[i, 28:30] = tile.uv_offset
            data[i, 30:32] = tile.uv_scale
        # Interleaved cube vertices and per-tile attributes. This deliberately
        # avoids mat4 vertex-divisor edge cases in headless Mesa drivers.
        expanded = np.zeros((len(tiles)*36, 40), dtype='f4')
        expanded[:, :8] = np.tile(self.base_vertices, (len(tiles), 1))
        expanded[:, 8:] = np.repeat(data, 36, axis=0)
        self.instances.orphan(expanded.nbytes)
        self.instances.write(expanded.tobytes())
        return len(tiles)

    def render(self, tiles, background, eye=(0, 0, 16), target=(0, 0, 0),
               fov=42, light_dir=(-.5, -1, -.7), ambient=.58, shadows=True):
        count = self.upload(tiles)
        proj = perspective(fov, self.w / self.h)
        view = look_at(eye, target)
        vp = proj @ view
        light_vp = ortho(-18, 18, -18, 18, .1, 80) @ look_at(np.asarray(target) - np.asarray(light_dir) * 22, target)
        if shadows and count:
            self.shadow_fbo.use()
            self.ctx.viewport = (0, 0, self.shadow_size, self.shadow_size)
            self.ctx.clear(depth=1)
            self.shadow_program['light_vp'].write(light_vp.T.astype('f4').tobytes())
            self.shadow_vao.render(vertices=count*36)
        self.fbo.use()
        self.ctx.viewport = (0, 0, self.w, self.h)
        bg = tuple(background) if len(background) == 3 else background[:3]
        self.ctx.clear(*bg, 1, depth=1)
        if count:
            self.program['view_proj'].write(vp.T.astype('f4').tobytes())
            self.program['light_vp'].write(light_vp.T.astype('f4').tobytes())
            self.program['eye'].value = tuple(eye)
            self.program['light_dir'].value = tuple(light_dir)
            self.program['ambient'].value = ambient
            self.atlas.use(0)
            self.program['atlas'].value = 0
            self.shadow_depth.use(1)
            self.program['shadow_map'].value = 1
            self.vao.render(vertices=count*36)
        data = self.fbo.read(components=3)
        return Image.frombytes('RGB', (self.w, self.h), data).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
