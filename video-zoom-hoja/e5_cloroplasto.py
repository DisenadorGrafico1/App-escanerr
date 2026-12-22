"""Toma 5: estroma del cloroplasto; torres de tilacoides (grana) unidas por lamelas, almidón y plastoglóbulos."""
from base import *
rng = np.random.default_rng(31); s = reset(); s.cycles.transparent_max_bounces = 20
G = Mat("tilacoide"); oc = G.n("ShaderNodeTexCoord").outputs["Object"]
nz = G.noise(1.1, 3); gc = G.ramp(nz, [(.3, (.022, .17, .030)), (.5, (.075, .33, .035)), (.74, (.30, .52, .05))]); f = G.facing(2.2)
vo = G.n("ShaderNodeTexVoronoi", {"Scale": 15.0, "Vector": oc}); pr = G.ramp(vo.outputs["Distance"], [(0, (1, 1, 1)), (.45, (.45, .45, .45)), (.8, (0, 0, 0))])
nrm = G.bump(pr, .55, .035); nrm = G.bump(G.noise(60, 2, rough=.7), .25, .008, nrm)
gc = G.mix(G.math("MULTIPLY", f, .8), G.mix(.22, gc, pr, "MULTIPLY"), (.42, .62, .16))
gm = G.done(G.mixs(.46, G.pbr(gc, .34, Normal=nrm, Coat_Weight=.3, Coat_Roughness=.12), G.transl((.48, .78, .08), nrm)))
def disc(r, h, n=64, seed=0):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); pr_ = [(.001, -h / 2)] + [(r * q, -h / 2) for q in (.3, .6, .82)] + [(r + h / 2 * (np.cos(p) - .4), h / 2 * np.sin(p)) for p in np.linspace(-np.pi / 2 * .9, np.pi / 2 * .9, 9)] + [(r * q, h / 2) for q in (.82, .6, .3)] + [(.001, h / 2)]
    V = np.array([(p * np.cos(t), p * np.sin(t), z) for p, z in pr_ for t in a]); w = 1 + .05 * vnoise(np.stack([np.cos(a) * 1.4 + seed, np.sin(a) * 1.4, 0 * a], -1), seed); V[:, :2] *= np.tile(w, len(pr_))[:, None]
    V[:, 2] += .012 * vnoise(np.c_[V[:, :2] * 1.5, np.full(len(V), seed * 3.3)], 5); return V, grid_faces(len(pr_), n, wrapy=True)
def stack(m, seed, hi=False):
    r = np.random.default_rng(seed); return join([(V + [r.normal(0, .035), r.normal(0, .035), (k - (m - 1) / 2) * .185], F) for k in range(m) for V, F in [disc(r.uniform(.94, 1.05), .135, 160 if hi else 56, seed * 20 + k)]])
lib = [(m, mesh("gr", *stack(m, j), gm, link=False).data) for j, m in enumerate([6, 8, 10, 12, 15, 18])]
T = Vector((0, 12.5, 0)); hq = Matrix.Rotation(math.radians(30), 3, "X") @ Matrix.Rotation(math.radians(13), 3, "Y")
hero = mesh("hero", *stack(13, 77, True), gm); hero.matrix_world = Matrix.Translation(T - (hq @ Vector((0, 0, 1))) * .0) @ hq.to_4x4()
top = T + hq @ Vector((.1, -.25, 6 * .185 + .0675)); nt = (hq @ Vector((0, 0, 1))).normalized()
C = [(T, 1.5)]; Rm = []; tries = 0
while len(C) < 95 and tries < 40000:
    tries += 1; p = Vector((rng.uniform(-10, 10), rng.uniform(1.5, 27), rng.uniform(-13, 13))); m, d = lib[rng.integers(6)]; rad = max(1.15, m * .185 / 2 + .1)
    if p.y < T.y + 1.5 and np.hypot(p.x, p.z) < 1.35 + rad * .45: continue
    if any((p - q).length < (rad + r) * .92 for q, r in C): continue
    q = hq @ Matrix.Rotation(rng.normal(0, .3), 3, "X") @ Matrix.Rotation(rng.normal(0, .3), 3, "Y"); inst(d, Matrix.Translation(p) @ q.to_4x4()); C.append((p, rad)); Rm.append((p, q, m))
# lamelas del estroma: cintas onduladas entre torres
L = []; 
for i in range(len(Rm)):
    p, q, m = Rm[i]; near = sorted(range(len(Rm)), key=lambda j: (Rm[j][0] - p).length)[1:4]
    for j in near:
        if j < i and rng.random() < .5: continue
        p2, q2, m2 = Rm[j]
        for _ in range(2):
            a = p + q @ Vector((0, 0, (rng.integers(m) - m / 2) * .185)); b = p2 + q2 @ Vector((0, 0, (rng.integers(m2) - m2 / 2) * .185)); tt = np.linspace(0, 1, 40); st = tt * tt * (3 - 2 * tt); P = np.array(a) + (np.array(b) - np.array(a)) * st[:, None]
            u = np.array(b - a); nn = np.array(q @ Vector((0, 0, 1))); w = np.cross(u, nn); w /= np.linalg.norm(w) + 1e-6; ww = .42 + .5 * (2 * np.abs(tt - .5)) ** 2; ss = np.linspace(-1, 1, 9)
            V = P[:, None] + w * (ww[:, None] * ss)[..., None]; V = V + nn * (.05 * vnoise(V * 1.6, i))[..., None]
            for off in (-.03, .03): L.append(((V + nn * off).reshape(-1, 3), grid_faces(40, 9)))
