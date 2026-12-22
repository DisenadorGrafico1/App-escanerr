"""Toma 2: epidermis (células en puzle), granos de polen y un estoma que se abre; la cámara entra por el poro."""
from base import *
from scipy.spatial import cKDTree
import cv2
rng = np.random.default_rng(21); R = 17.0; NG = 1500
s = reset()
A, B = .92, .66                                       # semiejes del estoma (y, x)
P = [(0, 0, .0)]
while len(P) < 62:
    p = rng.uniform(-R, R, 2)
    if all(np.hypot(p[0] - a, p[1] - b) > 2.9 for a, b, _ in P): P.append((*p, rng.uniform(-.7, .7)))
g = np.linspace(-R, R, NG); X, Y = np.meshgrid(g, g, indexing="ij"); q = np.stack([X, Y, 0 * X], -1)
rs = lambda a: cv2.resize(a.astype(np.float32), (NG, NG), interpolation=cv2.INTER_CUBIC)
wx = rs(fbm(q[::2, ::2] * 1.75, 2, 1)) * .46; wy = rs(fbm(q[::2, ::2] * 1.75, 2, 5)) * .46
e = np.full(X.shape, 9.0)
for a, b, t in P:
    dx, dy = X - a, Y - b; u = dx * np.cos(t) + dy * np.sin(t); v = -dx * np.sin(t) + dy * np.cos(t); e = np.minimum(e, np.hypot(u / B, v / A))
fade = smooth(1.0, 1.9, e); c = np.arange(-R - 1, R + 1, 1.32); cx, cy = np.meshgrid(c, c); C = np.stack([cx.ravel(), cy.ravel()], 1) + rng.uniform(-.5, .5, (cx.size, 2))
C = C[[all(np.hypot(x - a, y - b) > 1.35 for a, b, _ in P) for x, y in C]]
# anillo de células acompañantes alrededor de cada estoma
ring = [(a + 1.42 * np.cos(k), b + 1.42 * np.sin(k)) for a, b, t in P for k in np.arange(5) * 2 * np.pi / 5 + t]; C = np.r_[C, ring]
d, idx = cKDTree(C).query(np.stack([(X + wx * fade).ravel(), (Y + wy * fade).ravel()], 1), k=2, workers=-1)
dc = ((d[:, 1] - d[:, 0]) * .5).reshape(X.shape); idc = idx[:, 0].reshape(X.shape); ds = (e - 1) * .75
dd = np.maximum(np.minimum(dc, ds), 0); H = .24 * (1 - np.exp(-dd / .10)) + .13 * smooth(0, .55, dd)
H += rs(fbm(q[::4, ::4] * .25, 2, 9)) * .7 * smooth(1, 5, np.hypot(X, Y)) + .03 * rs(fbm(q[::1, ::1] * 2.2, 3, 12)) - .05
tint = rng.random(len(C))[idc]; wall = np.exp(-(dd / .045) ** 2)
F = grid_faces(NG, NG); keep = (e.ravel()[F] > .93).all(1); F = F[keep]

M = Mat("epidermis"); wa, ti = M.attr("wall"), M.attr("tint")
col = M.ramp(M.math("ADD", M.math("MULTIPLY", ti, .55), M.math("MULTIPLY", M.noise(1.3, 4), .5)), [(.15, (.030, .125, .012)), (.5, (.070, .205, .024)), (.9, (.19, .33, .055))])
col = M.mix(M.math("MULTIPLY", wa, .75), col, (.42, .60, .17))
oc = M.n("ShaderNodeTexCoord").outputs["Object"]; mp = M.n("ShaderNodeMapping", {"Vector": M.n("ShaderNodeVectorMath", {0: oc, 1: M.n("ShaderNodeTexNoise", {"Vector": oc, "Scale": .8}).outputs["Color"]}, operation="ADD").outputs[0], "Scale": (4.0, 17.0, 6.0), "Rotation": (0, 0, .6)})
n = M.bump(M.noise(1.6, 4, mp.outputs[0], .6), .42, .055); n = M.bump(M.noise(42, 3, rough=.7), .22, .014, n)
tr = M.mix(M.math("MULTIPLY", wa, .7), (.16, .42, .015), (.50, .72, .14))
ro = M.n("ShaderNodeMapRange", {"Value": M.noise(2.5, 4), "To Min": .34, "To Max": .68}).outputs[0]
mat = M.done(M.mixs(.34, M.pbr(col, ro, Normal=n, Coat_Weight=.24, Coat_Roughness=.13, Specular_IOR_Level=.5), M.transl(tr, n)))
mesh("epi", np.stack([X, Y, H], -1).reshape(-1, 3), F, mat, attrs={"wall": wall.ravel(), "tint": tint.ravel()})

