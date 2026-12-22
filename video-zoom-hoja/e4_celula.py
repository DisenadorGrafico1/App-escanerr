"""Toma 4: citoplasma; cloroplastos, núcleo, mitocondrias, retículo y vesículas en movimiento. Entra en un cloroplasto."""
from base import *
rng = np.random.default_rng(12); s = reset(); s.cycles.transparent_max_bounces = 24
def lens(sub=5, seed=0, sx=1.0, sy=.74, sz=.42):
    v, f = icos(sub); return v * [sx, sy, sz] * (1 + .07 * vnoise(v * 1.4 + seed * 5, seed))[:, None], f
env = membrane("envoltura", (.80, .96, .62), (.32, .66, .09), .14, .72, 2.0, .13, bump=(3.2, .3, .05))
envH = membrane("envolturaH", (.84, .97, .68), (.34, .68, .10), .10, .70, 2.2, .10, bump=(3.6, .25, .035))
G = Mat("grana"); gc = G.ramp(G.noise(3.5, 2), [(.3, (.010, .085, .016)), (.5, (.035, .20, .020)), (.72, (.16, .36, .03))]); G.done(G.adds(G.mixs(.45, G.pbr(gc, .40, Normal=G.bump(G.noise(38, 3, rough=.7), .4, .008), Coat_Weight=.25, Coat_Roughness=.15), G.transl((.46, .76, .09))), G.emit((.04, .14, .010), .06)))
def disc(r, h, n=26):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False); prof = [(0.001, -h / 2), (r * .8, -h / 2), (r * .97, -h * .32), (r, 0), (r * .97, h * .32), (r * .8, h / 2), (.001, h / 2)]
    V = np.array([(p * np.cos(t), p * np.sin(t), z) for p, z in prof for t in a]); return V, grid_faces(len(prof), n, wrapy=True)
def grana(seed, n=40):
    r = np.random.default_rng(seed); parts, c = [], []
    for _ in range(4000):
        if len(c) >= n: break
        x, y = r.uniform(-.86, .86), r.uniform(-.62, .62); z = r.uniform(-.2, .2); R = r.uniform(.085, .13); m = r.integers(5, 10)
        if (x / .90) ** 2 + (y / .64) ** 2 + (z / .34) ** 2 > .86 or any(np.hypot(x - a, y - b) < .19 and abs(z - d) < .20 for a, b, d in c): continue
        c.append((x, y, z)); tx, ty = r.normal(0, .12, 2)
        for k in range(m):
            V, F = disc(R * r.uniform(.93, 1.05), .017); dz = (k - m / 2) * .0225; V = V + [r.normal(0, .004), r.normal(0, .004), dz]; V[:, 2] += V[:, 0] * tx + V[:, 1] * ty; parts.append((V + [x, y, z], F))
    # lamelas del estroma
    for i in range(len(c)):
        for j in range(i):
            a, b = np.array(c[i]), np.array(c[j]); L = np.linalg.norm(a - b)
            if L < .36 and r.random() < .7:
                n_ = np.array([-(b - a)[1], (b - a)[0], 0]) / (np.hypot(*(b - a)[:2]) + 1e-6); tt = np.linspace(0, 1, 9); ww = .035 + .03 * np.abs(tt - .5)
                P = a + (b - a) * tt[:, None]; P[:, 2] += .012 * np.sin(tt * 6.28); V = np.stack([P - n_ * ww[:, None], P + n_ * ww[:, None]], 1).reshape(-1, 3); parts.append((V, grid_faces(9, 2)))
    return join(parts)
libS = [mesh("s", *lens(5, k), env, link=False).data for k in range(4)]; libG = [mesh("g", *grana(k), G.m, link=False).data for k in range(4)]
movers = []
def obj(datas, p, q, sc, sp=1.0):
    M4 = q.to_matrix().to_4x4(); os_ = [inst(d, Matrix.Translation(p) @ M4 @ Matrix.Scale(sc, 4)) for d in datas]; movers.append((os_, Vector(p), q, sc, sp, rng.uniform(0, 99), Vector(rng.normal(size=3)).normalized())); return os_
rq = lambda: Quaternion(rng.normal(size=4)).normalized()
T = Vector((.0, 14.0, .0)); hq = Matrix.Rotation(math.radians(62), 3, "X").to_quaternion() @ Quaternion((0, 0, 1), .5)
hs = libS[1].copy(); hs.materials[0] = envH; hero = obj([hs, mesh("gH", *grana(11, 46), G.m, link=False).data], T, hq, 1.75, 0)
occ = [(T, 2.3)]; Nc = Vector((4.6, 16.5, 5.2)); occ.append((Nc, 4.4))
def place(rad, x, y, z, clear=0.0, n=4000):
    for _ in range(n):
        p = Vector((rng.uniform(*x), rng.uniform(*y), rng.uniform(*z))); ax = Vector((0, p.y, 0))
        if (p - ax).length < rad + clear and p.y < T.y + 1: continue
        if all((p - q).length > rad + r for q, r in occ): occ.append((p, rad)); return p