mesh("lamelas", *join(L), gm)
# almidón, plastoglóbulos, ribosomas, ADN
A = Mat("almidon"); A.done(A.mixs(.3, A.pbr(A.ramp(A.noise(1.5, 4), [(.3, (.62, .60, .46)), (.7, (.86, .85, .74))]), .38, Normal=A.bump(A.noise(5, 5), .25, .06), Subsurface_Weight=.2, Coat_Weight=.2), A.transl((.9, .9, .7)))); av, af = icos(5)
for p, sc in [((-3.6, 9.5, 3.6), 1.5), ((4.6, 17, -4.8), 2.1), ((-6, 19, -6), 2.2), ((3.4, 6.0, 5.2), 1.1)]: mesh("al", av * [1.25, .9, 1] * (1 + .10 * vnoise(av * 1.3 + sc * 3, 2))[:, None] * sc + p, af, A.m)
O = Mat("plasto"); O.done(O.mixs(.35, O.pbr((.95, .50, .06), .2, Coat_Weight=.5, Subsurface_Weight=.2), O.transl((1, .6, .1)))); om = mesh("o", *icos(4), O.m, link=False).data
R_ = Mat("ribo"); R_.done(R_.pbr((.55, .66, .30), .45)); rm = mesh("r", *icos(2), R_.m, link=False).data; mv = []
def free(p, r): return np.hypot(p.x, p.z) > r or p.y > T.y + 3
for i in range(60):
    p = Vector((rng.uniform(-7, 7), rng.uniform(1, 20), rng.uniform(-9, 9)))
    if free(p, .6): mv.append((inst(om, Matrix()), p, rng.uniform(.07, .24), .5))
for i in range(1500):
    p = Vector((rng.uniform(-6, 6), rng.uniform(0, 16), rng.uniform(-9, 9))); mv.append((inst(rm, Matrix()), p, rng.uniform(.016, .042) * (1 if free(p, .4) else .5), 1.0))
D = Mat("adn"); D.done(D.mixs(.4, D.pbr((.55, .75, .72), .35), D.transl((.7, .95, .9)))); parts = []
for i in range(9):
    c = np.array([rng.uniform(-5, 5), rng.uniform(5, 16), rng.uniform(-8, 8)]); tt = np.linspace(0, 2 * np.pi, 260); P = c + 1.9 * np.stack([fbm(np.stack([1.1 * np.cos(tt) + i * 5, 1.1 * np.sin(tt), 0 * tt + 3 * m], -1), 3, i + m) for m in range(3)], 1)
    if np.min(np.hypot(P[:, 0], P[:, 2])) > .7: parts.append(tube(P, .024, 6))
if parts: mesh("adn", *join(parts), D.m)
E1 = Mat("fondo"); E1.done(E1.emit(E1.ramp(E1.noise(.10, 3), [(.32, (.006, .030, .012)), (.52, (.035, .13, .03)), (.74, (.46, .60, .12))]), .8)); mesh("telon", [(-50, 36, -60), (50, 36, -60), (50, 36, 60), (-50, 36, 60)], [(0, 1, 2, 3)], E1.m).visible_shadow = False
world([(0, (.01, .04, .03)), (.5, (.05, .11, .05)), (1, (.46, .58, .36))], .5)
sun((-.50, .62, -.60), 5.2, (1, .92, .72), .06); area((6, 25, 10), (0, 11, 0), 8, 5200, (1, .95, .55)); area((-9, 3, -5), (0, 12, 0), 6, 2400, (.45, .9, 1))
cam = Cam(36)
def upd(f):
    t = f / FPS; lz = .40 * t + .07 * t * t + 1.35 * max(t - 2.85, 0) ** 1.5; D = 13.2 * math.exp(-lz); k = float(smooth(11, 2.6, D))
    for o, p, r, sp in mv: o.matrix_world = Matrix.Translation(p + Vector((wob(t * .35 + p.x * 3, 1), wob(t * .35 + p.y * 3, 2), wob(t * .35 + p.z * 3, 3))) * .5 * sp) @ Matrix.Scale(r, 4)
    vd = (Vector((.10 * math.sin(.5 * t + .5), -1, .10 * math.cos(.5 * t))) * (1 - k * .97) + nt * k * .97).normalized(); pos = top + vd * D + Vector((wob(t, 1), 0, wob(t, 2))) * .012 * D
    cam.set(pos, top + Vector((wob(t * .8, 3), 0, wob(t * .8, 4))) * .02 * D, max(D - (1 - k) * 2.6 * math.exp(-t * .5), .08), .013 * D + .012, roll=.14 * math.sin(t * .5 + .4) + .02 * wob(t, 5))
if __name__ == "__main__": run("e5", upd, 92, mist=(3, 24))