# --- estoma: dos células oclusivas, poro que baja a la cámara subestomática ---
def stoma(op, nt=220, nr=70):
    th = np.linspace(0, 2 * np.pi, nt, endpoint=False); r = np.linspace(0, 1, nr); T, Q = np.meshgrid(th, r, indexing="ij")
    yp = .50 * np.sin(T); xp = np.sign(np.cos(T)) * op * (1 - (yp / .52) ** 2) ** 1.0 * np.abs(np.cos(T)) ** .25 + .004 * np.cos(T)
    xe, ye = B * (1 + .10 * op) * np.cos(T), A * np.sin(T); k = np.clip((Q - .32) / .68, 0, 1)
    x = xp + (xe - xp) * k; y = yp + (ye - yp) * k
    dome = np.sin(np.pi * np.clip(k * .93 + .07, 0, 1)) ** .62; ends = 1 - .32 * np.abs(np.sin(T)) ** 10
    z = -.06 + (.40 + .10 * op) * dome * ends - .16 * smooth(.9, 1, k); lip = np.exp(-((k - .05) / .05) ** 2) * .05; z = z + lip
    thr = np.clip(1 - Q / .32, 0, 1); x = np.where(Q < .32, xp * (1 + 2.2 * thr ** 1.5) + np.cos(T) * .25 * thr ** 2, x); y = np.where(Q < .32, yp * (1 + .5 * thr), y); z = np.where(Q < .32, -.06 + (.40 + .10 * op) * np.sin(np.pi * .07) ** .62 * ends + .02 - 1.5 * thr, z)
    z = z + .012 * vnoise(np.stack([x * 5, y * 5, z * 5], -1), 3) * (k > 0)
    return np.stack([x, y, z], -1).reshape(-1, 3), grid_faces(nt, nr, wrapx=True), k.ravel(), np.clip(thr, 0, 1).ravel(), T.ravel()
G = Mat("oclusiva"); th_, k_ = G.attr("thr"), G.attr("k")
sp = G.n("ShaderNodeTexVoronoi", {"Scale": 15.0, "Vector": G.n("ShaderNodeTexCoord").outputs["Object"]}); gr = G.ramp(sp.outputs["Distance"], [(.12, (.035, .15, .010)), (.55, (.10, .27, .028)), (.9, (.20, .38, .07))])
c2 = G.mix(G.math("POWER", G.math("SUBTRACT", 1.0, k_), 7.0), gr, (.50, .56, .18)); c2 = G.mix(th_, c2, (.012, .035, .006))
gn = G.bump(G.noise(20, 5, rough=.65), .30, .035); G.done(G.mixs(.36, G.pbr(c2, .4, Normal=gn, Coat_Weight=.2, Coat_Roughness=.18), G.transl(G.mix(th_, (.30, .58, .05), (.05, .15, .02)), gn)))
obs = []
for i, (a, b, t) in enumerate(P):
    op = .03 if i == 0 else rng.uniform(.02, .15)
    if i in (0,) or i % 6 == 1 or i < 7:
        V, Fs, k, th, _ = stoma(op, *((420, 130) if i == 0 else (160, 50))); o = mesh("st", V, Fs, G.m, attrs={"k": k, "thr": th}); me = o.data
        if i == 0:
            o.shape_key_add(name="a"); kb = o.shape_key_add(name="abierto"); kb.data.foreach_set("co", stoma(.215, 420, 130)[0].astype(np.float32).ravel()); hero = kb
        obs.append(me); 
    else: o = inst(obs[1 + i % (len(obs) - 1)], Matrix(), "st")
    ix, iy = [int(np.clip((v + R) / (2 * R) * (NG - 1), 0, NG - 1)) for v in (a + 1.0 * np.cos(t), b)]
    o.matrix_world = Matrix.Translation((a, b, H[ix, iy] * .25 if i else 0)) @ Matrix.Rotation(t, 4, "Z")
    dk = Mat("osc") if i == 0 else dk; 
    if i == 0: dk.done(dk.pbr((.004, .012, .003), .9))
    if i: mesh("tapa", np.array([(-.8, -.9, -1.2), (.8, -.9, -1.2), (.8, .9, -1.2), (-.8, .9, -1.2)]) + [a, b, 0], [(0, 1, 2, 3)], dk.m)

# --- polen, polvo y microgotas ---
def pollen():
    v, f = icos(5); import itertools
    ga = np.pi * (3 - 5 ** .5); n_ = 90; i = np.arange(n_); z = 1 - 2 * (i + .5) / n_; c = np.stack([np.cos(ga * i) * np.sqrt(1 - z * z), np.sin(ga * i) * np.sqrt(1 - z * z), z], 1)
    dm = (v @ c.T).max(1); a = np.arccos(np.clip(dm, -1, 1)); return v * (1 + .20 * np.exp(-(a / .055) ** 2) + .05 * np.exp(-(a / .13) ** 2) + .012 * vnoise(v * 14, 2))[:, None], f
