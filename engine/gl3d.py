"""Mini motor 3D (OpenGL por software vía EGL/llvmpipe, sin GPU) para vídeos verticales.

Escenas low-poly con luz de verdad: sol con sombras (shadow map + PCF), cielo/suelo ambiental, hasta 4 luces
puntuales cálidas (lámparas, velas, focos), niebla de distancia, emisivos, MSAA. Cámara con look-at animable.
Personajes y carteles 2D como billboards texturizados dentro de la escena (como en las animaciones de referencia).

Uso:
    R = Renderer(1080, 1920)
    sc = Scene(); sc.add(box((2, 1, 2), (0.8, 0.5, 0.3)), at=(0, 0.5, 0))
    img = R.render(sc, Camera(eye=(4, 3, 6), target=(0, 0.5, 0), fov=40))   # -> np.uint8 HxWx3
"""
import math
import numpy as np
import moderngl

# ---------------------------------------------------------------- math
def _n(v):
    v = np.asarray(v, np.float32); l = np.linalg.norm(v); return v / l if l > 1e-9 else v
def look_at(eye, target, up=(0, 1, 0)):
    eye, target, up = (np.asarray(x, np.float32) for x in (eye, target, up))
    f = _n(target - eye); s = _n(np.cross(f, up)); u = np.cross(s, f)
    m = np.eye(4, dtype=np.float32)
    m[0, :3], m[1, :3], m[2, :3] = s, u, -f
    m[:3, 3] = -m[:3, :3] @ eye
    return m
def perspective(fov, aspect, near=0.05, far=400.0):
    f = 1 / math.tan(math.radians(fov) / 2)
    m = np.zeros((4, 4), np.float32)
    m[0, 0], m[1, 1] = f / aspect, f
    m[2, 2], m[2, 3] = (far + near) / (near - far), 2 * far * near / (near - far)
    m[3, 2] = -1
    return m
def ortho(l, r, b, t, n, f):
    m = np.eye(4, dtype=np.float32)
    m[0, 0], m[1, 1], m[2, 2] = 2 / (r - l), 2 / (t - b), -2 / (f - n)
    m[0, 3], m[1, 3], m[2, 3] = -(r + l) / (r - l), -(t + b) / (t - b), -(f + n) / (f - n)
    return m
def T(x=0, y=0, z=0):
    m = np.eye(4, dtype=np.float32); m[:3, 3] = (x, y, z); return m
def S(x, y=None, z=None):
    y = x if y is None else y; z = x if z is None else z
    return np.diag([x, y, z, 1]).astype(np.float32)
def RX(a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4, dtype=np.float32); m[1:3, 1:3] = [[c, -s], [s, c]]; return m
def RY(a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4, dtype=np.float32); m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, s, -s, c; return m
def RZ(a):
    c, s = math.cos(a), math.sin(a); m = np.eye(4, dtype=np.float32); m[0:2, 0:2] = [[c, -s], [s, c]]; return m
def chain(*ms):
    out = np.eye(4, dtype=np.float32)
    for m in ms:
        out = out @ m
    return out

# ---------------------------------------------------------------- meshes (pos, normal, color) as float32 Nx9 triangles
class Mesh:
    def __init__(self, data, emissive=0.0):
        self.data = np.asarray(data, np.float32).reshape(-1, 9)
        self.emissive = emissive
    def __add__(self, o):
        return Mesh(np.vstack([self.data, o.data]), max(self.emissive, o.emissive))
    def transformed(self, m):
        d = self.data.copy()
        p = np.c_[d[:, :3], np.ones(len(d))] @ m.T
        n = d[:, 3:6] @ np.linalg.inv(m[:3, :3]).T
        d[:, :3] = p[:, :3]
        d[:, 3:6] = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        return Mesh(d, self.emissive)
    def recolor(self, col):
        d = self.data.copy(); d[:, 6:9] = col; return Mesh(d, self.emissive)

def _tri(p, n, c):
    return [list(p[i]) + list(n) + list(c) for i in range(3)]
def poly_flat(pts, col):
    """Polígono convexo plano (lista de 3D) -> triángulos con normal de cara."""
    pts = np.asarray(pts, np.float32)
    n = _n(np.cross(pts[1] - pts[0], pts[2] - pts[0]))
    out = []
    for i in range(1, len(pts) - 1):
        out += _tri([pts[0], pts[i], pts[i + 1]], n, col)
    return Mesh(out)
