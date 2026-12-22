"""Toma 1: cámara en mano grabando una hoja con rocío; el zoom entra hasta las nervaduras."""
from base import *
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
L = 10.0; HW = 3.3; PX = 380
def width(u): 
    u = np.clip(u, 0, 1); return HW * 1.62 * (u ** .62) * (1 - u) ** .95 * (1 + .25 * (1 - u))
def fields():
    fn = CACHE + "/hoja.npz"
    if os.path.exists(fn): z = np.load(fn); return z["h"], z["v"], z["c"]
    x = np.arange(0, L, 1 / PX); y = np.arange(-HW - .2, HW + .2, 1 / PX); X, Y = np.meshgrid(x, y)   # filas=y
    q = np.stack([X, Y, 0 * X], -1); lo = q[::8, ::8]
    import cv2
    up = lambda a: cv2.resize(a.astype(np.float32), (X.shape[1], X.shape[0]), interpolation=cv2.INTER_CUBIC)
    wx = up(fbm(lo * .9, 3, 1)) * .22; wy = up(fbm(lo * .9, 3, 2)) * .22
    ax = np.abs(Y + wy * .15); side = Y > 0
    S = X + wx * .5 - (.62 * ax + .055 * ax ** 2) + side * .37
    sp = .92; k = np.floor(S / sp); fr = S / sp - k; dsec = np.minimum(fr, 1 - fr) * sp * .8
    mid = np.abs(Y + wy * .08)
    # terciarias: escalera irregular entre secundarias; cuaternarias: red poligonal
    rng = np.random.default_rng(3)
    def vor(cell, jit, seed, an=1.0):
        r = np.random.default_rng(seed); gx, gy = np.meshgrid(np.arange(-1, L + 1, cell * an), np.arange(-HW - 1, HW + 1, cell)); P = np.stack([gx.ravel(), gy.ravel()], 1) + r.uniform(-jit, jit, (gx.size, 2)) * cell
        w = .35 * cell; f = 1.3 / cell
        nx = cv2.resize(fbm(q[::3, ::3] * f, 2, seed).astype(np.float32), (X.shape[1], X.shape[0])); ny = cv2.resize(fbm(q[::3, ::3] * f, 2, seed + 9).astype(np.float32), (X.shape[1], X.shape[0]))
        Q = np.stack([(X + nx * w).ravel(), (Y + ny * w).ravel()], 1).astype(np.float32); d, i = cKDTree(P / [an, 1]).query(Q / np.float32([an, 1]), k=2, workers=-1)
        return ((d[:, 1] - d[:, 0]) * .5).reshape(X.shape).astype(np.float32), i[:, 0].reshape(X.shape)
    T = ax * .9 + X * .45 + wx * 1.1 + ((k * 7919 + side * 31) % 13) / 13; ts = .36; ft = T / ts - np.floor(T / ts); dter = np.minimum(ft, 1 - ft) * ts
    d3, i3 = vor(.27, .45, 5); d4, _ = vor(.105, .48, 6); d5, _ = vor(.042, .48, 7)
    dter = np.minimum(dter, d3 * 1.3)
    g = lambda d, w: np.exp(-(d / w) ** 2)
    taper = np.clip(1 - X / L, .12, 1); mw = .035 + .06 * taper; sw = .026 * np.clip(1.2 - ax / 3.4, .3, 1)
    v = np.maximum.reduce([g(mid, mw), .85 * g(dsec, sw), .55 * g(dter, .014), .33 * g(d4, .0085), .16 * g(d5, .005)])
    puff = lambda d, w: 1 - np.exp(-d / w)
    h = .070 * puff(dsec, .16) * puff(mid, .2) + (.026 * puff(dter, .05) + .010 * puff(d4, .02) + .0035 * puff(d5, .009)) * puff(dsec, .05) * puff(mid, .06)
    h -= .02 * g(mid, mw * 1.3) + .012 * g(dsec, sw)
    c = (up(fbm(lo * 1.1, 4, 11)) + .35 * (rng.random(4096)[i3 % 4096] - .5)).astype(np.float32); c = gaussian_filter(c, 3)
    h, v = h.astype(np.float32), v.astype(np.float32); np.savez(fn, h=h, v=v, c=c); return h, v, c