Pm = Mat("polen"); Pm.done(Pm.mixs(.3, Pm.pbr(Pm.ramp(Pm.noise(3), [(.3, (.75, .36, .03)), (.7, (.95, .62, .10))]), .45, Subsurface_Weight=.25, Subsurface_Radius=(.3, .15, .03)), Pm.transl((1, .6, .1))))
pv, pf = pollen(); po = mesh("polen", pv, pf, Pm.m, link=False)
zat = lambda x, y: H[int((x + R) / (2 * R) * (NG - 1)), int((y + R) / (2 * R) * (NG - 1))]
for x, y, r in [(2.35, 1.75, .62), (3.35, 2.6, .55), (-3.1, -2.7, .60), (-5.2, 4.6, .6), (5.4, -5.6, .58), (-1.9, 6.9, .6), (7.7, 3.3, .6), (-8.4, -5.5, .6), (.6, -8.5, .6), (1.5, -7.8, .5)]:
    inst(po.data, Matrix.Translation((x, y, zat(x, y) + r * .9)) @ Quaternion(rng.normal(size=4)).normalized().to_matrix().to_4x4() @ Matrix.Scale(r, 4))
W = Mat("agua"); lp = W.n("ShaderNodeLightPath"); W.done(W.mixs(W.math("MAXIMUM", lp.outputs["Is Shadow Ray"], lp.outputs["Is Diffuse Ray"]), W.n("ShaderNodeBsdfGlass", {"Color": (1, 1, 1), "Roughness": 0, "IOR": 1.38}).outputs[0], W.transp(W.ramp(W.facing(1.0), [(0, (1, 1, 1)), (.5, (.6, .62, .58)), (1, (.1, .12, .1))]))))
dv, df = icos(5); dr = mesh("g", dv * [1, 1, .85], df, W.m, link=False)
for x, y, r in [(-2.9, 1.9, .95), (-4.3, .7, .4), (3.7, -2.6, .7), (4.9, -1.9, .3), (-6.9, 8.2, 2.1), (8.2, 9.5, 1.8), (9.8, -6.6, 1.7), (-9.6, -9.2, 2.2), (-1.2, -4.9, .33), (.9, 4.4, .28)]:
    inst(dr.data, Matrix.Translation((x, y, zat(x, y) + r * .42)) @ Matrix.Scale(r, 4))
Du = Mat("mota"); Du.done(Du.pbr((.8, .72, .5), .8)); du = mesh("m", *icos(1), Du.m, link=False)
for i in range(420):
    x, y = rng.uniform(-R, R, 2)
    if np.hypot(x, y) > 1.1: inst(du.data, Matrix.Translation((x, y, zat(x, y) + .02)) @ Matrix.Diagonal((*rng.uniform(.012, .05, 3), 1)))
# fondo tras el poro
mesh("fondo", [(-6, -6, -4.5), (6, -6, -4.5), (6, 6, -4.5), (-6, 6, -4.5)], [(0, 1, 2, 3)], (lambda m: m.done(m.emit((.02, .06, .008), .8)))(Mat("fo")))

world([(0, (.03, .06, .015)), (.5, (.12, .2, .07)), (.62, (.5, .6, .42)), (1, (1.0, 1.1, 1.15))], .30, (2.0, .5, .68, (1, .96, .8), 3.2))
sun((.75, .42, -.42), 6.0, (1, .85, .62), .03); sun((-.2, -.5, .8), 1.4, (.8, 1, .45), .3); area((-9, 6, 8), (0, 0, 0), 6, 900, (.8, .95, 1))
cam = Cam(50)
def upd(f):
    t = f / FPS; hero.value = float(smooth(1.6, 3.9, t))
    lz = .72 * t + 1.7 * max(t - 3.72, 0) ** 1.6; D = 30 * math.exp(-lz * 1.02); D0 = D
    k = float(smooth(3.6, .3, math.log(max(D, .05)) + .4)); vd = Vector((-.10 + .10 * k, -.52 * (1 - k), .85)).normalized()
    look = Vector((.7 * (1 - k), .5 * (1 - k), .15 - .55 * k)); sh = D * .006
    pos = look + vd * D + Vector((wob(t * 1.2, 1), wob(t * 1.2, 2), wob(t * 1.2, 3))) * sh * 1.5
    cam.set(pos, look + Vector((wob(t * 1.4, 4), wob(t * 1.4, 5), 0)) * sh, (Vector((0, 0, .3)) - pos).length if D > 1.6 else D * .9, .024 * D + .002, roll=.10 * (1 - k) + .02 * wob(t, 6), up=(0, 1, 0))
if __name__ == "__main__": run("e2", upd, 110)