def box(size, col, center=(0, 0, 0)):
    sx, sy, sz = (np.asarray(size, np.float32) / 2)
    cx, cy, cz = center
    v = np.array([[x, y, z] for x in (-sx, sx) for y in (-sy, sy) for z in (-sz, sz)], np.float32) + (cx, cy, cz)
    faces = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    m = None
    for f in faces:
        q = poly_flat([v[i] for i in f], col)
        m = q if m is None else m + q
    return m
def _ring(n, r, y, ry=None):
    ry = r if ry is None else ry
    return [(r * math.cos(2 * math.pi * i / n), y, ry * math.sin(2 * math.pi * i / n)) for i in range(n)]
def cylinder(r, h, col, n=16, smooth=True, r2=None, cap=True):
    r2 = r if r2 is None else r2
    out = []
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p = [(r * math.cos(a0), 0, r * math.sin(a0)), (r * math.cos(a1), 0, r * math.sin(a1)),
             (r2 * math.cos(a1), h, r2 * math.sin(a1)), (r2 * math.cos(a0), h, r2 * math.sin(a0))]
        if smooth:
            n0 = _n((math.cos(a0), (r - r2) / h, math.sin(a0))); n1 = _n((math.cos(a1), (r - r2) / h, math.sin(a1)))
            out += [list(p[0]) + list(n0) + list(col), list(p[2]) + list(n1) + list(col), list(p[1]) + list(n1) + list(col),
                    list(p[0]) + list(n0) + list(col), list(p[3]) + list(n0) + list(col), list(p[2]) + list(n1) + list(col)]
        else:
            out += poly_flat([p[0], p[3], p[2], p[1]], col).data.tolist()
        if cap:
            out += _tri([(0, h, 0), p[3], p[2]][::-1], (0, 1, 0), col)
            out += _tri([(0, 0, 0), p[0], p[1]], (0, -1, 0), col)
    return Mesh(out)
def sphere(r, col, n=14, m=10, sy=1.0, smooth=True):
    out = []
    def P(i, j):
        th, ph = 2 * math.pi * i / n, math.pi * j / m
        return np.array([r * math.sin(ph) * math.cos(th), r * sy * math.cos(ph), r * math.sin(ph) * math.sin(th)], np.float32)
    def N(i, j):
        th, ph = 2 * math.pi * i / n, math.pi * j / m
        return _n([math.sin(ph) * math.cos(th) / 1, math.cos(ph) / sy, math.sin(ph) * math.sin(th)])
    for i in range(n):
        for j in range(m):
            q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            pts = [P(*k) for k in q]
            if smooth:
                ns = [N(*k) for k in q]
                for a, b, c in ((0, 2, 1), (0, 3, 2)):
                    out += [list(pts[x]) + list(ns[x]) + list(col) for x in (a, b, c)]
            else:
                out += poly_flat([pts[0], pts[1], pts[2], pts[3]][::-1], col).data.tolist()
    return Mesh(out)
def ellipsoid(rx, ry, rz, col, n=16, m=12):
    return sphere(1.0, col, n, m).transformed(S(rx, ry, rz))
def tube(path, radii, col, n=12):
    """Tubo suave a lo largo de una curva 3D (cuellos, colas, cables). radii: un radio por punto."""
    path = np.asarray(path, np.float32)
    k = len(path)
    rings = []
    up = np.array([0, 1, 0], np.float32)
    for i in range(k):
        tng = _n(path[min(i + 1, k - 1)] - path[max(i - 1, 0)])
        a = _n(np.cross(tng, up)) if abs(np.dot(tng, up)) < 0.95 else _n(np.cross(tng, [1, 0, 0]))
        b = np.cross(a, tng)
        rings.append([(path[i] + radii[i] * (math.cos(2 * math.pi * j / n) * a + math.sin(2 * math.pi * j / n) * b),
                       _n(math.cos(2 * math.pi * j / n) * a + math.sin(2 * math.pi * j / n) * b)) for j in range(n)])
    out = []
    for i in range(k - 1):
        for j in range(n):
            q = [rings[i][j], rings[i][(j + 1) % n], rings[i + 1][(j + 1) % n], rings[i + 1][j]]
            for a, b, c in ((0, 1, 2), (0, 2, 3)):
                out += [list(q[x][0]) + list(q[x][1]) + list(col) for x in (a, b, c)]
    for end, sgn in ((0, -1), (k - 1, 1)):
        c0 = path[end]; nn = _n(path[end] - path[end - sgn]) if k > 1 else np.array([0, 1, 0])
        for j in range(n):
            p1, p2 = rings[end][j][0], rings[end][(j + 1) % n][0]
            tri = [c0, p1, p2] if sgn > 0 else [c0, p2, p1]
            out += [list(p) + list(nn) + list(col) for p in tri]
    return Mesh(out)
