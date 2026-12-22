"""Toma 3: cámara subestomática y mesófilo; células translúcidas llenas de cloroplastos hasta entrar en una."""
from base import *
rng = np.random.default_rng(5); s = reset(); s.cycles.transparent_max_bounces = 28
sh = membrane("pared", (.90, .97, .84), (.36, .60, .14), .07, .62, 2.6, .10, bump=(2.4, .25, .08))
shH = membrane("paredH", (.92, .98, .86), (.40, .64, .16), .05, .6, 2.6, .08, bump=(3.4, .25, .05))
C = Mat("cloroplasto"); oc = C.noise(5.5, 3); f = C.facing(1.5)
cc = C.mix(f, C.ramp(oc, [(.28, (.012, .115, .016)), (.5, (.045, .24, .018)), (.75, (.17, .40, .035))]), (.42, .60, .14))
C.done(C.adds(C.mixs(.45, C.pbr(cc, .38, Normal=C.bump(C.noise(16, 4, rough=.65), .35, .03), Coat_Weight=.2, Coat_Roughness=.15), C.transl((.50, .82, .10))), C.emit((.05, .16, .012), .06)))
iv, iF = icos(5); cv, cf = icos(3)
def cell(kind, seed, nch, sub=5):
    r = np.random.default_rng(seed); v = iv.copy()
    if kind == "pal": v = v * [1, 1, 1]; z = v[:, 2]; v[:, 2] = z * .62 + np.sign(z) * smooth(0, .75, np.abs(z)) * 1.75; v[:, :2] *= (1 - .10 * smooth(1.5, 2.4, np.abs(v[:, 2])))[:, None]; v = v * (1 + .07 * vnoise(v * .9 + seed, 2))[:, None]
    else: n = fbm(iv * .95 + seed * 3.1, 2, seed); v = iv * (1 + .95 * n)[:, None] * [1.15, 1, .95]
    # normales
    a, b, c = v[iF[:, 0]], v[iF[:, 1]], v[iF[:, 2]]; fn = np.cross(b - a, c - a); N = np.zeros_like(v); [np.add.at(N, iF[:, k], fn) for k in range(3)]; N /= np.linalg.norm(N, axis=1, keepdims=True)
    parts, pts, tries = [], [], 0
    while len(pts) < nch and tries < 9000:
        tries += 1; i = r.integers(len(v)); p = v[i] - N[i] * r.uniform(.12, .17)
        if all(np.linalg.norm(p - q) > .27 for q in pts):
            pts.append(p); q = np.array(Vector(N[i]).to_track_quat("Z", "Y").to_matrix()); sc = r.uniform(.8, 1.12)
            w = cv * [.175 * sc, .135 * sc, .072] * (1 + .10 * vnoise(cv * 1.5 + i, 1))[:, None]; t = r.uniform(0, 6.28); w[:, :2] = w[:, :2] @ [[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]]
            parts.append((w @ q.T + p, cf))
    return (v, iF), join(parts)
nuc = Mat("nucleo"); nuc.done(nuc.mixs(.45, nuc.pbr((.42, .50, .30), .35, Subsurface_Weight=.2), nuc.transp((.8, .9, .7))))
lib = {}
for k, n, c in [("pal", 3, 105), ("esp", 5, 78)]:
    lib[k] = []
    for j in range(n):
        S, H = cell(k, j + 1 + (k == "esp") * 10, c); lib[k].append((mesh("s", *S, sh, link=False).data, mesh("c", *H, C.m, link=False).data))
def put(kind, j, M4, hero=False):
    a, b = lib[kind][j]; o = inst(a, M4, "pared"); inst(b, M4, "cl")
    if hero: o.data = a.copy(); o.data.materials[0] = shH
