"""Utilidades comunes: escena Cycles, mallas desde numpy, materiales, cámara y salida EXR."""
import bpy, numpy as np, math, os, sys, time
from mathutils import Vector, Matrix, Quaternion
FPS = 24
OUT = os.environ.get("ZOOM_OUT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "salida"))
CACHE = os.path.join(OUT, "cache"); os.makedirs(CACHE, exist_ok=True)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    c = s.cycles
    c.use_adaptive_sampling = True; c.adaptive_threshold = 0.05; c.adaptive_min_samples = 8
    c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"; c.denoising_prefilter = "FAST"
    c.max_bounces = 6; c.diffuse_bounces = 1; c.glossy_bounces = 2; c.transmission_bounces = 6
    c.transparent_max_bounces = 16; c.caustics_reflective = False; c.caustics_refractive = False
    c.sample_clamp_indirect = 4; c.sample_clamp_direct = 30; c.blur_glossy = 1.0
    s.render.use_persistent_data = True
    s.render.threads_mode = "AUTO"
    return s

def coll(): return bpy.context.scene.collection

def mesh(name, V, F, mat=None, uv=None, smooth=True, attrs=None, link=True):
    V = np.asarray(V, np.float32); F = np.asarray(F, np.int32)
    me = bpy.data.meshes.new(name)
    n = F.shape[1]
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.ravel())
    me.loops.add(F.size); me.loops.foreach_set("vertex_index", F.ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set("loop_start", np.arange(0, F.size, n, dtype=np.int32))
    me.update(calc_edges=True)
    me.shade_smooth() if smooth else me.shade_flat()
    if uv is not None:
        l = me.uv_layers.new(name="UV"); l.data.foreach_set("uv", np.asarray(uv, np.float32)[F.ravel()].ravel())
    for k, a in (attrs or {}).items():
        a = np.asarray(a, np.float32)
        if a.ndim == 1:
            at = me.attributes.new(k, "FLOAT", "POINT"); at.data.foreach_set("value", a)
        else:
            if a.shape[1] == 3: a = np.c_[a, np.ones(len(a), np.float32)]
            at = me.attributes.new(k, "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", a.ravel())
    if mat: me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    if link: coll().objects.link(ob)
    return ob

def inst(me, M, name="i", color=None, parent=None):
    o = bpy.data.objects.new(name, me); o.matrix_world = M
    if color is not None: o.color = (*color, 1)
    coll().objects.link(o)
    if parent: o.parent = parent
    return o

def grid_faces(nx, ny, wrapx=False, wrapy=False):
    """vértice (i,j) -> i*ny+j"""
    i = np.arange(nx if wrapx else nx - 1); j = np.arange(ny if wrapy else ny - 1)
    I, J = np.meshgrid(i, j, indexing="ij"); I2 = (I + 1) % nx; J2 = (J + 1) % ny
    return np.stack([I * ny + J, I2 * ny + J, I2 * ny + J2, I * ny + J2], -1).reshape(-1, 4)

def icos(sub=3, r=1.0):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    V = np.array([v.co[:] for v in bm.verts], np.float32); F = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free()
    return V, F

def tube(P, R, seg=10):
    """tubo a lo largo de una polilínea P con radios R"""
    P = np.asarray(P, float); n = len(P); R = np.broadcast_to(R, n)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-12
    up = np.array([0, 0, 1.0]) if abs(T[0, 2]) < .9 else np.array([1.0, 0, 0])
    N = np.zeros_like(P); v = np.cross(T[0], up); N[0] = v / np.linalg.norm(v)
    for i in range(1, n):
        v = N[i - 1] - T[i] * (N[i - 1] @ T[i]); N[i] = v / (np.linalg.norm(v) + 1e-12)
    B = np.cross(T, N); a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    V = P[:, None] + R[:, None, None] * (np.cos(a)[None, :, None] * N[:, None] + np.sin(a)[None, :, None] * B[:, None])
    return V.reshape(-1, 3), grid_faces(n, seg, wrapy=True)

def join(parts):
    Vs, Fs, o = [], [], 0
    for V, F in parts: Vs.append(V); Fs.append(np.asarray(F) + o); o += len(V)
    return np.concatenate(Vs), np.concatenate(Fs)

# ---------- ruido ----------
def vnoise(p, seed=0):
    """ruido de gradiente 3D vectorizado, ~[-1,1]"""
    p = np.asarray(p, np.float64); i = np.floor(p).astype(np.int64); f = p - i; u = f * f * f * (f * (f * 6 - 15) + 10)
    def h(ix, iy, iz):
        n = (ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
        n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF; n ^= n >> 16; return n
    out = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                n = h(i[..., 0] + a, i[..., 1] + b, i[..., 2] + c)
                t = (n & 1023) / 1023 * 2 * np.pi; z = ((n >> 10) & 1023) / 511.5 - 1; r = np.sqrt(np.clip(1 - z * z, 0, 1))
                d = np.cos(t) * r * (f[..., 0] - a) + np.sin(t) * r * (f[..., 1] - b) + z * (f[..., 2] - c)
                w = (u[..., 0] if a else 1 - u[..., 0]) * (u[..., 1] if b else 1 - u[..., 1]) * (u[..., 2] if c else 1 - u[..., 2])
                out = out + w * d
    return out * 1.6
def fbm(p, o=4, seed=0):
    p = np.asarray(p, float); s = 0; a = .5
    for k in range(o): s = s + a * vnoise(p * 2 ** k, seed + k); a *= .5
    return s
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def wob(t, seed=0, o=3):
    """temblor suave 1D (cámara en mano)"""
    return float(fbm(np.array([[t, seed * 7.31 + .5, .5]]), o, seed)[0])

# ---------- materiales ----------
class Mat:
    def __init__(s, name="m"):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.t.nodes.clear()
        s.out = s.n("ShaderNodeOutputMaterial")
    def n(s, typ, inp=None, **kw):
        nd = s.t.nodes.new(typ)
        for k, v in kw.items(): setattr(nd, k, v)
        for k, v in (inp or {}).items(): s.set(nd, k, v)
        return nd
    def set(s, nd, k, v):
        sk = nd.inputs[k]
        if hasattr(v, "is_output"): s.t.links.new(v, sk)
        elif hasattr(v, "outputs"): s.t.links.new(v.outputs[0], sk)
        else:
            if sk.type == "RGBA" and len(v) == 3: v = (*v, 1)
            sk.default_value = v
    def attr(s, name, out="Fac"): return s.n("ShaderNodeAttribute", attribute_name=name).outputs[out]
    def math(s, op, a, b=0.0, c=None):
        nd = s.n("ShaderNodeMath", operation=op); s.set(nd, 0, a); s.set(nd, 1, b)
        if c is not None: s.set(nd, 2, c)
        return nd.outputs[0]
    def mix(s, f, a, b, blend="MIX"):
        nd = s.n("ShaderNodeMixRGB", blend_type=blend); s.set(nd, 0, f); s.set(nd, 1, a); s.set(nd, 2, b); return nd.outputs[0]
    def ramp(s, f, stops):
        nd = s.n("ShaderNodeValToRGB"); s.set(nd, 0, f); e = nd.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for el, (p, c) in zip(e, stops): el.position = p; el.color = (*c, 1) if len(c) == 3 else c
        return nd.outputs[0]
    def noise(s, scale, detail=3, vec=None, rough=.5, coords="Object"):
        nd = s.n("ShaderNodeTexNoise"); nd.inputs["Scale"].default_value = scale; nd.inputs["Detail"].default_value = detail; nd.inputs["Roughness"].default_value = rough
        s.set(nd, "Vector", vec if vec is not None else s.n("ShaderNodeTexCoord").outputs[coords]); return nd.outputs[0]
    def bump(s, h, strength=.3, dist=.1, normal=None):
        nd = s.n("ShaderNodeBump", {"Height": h, "Strength": strength, "Distance": dist})
        if normal is not None: s.set(nd, "Normal", normal)
        return nd.outputs[0]
    def pbr(s, color, rough=.4, **kw):
        d = {"Base Color": color, "Roughness": rough}; d.update({k.replace("_", " "): v for k, v in kw.items()})
        return s.n("ShaderNodeBsdfPrincipled", d).outputs[0]
    def transl(s, color, normal=None):
        nd = s.n("ShaderNodeBsdfTranslucent", {"Color": color}); 
        if normal is not None: s.set(nd, "Normal", normal)
        return nd.outputs[0]
    def mixs(s, f, a, b):
        nd = s.n("ShaderNodeMixShader"); s.set(nd, 0, f); s.t.links.new(a, nd.inputs[1]); s.t.links.new(b, nd.inputs[2]); return nd.outputs[0]
    def adds(s, a, b):
        nd = s.n("ShaderNodeAddShader"); s.t.links.new(a, nd.inputs[0]); s.t.links.new(b, nd.inputs[1]); return nd.outputs[0]
    def emit(s, color, st): return s.n("ShaderNodeEmission", {"Color": color, "Strength": st}).outputs[0]
    def transp(s, color=(1, 1, 1)): return s.n("ShaderNodeBsdfTransparent", {"Color": color}).outputs[0]
    def facing(s, p=1.0, normal=None):
        """1 en el borde (rasante), 0 de frente"""
        nd = s.n("ShaderNodeLayerWeight", {"Blend": .5})
        if normal is not None: s.set(nd, "Normal", normal)
        return s.math("POWER", nd.outputs["Facing"], p)
    def done(s, sh): s.t.links.new(sh, s.out.inputs[0]); return s.m

def membrane(name, tint, rim, a0=.06, a1=.75, p=2.2, rough=.12, emis=0.0, bump=None, gloss=1.0):
    """membrana translúcida biológica: casi transparente de frente, densa y brillante en el borde"""
    M = Mat(name); nrm = None
    if bump: nrm = M.bump(M.noise(bump[0], 3), bump[1], bump[2])
    f = M.facing(p, nrm); a = M.math("ADD", M.math("MULTIPLY", f, a1 - a0), a0)
    kw = {"Normal": nrm} if nrm is not None else {}
    body = M.mixs(.55, M.pbr(rim, .35, **kw), M.transl(rim, nrm))
    if emis: body = M.adds(body, M.emit(rim, emis))
    base = M.mixs(a, M.transp(tint), body)
    g = M.n("ShaderNodeBsdfGlossy", {"Color": (1, 1, 1), "Roughness": rough})
    if nrm is not None: M.set(g, "Normal", nrm)
    fr = M.n("ShaderNodeFresnel", {"IOR": 1.33})
    if nrm is not None: M.set(fr, "Normal", nrm)
    lp = M.n("ShaderNodeLightPath")
    k = M.math("MULTIPLY", M.math("MULTIPLY", fr.outputs[0], gloss), M.math("SUBTRACT", 1.0, lp.outputs["Is Shadow Ray"]))
    return M.done(M.mixs(k, base, g.outputs[0]))

def image(name, arr, data=True):
    """numpy (H,W[,3]) fila 0 = abajo -> imagen float"""
    a = np.asarray(arr, np.float32); H, W = a.shape[:2]
    if a.ndim == 2: a = np.repeat(a[..., None], 3, 2)
    im = bpy.data.images.new(name, W, H, float_buffer=True, alpha=False)
    im.colorspace_settings.name = "Non-Color" if data else "Linear Rec.709"
    im.pixels.foreach_set(np.concatenate([a, np.ones((H, W, 1), np.float32)], 2).ravel()); im.update(); im.pack()
    return im

# ---------- luces / mundo ----------
def sun(dirv, strength, color, angle=.03):
    l = bpy.data.lights.new("sol", "SUN"); l.energy = strength; l.color = color; l.angle = angle
    o = bpy.data.objects.new("sol", l); o.rotation_euler = Vector(dirv).to_track_quat("-Z", "Y").to_euler(); coll().objects.link(o); return o
def area(loc, target, size, power, color, spread=math.pi):
    l = bpy.data.lights.new("a", "AREA"); l.energy = power; l.color = color; l.size = size; l.spread = spread
    o = bpy.data.objects.new("a", l); o.location = loc; o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); coll().objects.link(o); return o
def world(stops, strength=1, noise=None, axis=2):
    """degradado vertical + manchas de luz (sirve de entorno para los reflejos)"""
    w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True
    M = Mat.__new__(Mat); M.m = w; M.t = w.node_tree; M.t.nodes.clear(); out = M.n("ShaderNodeOutputWorld")
    g = M.n("ShaderNodeTexCoord").outputs["Generated"]; sep = M.n("ShaderNodeSeparateXYZ"); M.set(sep, 0, g)
    c = M.ramp(M.math("MULTIPLY_ADD", sep.outputs[axis], .5, .5), stops)
    if noise:
        sc, lo, hi, col, amt = noise
        n = M.n("ShaderNodeMapRange", {"Value": M.noise(sc, 2, g), "From Min": lo, "From Max": hi}).outputs[0]
        c = M.mix(1.0, c, M.mix(n, (0, 0, 0), tuple(np.array(col) * amt)), "ADD")
    b = M.n("ShaderNodeBackground", {"Color": c, "Strength": strength}); M.t.links.new(b.outputs[0], out.inputs[0]); return w

# ---------- cámara ----------
class Cam:
    def __init__(s, lens=50, blades=0):
        c = bpy.data.cameras.new("cam"); s.o = bpy.data.objects.new("cam", c); coll().objects.link(s.o); bpy.context.scene.camera = s.o
        c.sensor_fit = "VERTICAL"; c.sensor_height = 36; c.lens = lens; c.dof.use_dof = True; c.dof.aperture_blades = blades; c.clip_start = 1e-4; c.clip_end = 1e4; s.c = c
    def set(s, pos, look, focus, radius, roll=0.0, lens=None, up=(0, 0, 1)):
        pos = Vector(pos); d = (Vector(look) - pos).normalized()
        r = d.cross(Vector(up)).normalized(); u = r.cross(d)
        M = Matrix((r, u, -d)).transposed(); M = M @ Matrix.Rotation(roll, 3, "Z")
        s.o.matrix_world = Matrix.Translation(pos) @ M.to_4x4()
        if lens: s.c.lens = lens
        s.c.dof.focus_distance = max(focus, 1e-4); s.c.dof.aperture_fstop = max(s.c.lens * 1e-3 / (2 * max(radius, 1e-6)), 1e-5)

def run(name, update, nframes, mist=None):
    """python escena.py [inicio fin paso ancho muestras]"""
    a = [float(x) for x in sys.argv[1:]]; f0, f1, st, W, sp = (a + [0, nframes, 1, 720, 32][len(a):])[:5]
    s = bpy.context.scene; r = s.render; r.resolution_x = int(W); r.resolution_y = int(round(W * 16 / 9 / 2) * 2); r.resolution_percentage = 100
    s.cycles.samples = int(sp); vl = s.view_layers[0]
    if mist: vl.use_pass_mist = True; s.world.mist_settings.start = mist[0]; s.world.mist_settings.depth = mist[1]; s.world.mist_settings.falloff = "LINEAR"
    im = r.image_settings
    im.media_type = "MULTI_LAYER_IMAGE"; im.file_format = "OPEN_EXR_MULTILAYER"; im.color_depth = "16"; im.exr_codec = "DWAA"
    d = os.path.join(OUT, name if W >= 540 else name + "_prev"); os.makedirs(d, exist_ok=True)
    for f in range(int(f0), int(min(f1, nframes)), int(st)):
        p = os.path.join(d, f"{f:04d}.exr")
        if os.path.exists(p) and W >= 540: continue
        t = time.time(); s.cycles.seed = f; s.frame_set(f); update(f); r.filepath = p; bpy.ops.render.render(write_still=True)
        print(f"{name} {f} {time.time() - t:.1f}s", flush=True)