def leaf_verts(h, nx, ny, bend=1.0, seed=0, serr=True):
    u = np.linspace(.0005, .9995, nx); t = np.linspace(-1, 1, ny); U, T = np.meshgrid(u, t, indexing="ij")
    W = width(U)
    if serr:
        s = U * 34; saw = (s - np.floor(s)); W = W * (1 + .035 * (saw ** 1.5 - .4) * np.abs(T) ** 14 * smooth(.0, .1, U) * smooth(1, .9, U))
    x = U * L; y = T * W
    H = h[np.clip(((y + HW + .2) * PX).astype(int), 0, h.shape[0] - 1), np.clip((x * PX).astype(int), 0, h.shape[1] - 1)] if h is not None else 0
    edge = np.abs(T); z = H * smooth(1.0, .93, edge) + .32 * np.abs(y) ** 1.15 * bend * .8 - .028 * (x - 3) ** 2 * bend
    z = z + .16 * edge ** 3 * np.sin(x * 2.1 + seed + (T > 0) * 1.7) + .05 * edge ** 2 * np.sin(x * 5.3 + seed * 2)
    V = np.stack([x, y, z], -1).reshape(-1, 3); uv = np.stack([x / L, (y + HW + .2) / (2 * HW + .4)], -1).reshape(-1, 2)
    return V, uv, grid_faces(nx, ny)

def leaf_mat(ih, hero=True):
    M = Mat("hoja"); uv = M.n("ShaderNodeUVMap", uv_map="UV").outputs[0]
    tex = M.n("ShaderNodeTexImage", {"Vector": uv}, image=ih, interpolation="Linear").outputs[0]
    sep = M.n("ShaderNodeSeparateColor"); M.set(sep, 0, tex); hh, v, c = sep.outputs
    base = M.ramp(M.math("MULTIPLY_ADD", c, .9, .5), [(.15, (.012, .062, .006)), (.5, (.028, .115, .010)), (.85, (.070, .19, .018))])
    col = M.mix(M.math("MULTIPLY", v, .9), base, (.34, .46, .13))
    tr = M.mix(M.math("MULTIPLY", v, .8), M.ramp(M.math("MULTIPLY_ADD", c, .9, .5), [(.15, (.11, .33, .008)), (.85, (.32, .56, .02))]), (.40, .55, .10))
    n = M.bump(hh, .9, .09) if hero else None
    if hero: n = M.bump(M.noise(260, 2), .16, .004, n)
    kw = {"Normal": n} if hero else {}
    r = M.n("ShaderNodeMapRange", {"Value": M.math("ADD", c, .5), "To Min": .4, "To Max": .62}).outputs[0]
    p = M.pbr(col, r, Specular_IOR_Level=.55, Coat_Weight=.05, Coat_Roughness=.25, **kw)
    return M.done(M.mixs(.42, p, M.transl(tr, n)))