for i in range(34):
    sc = rng.uniform(1.15, 1.7); p = place(sc * .95, (-8, 8), (3.0, 23), (-12, 12), .55)
    if p: k = rng.integers(4); obj([libS[k], libG[rng.integers(4)]], p, rq(), sc)
# núcleo con poros, nucléolo y cromatina
nv, nf = icos(6); ga = np.pi * (3 - 5 ** .5); i_ = np.arange(420); z_ = 1 - 2 * (i_ + .5) / 420; pc = np.stack([np.cos(ga * i_) * np.sqrt(1 - z_ ** 2), np.sin(ga * i_) * np.sqrt(1 - z_ ** 2), z_], 1)
from scipy.spatial import cKDTree
dp = cKDTree(pc).query(nv)[0]; rr = 1 + .03 * vnoise(nv * 1.6, 3) + .022 * np.exp(-((dp - .036) / .014) ** 2) - .035 * np.exp(-(dp / .022) ** 2)
NM = Mat("nucleo"); f = NM.facing(1.4); ncol = NM.mix(f, (.30, .16, .42), (.78, .55, .80)); NM.done(NM.mixs(NM.math("ADD", .42, NM.math("MULTIPLY", f, .5)), NM.transp((.80, .70, .92)), NM.mixs(.4, NM.pbr(ncol, .35, Coat_Weight=.3, Coat_Roughness=.15), NM.transl((.80, .50, .85)))))
nu = mesh("n", nv * rr[:, None], nf, NM.m, link=False).data
ncl = Mat("nucleolo"); ncl.done(ncl.pbr((.45, .10, .32), .5, Subsurface_Weight=.2)); no, nof = icos(4)
chro = []
for k in range(26):
    a = np.cumsum(fbm(np.stack([np.linspace(0, 5, 70) + k * 9, np.full(70, k * 1.7), np.zeros(70)], -1), 2, k)[:, None] * [1, 0, 0] + np.stack([fbm(np.stack([np.linspace(0, 5, 70) + k * 9, np.full(70, k * 1.7), np.full(70, 3. + m)], -1), 2, k + m) for m in range(3)], 1), 0) * .06
    a = a - a.mean(0); a = a + rng.normal(0, .33, 3); a = a / np.maximum(1, np.linalg.norm(a, axis=1) / .82)[:, None]; chro.append(tube(a, .022, 7))