def bezier(p0, p1, p2, k=16, p3=None):
    p0, p1, p2 = (np.asarray(p, np.float32) for p in (p0, p1, p2))
    us = np.linspace(0, 1, k)[:, None]
    if p3 is None:
        return (1 - us) ** 2 * p0 + 2 * (1 - us) * us * p1 + us ** 2 * p2
    p3 = np.asarray(p3, np.float32)
    return (1 - us) ** 3 * p0 + 3 * (1 - us) ** 2 * us * p1 + 3 * (1 - us) * us ** 2 * p2 + us ** 3 * p3
def terrain(w, d, res, height_fn, col_fn):
    """Terreno low-poly facetado: height_fn(x,z)->y, col_fn(x,z,y)->rgb."""
    xs = np.linspace(-w / 2, w / 2, res + 1); zs = np.linspace(-d / 2, d / 2, res + 1)
    out = []
    for i in range(res):
        for j in range(res):
            P = [(xs[i], zs[j]), (xs[i + 1], zs[j]), (xs[i + 1], zs[j + 1]), (xs[i], zs[j + 1])]
            P = [np.array([x, height_fn(x, z), z], np.float32) for x, z in P]
            for tri in ((P[0], P[3], P[2]), (P[0], P[2], P[1])):
                c = np.mean(tri, axis=0)
                out += poly_flat(list(tri), col_fn(c[0], c[2], c[1])).data.tolist()
    return Mesh(out)

# ---------------------------------------------------------------- scene & camera
class Camera:
    def __init__(self, eye=(0, 2, 6), target=(0, 1, 0), fov=40, up=(0, 1, 0)):
        self.eye, self.target, self.fov, self.up = eye, target, fov, up

class Obj:
    def __init__(self, mesh, model=None, emissive=None, cast=True, alpha=1.0):
        self.mesh, self.model = mesh, (np.eye(4, dtype=np.float32) if model is None else model)
        self.emissive = mesh.emissive if emissive is None else emissive
        self.cast, self.alpha = cast, alpha

class Bill:
    """Billboard 2D (sprite RGBA de PIL) anclado por los pies en pos, de height unidades de alto."""
    def __init__(self, img, pos, height, face_camera=True, light=1.0, yaw=0.0, alpha=1.0):
        self.img, self.pos, self.height, self.face, self.light, self.yaw, self.alpha = img, pos, height, face_camera, light, yaw, alpha

class Scene:
    def __init__(self):
        self.objs, self.bills, self.points = [], [], []
        self.sun_dir = _n((-0.45, -1.0, -0.35))
        self.sun_col = (1.0, 0.93, 0.80)
        self.sky_col, self.ground_col = (0.55, 0.62, 0.75), (0.32, 0.27, 0.22)
        self.fog_col, self.fog = (0.75, 0.80, 0.88), 0.0     # densidad de niebla
        self.bg_top, self.bg_bot = (0.45, 0.65, 0.88), (0.95, 0.85, 0.72)
        self.shadow_box = 12.0
        self.exposure = 1.0
    def add(self, mesh, at=None, model=None, **kw):
        m = model if model is not None else (T(*at) if at is not None else None)
        o = Obj(mesh, m, **kw); self.objs.append(o); return o
    def light(self, pos, col=(1.0, 0.75, 0.45), power=6.0, radius=6.0):
        self.points.append((pos, col, power, radius))
    def merge(self):
        """Funde los objetos estáticos en una malla por tipo (emisivo, alfa, sombra): menos llamadas de dibujo."""
        groups = {}
        for o in self.objs:
            k = (round(float(o.emissive), 3), round(float(o.alpha), 3), o.cast)
            groups.setdefault(k, []).append(o.mesh.transformed(o.model).data)
        self.objs = []
        for (em, al, ca), parts in groups.items():
            self.objs.append(Obj(Mesh(np.vstack(parts)), emissive=em, cast=ca, alpha=al))
        return self
    def bill(self, img, pos, height, **kw):
        b = Bill(img, pos, height, **kw); self.bills.append(b); return b