def main():
    s = reset(); h, v, c = fields()
    pk = np.stack([h / .15, v, c], -1); ih = image("h", pk)
    import cv2; il = image("hl", cv2.resize(pk, None, fx=.12, fy=.12, interpolation=cv2.INTER_AREA))
    m = leaf_mat(ih); m2 = leaf_mat(il, False)
    V, uv, F = leaf_verts(h, 1500, 900); hero = mesh("hoja", V, F, m, uv)
    Vg = V.reshape(1500, 900, 3); rng = np.random.default_rng(8)
    # --- rocío: casquetes de agua apoyados sobre el relieve ---
    N = np.cross(np.gradient(Vg, axis=0), np.gradient(Vg, axis=1)); N /= np.linalg.norm(N, axis=-1, keepdims=True)
    sv, sf = icos(4); drops, cen = [], []; TG = (5.35, 1.02)
    cand = [(5.02, 1.42, .17), (5.75, .62, .12), (6.1, 1.5, .23), (4.5, .75, .2), (4.95, .62, .062), (5.62, 1.32, .055)]
    while len(cand) < 210:
        x, y = rng.uniform(.6, 9.4), rng.uniform(-2.9, 2.9); r = float(np.clip(rng.lognormal(-2.85, .62), .016, .34))
        if abs(y) < width(np.array(x / L)) * .92 and np.hypot(x - TG[0], y - TG[1]) > r * 1.3 + .28 and all(np.hypot(x - a, y - b) > (r + q) * 1.12 for a, b, q in cand): cand.append((x, y, r))
    fl = Vg.reshape(-1, 3); tree = cKDTree(fl[:, :2]); nf = N.reshape(-1, 3)
    for x, y, r in cand:
        _, i = tree.query([x, y], k=60); p = fl[i].mean(0); n = nf[i].mean(0); n /= np.linalg.norm(n)
        q = np.array(Vector(n).to_track_quat("Z", "Y").to_matrix()); fz = .92 - .3 * min(r / .34, 1)
        w = sv * [1, 1, fz] * (1 + .05 * vnoise(sv * 1.1 + x * 9, 4))[:, None]
        w[:, 2] = np.where(w[:, 2] < 0, w[:, 2] * .55, w[:, 2]); drops.append(((w * r) @ q.T + p + n * r * .22, sf))
    W = Mat("agua"); lp = W.n("ShaderNodeLightPath")
    gl = W.n("ShaderNodeBsdfGlass", {"Color": (1, 1, 1), "Roughness": 0.0, "IOR": 1.40}).outputs[0]
    W.done(W.mixs(W.math("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]), gl, W.transp(W.ramp(W.facing(1.0), [(.0, (1, 1, 1)), (.35, (.62, .64, .6)), (.75, (.16, .19, .15)), (1, (.06, .08, .06))]))))
    dv, df = join(drops); dr = mesh("gotas", dv, df, W.m); dr.parent = hero
    # peciolo y tallo
    P = np.array([[.45, 0, -.24], [-.5, 0, -.42], [-2.2, .05, -1.1], [-7.5, .1, -4.6]]); tt = np.linspace(0, 3, 40); P = np.stack([np.interp(tt, range(4), P[:, k]) for k in range(3)], 1)
    P = np.stack([gaussian_filter(P[:, k], 3, mode="nearest") for k in range(3)], 1)
    St = Mat("tallo"); St.done(St.pbr(St.ramp(St.noise(1.5), [(.3, (.06, .13, .02)), (.7, (.16, .1, .035))]), .45, Subsurface_Weight=.15))
    tv, tf = tube(P, np.interp(np.arange(40), [0, 3, 8, 39], [.003, .055, .095, .16]), 20); pe = mesh("peciolo", tv, tf, St.m); pe.parent = hero
    # --- follaje de fondo ---
    V2, uv2, F2 = leaf_verts(h, 160, 90); lowo = mesh("low", V2, F2, m2, uv2, link=False)
    # la hoja mira a la cámara, que está en -Y
    hero.matrix_world = Matrix.Translation((1.2, 0, 4.4)) @ Matrix.Rotation(math.radians(116), 4, "Y") @ Matrix.Rotation(math.radians(-90), 4, "X").to_4x4() 
    R = Matrix(((0, -.94, -.34), (.30, .32, -.90), (-.95, .10, -.29)))   # columnas: eje hoja, ancho, normal
    ex = Vector((-.33, .12, -.93)).normalized(); ez = Vector((.16, -.93, .30)); ez = (ez - ex * ez.dot(ex)).normalized(); ey = ez.cross(ex)
    base_M = Matrix((ex, ey, ez)).transposed().to_4x4(); base_M.translation = Vector((1.7, 0, 4.7)); hero.matrix_world = base_M
    for i in range(150):
        near = i < 26
        if near: d = rng.uniform(8, 16); x = rng.uniform(-11, 11); z = rng.uniform(-11, 11)
        else: d = rng.uniform(12, 45); x = rng.uniform(-1, 1) * (7 + d * .55); z = rng.uniform(-1, 1) * (9 + d * .8)
        if near and abs(x) < 3.4 and abs(z) < 6: continue
        if near and x > 0 and z > -2 and rng.random() < .75: continue
        q = Quaternion(rng.normal(size=4)).normalized(); e = Vector((rng.normal(0, .6), rng.normal(0, .5), -1)).normalized(); nn = Vector((rng.normal(0, .7), -1, rng.normal(.5, .5))); nn = (nn - e * nn.dot(e)).normalized()
        M4 = Matrix((e, nn.cross(e), nn)).transposed().to_4x4(); sc = rng.uniform(.6, 1.25); inst(lowo.data, Matrix.Translation((x, d, z + 4)) @ M4 @ Matrix.Scale(sc, 4))
    # ramitas y destellos lejanos (bokeh del sol entre el follaje)
    B = Mat("b"); oi = B.n("ShaderNodeObjectInfo"); B.done(B.emit(oi.outputs["Color"], 1.0)); bv, bf = icos(2); bo = mesh("bk", bv, bf, B.m, link=False)
    for i in range(120):
        d = rng.uniform(40, 75); x = rng.uniform(-.55, .55) * d; z = rng.uniform(-.3, .75) * d; k = rng.lognormal(1.6, .7)
        col = np.array([[1, .93, .55], [.75, 1, .4], [1, 1, .85]][rng.integers(3)]) * k; inst(bo.data, Matrix.Translation((x, d, z)) @ Matrix.Scale(rng.uniform(.25, .7), 4), color=col).visible_diffuse = False
    G = Mat("fondo"); f = G.noise(.045, 3); G.done(G.emit(G.ramp(f, [(.3, (.006, .018, .005)), (.5, (.05, .11, .018)), (.7, (.36, .47, .10))]), 1.1))
    mesh("telon", [(-90, 80, -70), (90, 80, -70), (90, 80, 90), (-90, 80, 90)], [(0, 1, 2, 3)], G.m)
    world([(.0, (.02, .035, .012)), (.42, (.05, .10, .03)), (.55, (.35, .46, .28)), (.75, (1.0, 1.08, 1.1)), (1, (1.5, 1.7, 2.1))], .62, (3.2, .52, .7, (1, .95, .7), 2.2))
    sun((.62, -.42, -.62), 5.2, (1, .87, .66), .012)       # contraluz: atraviesa la hoja
    sun((.45, .62, -.60), 2.0, (1, .95, .86), .09)
    # polvo / polen
    D = Mat("polvo"); D.done(D.mixs(.5, D.transl((.9, .85, .6)), D.emit((1, .9, .6), .5))); dm = mesh("p", *icos(1), D.m, link=False); dust = []
    for i in range(70): dust.append((inst(dm.data, Matrix(), "p"), rng.uniform([-4, -13, -5], [4, 5, 12]), rng.normal(0, .25, 3), rng.uniform(.006, .02)))
    for k in (B.m, G.m, D.m): k.cycles.emission_sampling = "NONE"
    cam = Cam(50); tl = Vector((TG[0], TG[1], 0)); _, i = tree.query(TG); tl = Vector(fl[i]); nl = Vector(nf[i])
    def upd(f):
        t = f / FPS
        a = .035 * math.sin(t * 1.5) + .02 * wob(t * .8, 3); b = .02 * math.sin(t * 1.1 + 1) + .02 * wob(t, 4)
        hero.matrix_world = Matrix.Translation(base_M.translation) @ Matrix.Rotation(a * .6, 4, "Y") @ Matrix.Rotation(b, 4, "Z") @ base_M.to_3x3().to_4x4()
        T = hero.matrix_world @ tl; n = (hero.matrix_world.to_3x3() @ nl).normalized()
        # distancia: sujeta ~1.2 s, luego zoom exponencial que acelera al final
        z = max(t - 1.0, 0); lz = .50 * z ** 1.35 / (1 + .06 * z); D = max(17.5 * math.exp(-lz * .95), .30)
        k = smooth(17, 3, D); vd = (Vector((-.10, -1, .06)).normalized() * (1 - k) + (n + Vector((-.25, -.1, -.30))).normalized() * k).normalized()
        cen = Vector((.1, 0, 0.3)); look = cen.lerp(T, float(smooth(16, 5, D)))
        sh = D * .012 * (1 + .5 * math.exp(-t)); off = Vector((wob(t * 1.3, 11), wob(t * 1.3, 12), wob(t * 1.3, 13))) * sh * 1.6
        pos = look + vd * D + off; look = look + Vector((wob(t * 1.7, 21), 0, wob(t * 1.7, 22))) * sh
        # autofoco que duda al inicio
        fo = (T - pos).length if D < 9 else (look - pos).length; fo *= 1 + .55 * math.exp(-((t - .20) / .25) ** 2) - .06 * math.exp(-((t - .95) / .16) ** 2)
        cam.set(pos, look, fo, .0095 * D + .025, roll=.02 * wob(t * .9, 31) - .03)
        for o, p0, vv, r in dust:
            p = p0 + vv * t + np.array([wob(t * .5 + p0[0], 41), wob(t * .5 + p0[1], 42), wob(t * .5 + p0[2], 43)]) * .5
            o.matrix_world = Matrix.Translation(p) @ Matrix.Scale(r, 4)
    run("e1", upd, 146)
main()