obj([nu, mesh("no", no * .28 * (1 + .1 * vnoise(no * 2, 1))[:, None] + [-.25, -.3, .1], nof, ncl.m, link=False).data, mesh("cr", *join(chro), ncl.m, link=False).data], Nc, rq(), 3.6, .25)
# mitocondrias con crestas
mO = membrane("mito", (.97, .82, .66), (.90, .40, .16), .18, .8, 1.8, .15, bump=(4, .3, .04)); mI = Mat("crestas"); mI.done(mI.adds(mI.mixs(.4, mI.pbr((.80, .26, .08), .4, Coat_Weight=.2), mI.transl((1, .42, .12))), mI.emit((.5, .12, .02), .08)))
def mito(seed):
    tt = np.linspace(-1, 1, 60); P = np.stack([tt * 1.5, .32 * np.sin(tt * 1.9 + seed), .15 * np.cos(tt * 2.4 + seed)], 1); R_ = .46 * np.clip(1 - np.abs(tt) ** 5, 0, 1) ** .5 * (1 + .06 * np.sin(tt * 6 + seed)) + .003
    out = tube(P, R_, 36); parts = []
    for k in range(3, 57, 3):
        V, F = disc(R_[k] * .86, .05, 24); V = V + .07 * np.stack([0 * V[:, 0], 0 * V[:, 0], np.sin(V[:, 0] * 7 + k)], 1); d = P[k + 1] - P[k - 1]; q = np.array(Vector(d).to_track_quat("Z", "Y").to_matrix()); V[:, 0] += R_[k] * .16 * (1 if (k // 3) % 2 else -1); parts.append((V @ q.T + P[k], F))
    return out, join(parts)
mm = [(mesh("mo", *a, mO, link=False).data, mesh("mi", *b, mI.m, link=False).data) for a, b in (mito(0), mito(2), mito(4))]
for i in range(15):
    p = place(.95, (-6, 6), (2.0, 19), (-9, 9), .35)
    if p: obj(mm[i % 3], p, rq(), rng.uniform(.5, .72))
# retículo endoplasmático: láminas onduladas junto al núcleo, con ribosomas
ER = membrane("RE", (.90, .93, .74), (.72, .70, .38), .22, .8, 1.8, .2, bump=(5, .3, .05)); Rb = Mat("rib"); Rb.done(Rb.pbr((.62, .50, .22), .5)); rb = []
for k in range(5):
    a = np.linspace(-.95, .95, 150); b = np.linspace(-.8, .8, 100); A_, B_ = np.meshgrid(a, b, indexing="ij"); rad = 4.05 + k * .36 + .10 * vnoise(np.stack([A_ * 4, B_ * 4, 0 * A_ + k], -1), k)
    d = np.stack([np.sin(A_) * np.cos(B_), -np.cos(A_) * np.cos(B_), np.sin(B_)], -1); q = Matrix.Rotation(-.9, 3, "Z") @ Matrix.Rotation(-.55, 3, "X"); V = (d * rad[..., None]).reshape(-1, 3) @ np.array(q).T + np.array(Nc)
    F = grid_faces(150, 100); hole = vnoise(np.stack([A_ * 3, B_ * 3, 0 * A_ + 7 + k], -1), 9).ravel() > .36; F = F[~hole[F].any(1)]; mesh("er", V, F, ER); sel = rng.choice(np.unique(F), 700); rb.append(V[sel])
sv, sf = icos(1); mesh("ribs", *join([(sv * .035 + p, sf) for p in np.concatenate(rb)]), Rb.m)
# vesículas, gránulos y citoesqueleto
ve = membrane("ves", (.88, .96, .80), (.62, .78, .38), .08, .75, 2.2, .06); vm = mesh("v", *icos(4), ve, link=False).data
for i in range(70):
    p = Vector((rng.uniform(-6, 6), rng.uniform(1, 20), rng.uniform(-10, 10)))
    if (p - Vector((0, p.y, 0))).length > .6: obj([vm], p, rq(), float(np.clip(rng.lognormal(-1.8, .55), .06, .5)), 1.6)
gm = Mat("gran"); gm.done(gm.adds(gm.pbr((.75, .80, .42), .4), gm.emit((.4, .5, .12), .25))); gd = mesh("gr", *icos(1), gm.m, link=False).data
for i in range(600): obj([gd], Vector((rng.uniform(-6, 6), rng.uniform(-.5, 17), rng.uniform(-9, 9))), Quaternion(), rng.uniform(.012, .04), 2.2)
fi = Mat("fil"); fi.done(fi.mixs(.45, fi.pbr((.65, .75, .42), .4), fi.transl((.7, .9, .4)))); parts = []
for i in range(60):
    a = np.array([rng.uniform(-9, 9), rng.uniform(4, 24), rng.uniform(-13, 13)]); d = rng.normal(size=3) * [1, .6, 1.2]; d /= np.linalg.norm(d); tt = np.linspace(-9, 9, 60); P = a + d * tt[:, None] + .5 * np.stack([vnoise(np.stack([tt * .22 + i * 3, 0 * tt + m, 0 * tt], -1), i) for m in range(3)], 1)
    if np.min(np.hypot(P[:, 0], P[:, 2]) + 9 * (P[:, 1] > T.y + 2)) > 1.0: parts.append(tube(P, .022, 6))
mesh("cito", *join(parts), fi.m)
E1 = Mat("fondo"); E1.done(E1.emit(E1.ramp(E1.noise(.11, 3), [(.3, (.012, .05, .010)), (.5, (.06, .17, .03)), (.72, (.42, .60, .14))]), .9)); mesh("telon", [(-50, 34, -60), (50, 34, -60), (50, 34, 60), (-50, 34, 60)], [(0, 1, 2, 3)], E1.m).visible_shadow = False
for m_ in (G.m, mI.m, gm.m): m_.cycles.emission_sampling = "NONE"
world([(0, (.02, .06, .03)), (.5, (.07, .15, .06)), (1, (.50, .62, .36))], .6)
sun((-.6, .62, -.5), 3.4, (1, .93, .74), .10); area((-5, 27, 11), (0, 12, 0), 8, 5200, (1, .96, .66)); area((9, 2, -4), (0, 13, 0), 5, 900, (.45, .85, 1))
cam = Cam(36)
def upd(f):
    t = f / FPS
    lz = .34 * t + .06 * t * t + 1.3 * max(t - 3.2, 0) ** 1.5; D = 14.6 * math.exp(-lz); k = float(smooth(15, 3, D))
    for os_, p, q, sc, sp, ph, ax in movers:
        dr = Vector((wob(t * .22 + ph, 1), wob(t * .22 + ph, 2), wob(t * .22 + ph, 3))) * .55 * sp + Vector((.10, 0, .16)) * sp * t * (1 if ph > 30 else -.6)
        M4 = Matrix.Translation(p + dr) @ (Quaternion(ax, .16 * t * min(sp, 1) + (.06 * math.sin(t * .8) if sp == 0 else 0)) @ q).to_matrix().to_4x4() @ Matrix.Scale(sc, 4)
        for o in os_: o.matrix_world = M4
    pos = T + Vector((.09 * D * math.sin(.55 * t + .3), -D, .10 * D * math.cos(.45 * t))) + Vector((wob(t, 1), 0, wob(t, 2))) * .012 * D
    fo = D - (1 - k) * 3.2 * math.exp(-t * .5) - .55 * k * min(D / 3, 1)
    cam.set(pos, T + Vector((wob(t * .8, 3), 0, wob(t * .8, 4))) * .025 * D, max(fo, .15), .012 * D + .022, roll=-.12 * math.sin(t * .45) + .02 * wob(t, 5))
if __name__ == "__main__": run("e4", upd, 100, mist=(3, 26))