# el eje de avance es +Y; las células en empalizada quedan al fondo, tumbadas hacia la cámara
T = Vector((.25, 13.2, .35)); placed = [(T, 1.0)]
put("pal", 0, Matrix.Translation(T + Vector((0, 1.4, 0))) @ Matrix.Rotation(math.radians(90), 4, "X"), True)
for ix in range(-6, 7):
    for iz in range(-8, 9):
        p = Vector((T.x + ix * 2.12 + (iz % 2) * 1.06, T.y + 1.7 + rng.uniform(-.5, .7), T.z + iz * 1.86))
        if (ix, iz) == (0, 0): continue
        put("pal", rng.integers(3), Matrix.Translation(p + Vector(rng.normal(0, .07, 3)).to_3d()) @ Matrix.Rotation(math.radians(90 + rng.normal(0, 5)), 4, "X") @ Matrix.Rotation(rng.uniform(0, 6.28), 4, "Z") @ Matrix.Diagonal((rng.uniform(.9, 1.03), rng.uniform(.9, 1.03), rng.uniform(.9, 1.1), 1)))
pts = []; tr = 0
while len(pts) < 62 and tr < 60000:
    tr += 1; p = Vector((rng.uniform(-8, 8), rng.uniform(1.4, 10.6), rng.uniform(-12, 12)))
    axis = Vector((T.x * p.y / T.y, p.y, T.z * p.y / T.y)); 
    if (p - axis).length < 1.75 + .02 * p.y: continue
    if all((p - q).length > 1.95 for q in pts): pts.append(p); put("esp", rng.integers(5), Matrix.Translation(p) @ Quaternion(rng.normal(size=4)).normalized().to_matrix().to_4x4() @ Matrix.Scale(rng.uniform(.85, 1.1), 4))
# gotitas de agua condensada y partículas
W = Mat("agua"); W.done(W.mixs(W.facing(2.0), W.transp(), W.mixs(.5, W.n("ShaderNodeBsdfGlossy", {"Roughness": .05}).outputs[0], W.transl((.8, 1, .7))))); wm = mesh("g", *icos(3), W.m, link=False); motes = []
for i in range(190):
    p = Vector((rng.uniform(-4, 4), rng.uniform(-1, 11), rng.uniform(-6, 6))); motes.append((inst(wm.data, Matrix(), "m"), p, rng.normal(0, .12, 3), float(np.clip(rng.lognormal(-3.7, .6), .008, .09))))
E1 = Mat("luz"); E1.done(E1.emit(E1.ramp(E1.noise(.16, 2), [(.38, (.02, .07, .005)), (.68, (.55, .72, .12))]), 1.0)); mesh("telon", [(-40, 24, -50), (40, 24, -50), (40, 24, 50), (-40, 24, 50)], [(0, 1, 2, 3)], E1.m)
world([(0, (.02, .05, .01)), (.5, (.05, .12, .025)), (1, (.30, .44, .16))], .55)
area((-3, 20, 9), (0, 6, 0), 7, 3800, (1, .95, .62)); area((6, -3, 6), (0, 9, 0), 5, 2300, (.85, .97, 1)); sun((-.55, .75, -.35), 2.4, (1, .93, .72), .12); sun((.35, -.75, -.6), 2.6, (1, .96, .7), .08)
cam = Cam(38)
def upd(f):
    t = f / FPS; u = f / 96; e = Vector((0, 0, 0))
    # avance: distancia al objetivo exponencial
    lz = .42 * t + .05 * t * t + 1.35 * max(t - 3.05, 0) ** 1.5; D = 15.2 * math.exp(-lz); k = float(smooth(15, 3, D)); tg = T + Vector((0, -.95, 0))
    pos = tg + Vector((-.05 * math.sin(t * .9) * D * .4, -D, .035 * math.sin(t * .8 + .6) * D)) + Vector((wob(t, 1), 0, wob(t, 2))) * .01 * D
    fo = D * .55 + .9 if D > 5 else D * (.73 + .27 * (1 - (D - .0) / 5)); fo = D * (1 - k) * .5 + k * D + (1 - k) * .4
    cam.set(pos, tg + Vector((wob(t * .9, 3), 0, wob(t * .9, 4))) * .02 * D, fo, .013 * D + .035 * (D > .8) + .012, roll=.16 * math.sin(t * .5) + .02 * wob(t, 5))
    for o, p, v, r in motes: o.matrix_world = Matrix.Translation(p + Vector(v * t) + Vector((wob(t * .4 + p.x, 7), wob(t * .4 + p.y, 8), wob(t * .4 + p.z, 9))) * .25) @ Matrix.Scale(r, 4)
if __name__ == "__main__": run("e3", upd, 96, mist=(2, 18))