VS = """
#version 330
uniform mat4 mvp; uniform mat4 model; uniform mat4 lmvp;
in vec3 in_pos; in vec3 in_norm; in vec3 in_col;
out vec3 v_pos; out vec3 v_norm; out vec3 v_col; out vec4 v_lpos;
void main(){
  vec4 wp = model * vec4(in_pos,1.0);
  v_pos = wp.xyz; v_norm = mat3(model) * in_norm; v_col = in_col;
  v_lpos = lmvp * wp;
  gl_Position = mvp * vec4(in_pos,1.0);
}"""
FS = """
#version 330
uniform vec3 sun_dir; uniform vec3 sun_col; uniform vec3 sky_col; uniform vec3 ground_col;
uniform vec3 fog_col; uniform float fog; uniform vec3 eye; uniform float emissive; uniform float alpha;
uniform int npts; uniform vec4 pt_pos[4]; uniform vec4 pt_col[4];
uniform sampler2DShadow shadow; uniform float exposure;
in vec3 v_pos; in vec3 v_norm; in vec3 v_col; in vec4 v_lpos;
out vec4 f;
float sh(){
  vec3 p = v_lpos.xyz / v_lpos.w * 0.5 + 0.5;
  if(p.x<0.0||p.x>1.0||p.y<0.0||p.y>1.0) return 1.0;
  float s = 0.0; vec2 tx = 1.0/vec2(textureSize(shadow,0));
  for(int i=-1;i<=1;i++) for(int j=-1;j<=1;j++) s += texture(shadow, vec3(p.xy+vec2(i,j)*tx*1.5, p.z-0.0025));
  return s/9.0;
}
void main(){
  vec3 n = normalize(v_norm);
  if(!gl_FrontFacing) n = -n;
  vec3 alb = pow(v_col, vec3(2.2));
  vec3 amb = mix(ground_col, sky_col, n.y*0.5+0.5);
  float d = max(dot(n, -sun_dir), 0.0);
  vec3 c = alb * (amb + sun_col * d * sh());
  for(int i=0;i<4;i++){ if(i>=npts) break;
    vec3 L = pt_pos[i].xyz - v_pos; float dist = length(L); L /= dist;
    float att = pt_col[i].w / (1.0 + dist*dist*pt_pos[i].w);
    c += alb * pt_col[i].rgb * max(dot(n,L),0.0) * att; }
  // brillo especular suave del sol (aspecto plástico/arcilla)
  vec3 V = normalize(eye - v_pos); vec3 H = normalize(V - sun_dir);
  c += sun_col * pow(max(dot(n,H),0.0), 40.0) * 0.12 * sh();
  c = mix(c, alb*1.6, emissive);
  float fd = 1.0 - exp(-fog * length(eye - v_pos));
  c = mix(c, pow(fog_col, vec3(2.2)), clamp(fd,0.0,1.0));
  c *= exposure;
  c = c / (1.0 + c*0.25);
  f = vec4(pow(c, vec3(1.0/2.2)), alpha);
}"""
SVS = """
#version 330
uniform mat4 lmvp; uniform mat4 model; in vec3 in_pos; in vec3 in_norm; in vec3 in_col;
void main(){ gl_Position = lmvp * model * vec4(in_pos,1.0); }"""
SFS = """
#version 330
void main(){}"""
BVS = """
#version 330
uniform mat4 vp; uniform vec3 c0; uniform vec3 ax; uniform vec3 ay;
in vec2 in_uv; out vec2 uv; out vec3 wp;
void main(){ vec3 p = c0 + ax*(in_uv.x-0.5) + ay*in_uv.y; wp = p; uv = vec2(in_uv.x, 1.0-in_uv.y); gl_Position = vp*vec4(p,1.0); }"""
BFS = """
#version 330
uniform sampler2D tex; uniform float light; uniform vec3 tint; uniform float alpha; uniform vec3 fog_col; uniform float fog; uniform vec3 eye;
in vec2 uv; in vec3 wp; out vec4 f;
void main(){ vec4 c = texture(tex, uv); if(c.a<0.04) discard;
  vec3 col = c.rgb * mix(vec3(1.0), tint, light);
  float fd = 1.0 - exp(-fog * length(eye - wp)); col = mix(col, fog_col, clamp(fd,0.0,1.0)*0.85);
  f = vec4(col, c.a*alpha); }"""
SKY_VS = """
#version 330
in vec2 in_uv; out float y; void main(){ y = in_uv.y; gl_Position = vec4(in_uv*2.0-1.0, 0.9999, 1.0); }"""
SKY_FS = """
#version 330
uniform vec3 top; uniform vec3 bot; in float y; out vec4 f; void main(){ f = vec4(mix(bot, top, smoothstep(0.0,1.0,y)), 1.0); }"""


class Renderer:
    def __init__(self, w=1080, h=1920, samples=4, shadow_res=2048):
        self.w, self.h = w, h
        self.ctx = moderngl.create_standalone_context(backend="egl")
        ctx = self.ctx
        try:
            self.ms = ctx.framebuffer(ctx.renderbuffer((w, h), samples=samples), ctx.depth_renderbuffer((w, h), samples=samples))
        except Exception:
            self.ms = None
        self.fbo = ctx.framebuffer(ctx.renderbuffer((w, h)), ctx.depth_renderbuffer((w, h)))
        self.shadow_tex = ctx.depth_texture((shadow_res, shadow_res))
        self.shadow_tex.compare_func = "<="
        self.shadow_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.sfbo = ctx.framebuffer(depth_attachment=self.shadow_tex)
        self.prog = ctx.program(vertex_shader=VS, fragment_shader=FS)
        self.sprog = ctx.program(vertex_shader=SVS, fragment_shader=SFS)
        self.bprog = ctx.program(vertex_shader=BVS, fragment_shader=BFS)
        self.skyprog = ctx.program(vertex_shader=SKY_VS, fragment_shader=SKY_FS)
        quad = np.array([0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 1], np.float32)
        self.qbuf = ctx.buffer(quad.tobytes())
        self.bvao = ctx.vertex_array(self.bprog, [(self.qbuf, "2f", "in_uv")])
        self.skyvao = ctx.vertex_array(self.skyprog, [(self.qbuf, "2f", "in_uv")])
        self._vao = {}
        self._tex = {}

    def _vaos(self, mesh):
        k = id(mesh)
        if k not in self._vao:
            buf = self.ctx.buffer(mesh.data.tobytes())
            self._vao[k] = (mesh, buf, self.ctx.vertex_array(self.prog, [(buf, "3f 3f 3f", "in_pos", "in_norm", "in_col")]),
                            self.ctx.vertex_array(self.sprog, [(buf, "3f 24x", "in_pos")]))
        return self._vao[k]

    def _texture(self, img):
        k = id(img)
        if k not in self._tex:
            im = img.convert("RGBA")
            t = self.ctx.texture(im.size, 4, im.tobytes())
            t.filter = (moderngl.LINEAR_MIPMAP_LINEAR, moderngl.LINEAR); t.build_mipmaps()
            self._tex[k] = (img, t)
        return self._tex[k][1]

    def clear_cache(self):
        for v in self._vao.values():
            v[1].release(); v[2].release(); v[3].release()
        for v in self._tex.values():
            v[1].release()
        self._vao, self._tex = {}, {}

    def render(self, sc, cam):
        ctx = self.ctx
        V = look_at(cam.eye, cam.target, cam.up)
        P = perspective(cam.fov, self.w / self.h)
        VP = P @ V
        # sombra: ortográfica desde el sol, centrada en el objetivo de la cámara
        c = np.asarray(cam.target, np.float32)
        L = look_at(c - sc.sun_dir * 30, c, (0, 1, 0) if abs(sc.sun_dir[1]) < 0.99 else (0, 0, 1))
        b = sc.shadow_box
        LP = ortho(-b, b, -b, b, 1, 80) @ L
        self.sfbo.use(); self.sfbo.clear(depth=1.0)
        ctx.enable(moderngl.DEPTH_TEST); ctx.disable(moderngl.BLEND)
        self.sprog["lmvp"].write(LP.T.tobytes())
        for o in sc.objs:
            if o.cast:
                self.sprog["model"].write(o.model.T.tobytes())
                self._vaos(o.mesh)[3].render()
        tgt = self.ms or self.fbo
        tgt.use(); tgt.clear(0, 0, 0, 1, depth=1.0)
        ctx.disable(moderngl.DEPTH_TEST)
        self.skyprog["top"].value = tuple(sc.bg_top); self.skyprog["bot"].value = tuple(sc.bg_bot)
        self.skyvao.render()
        ctx.enable(moderngl.DEPTH_TEST)
        pr = self.prog
        for k, v in (("sun_dir", tuple(sc.sun_dir)), ("sun_col", tuple(sc.sun_col)), ("sky_col", tuple(sc.sky_col)),
                     ("ground_col", tuple(sc.ground_col)), ("fog_col", tuple(sc.fog_col)), ("fog", sc.fog),
                     ("eye", tuple(map(float, cam.eye))), ("exposure", sc.exposure)):
            pr[k].value = v
        pts = sc.points[:4]
        pr["npts"].value = len(pts)
        pp = np.zeros((4, 4), np.float32); pc = np.zeros((4, 4), np.float32)
        for i, (pos, col, power, rad) in enumerate(pts):
            pp[i] = (*pos, 1.0 / (rad * rad)); pc[i] = (*col, power)
        pr["pt_pos"].write(pp.tobytes()); pr["pt_col"].write(pc.tobytes())
        pr["lmvp"].write(LP.T.tobytes())
        self.shadow_tex.use(0); pr["shadow"].value = 0
        opaque = [o for o in sc.objs if o.alpha >= 0.999]
        trans = [o for o in sc.objs if o.alpha < 0.999]
        for group, blend in ((opaque, False), (trans, True)):
            if blend:
                ctx.enable(moderngl.BLEND); ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
            for o in group:
                pr["mvp"].write((VP @ o.model).T.tobytes()); pr["model"].write(o.model.T.tobytes())
                pr["emissive"].value = float(o.emissive); pr["alpha"].value = float(o.alpha)
                self._vaos(o.mesh)[2].render()
        # billboards (de lejos a cerca)
        if sc.bills:
            ctx.enable(moderngl.BLEND); ctx.blend_func = moderngl.SRC_ALPHA, moderngl.ONE_MINUS_SRC_ALPHA
            eye = np.asarray(cam.eye, np.float32)
            bp = self.bprog
            bp["vp"].write(VP.T.tobytes()); bp["fog_col"].value = tuple(sc.fog_col); bp["fog"].value = sc.fog
            bp["eye"].value = tuple(map(float, eye))
            amb = np.asarray(sc.sky_col) * 0.6 + np.asarray(sc.sun_col) * 0.5
            for bb in sorted(sc.bills, key=lambda q: -np.linalg.norm(np.asarray(q.pos) - eye)):
                pos = np.asarray(bb.pos, np.float32)
                if bb.face:
                    fwd = eye - pos; fwd[1] = 0; fwd = _n(fwd)
                    ax = _n(np.cross((0, 1, 0), fwd))
                else:
                    ax = np.array([math.cos(bb.yaw), 0, -math.sin(bb.yaw)], np.float32)
                hgt = bb.height; wid = hgt * bb.img.width / bb.img.height
                bp["c0"].value = tuple(map(float, pos)); bp["ax"].value = tuple(map(float, ax * wid))
                bp["ay"].value = (0.0, float(hgt), 0.0)
                tint = np.clip(amb, 0, 1.3)
                bp["tint"].value = tuple(map(float, tint)); bp["light"].value = float(bb.light) * 0.5
                bp["alpha"].value = float(bb.alpha)
                self._texture(bb.img).use(1); bp["tex"].value = 1
                self.bvao.render()
        ctx.disable(moderngl.BLEND)
        if self.ms:
            ctx.copy_framebuffer(self.fbo, self.ms)
        data = self.fbo.read(components=3)
        return np.frombuffer(data, np.uint8).reshape(self.h, self.w, 3)[::-1].copy()

    def project(self, cam, p):
        """Coordenadas de pantalla (px) de un punto 3D, para colocar etiquetas 2D encima."""
        V = look_at(cam.eye, cam.target, cam.up); P = perspective(cam.fov, self.w / self.h)
        q = P @ V @ np.array([*p, 1.0], np.float32)
        q = q[:3] / q[3]
        return ((q[0] * 0.5 + 0.5) * self.w, (1 - (q[1] * 0.5 + 0.5)) * self.h, q[2])
