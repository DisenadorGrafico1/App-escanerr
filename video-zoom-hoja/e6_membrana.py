"""Toma 6: membrana del tilacoide; bicapa lipídica viva, fotosistemas, ATP sintasa girando. Se acerca a un complejo captador de luz."""
from base import *
from scipy.spatial import cKDTree
rng = np.random.default_rng(44); s = reset()
# ---------- membrana: cabezas + colas; ola lenta y agitación térmica por vértice ----------
X0, X1, Y0, Y1 = -26, 26, -9, 46; sp = 1.0
gx = np.arange(X0, X1, sp); gy = np.arange(Y0, Y1, sp * .866); HX, HY = np.meshgrid(gx, gy); HX = HX + (np.arange(len(gy)) % 2)[:, None] * .5; base = np.stack([HX.ravel(), HY.ravel()], 1); base = base + rng.normal(0, .10, base.shape)
prot = [(0, 9.5, 2.5, "lhc", 0), (-6.4, 14.5, 4.0, "ps", 1), (7.8, 17.5, 4.0, "ps", 2), (-11.5, 25, 4.0, "ps", 3), (4.2, 28, 2.5, "lhc", 1), (13.5, 9.5, 2.5, "lhc", 2), (-5.4, 4.4, 1.7, "atp", 0), (12.5, 27, 1.7, "atp", 1), (-13.5, 13, 2.5, "lhc", 0), (-1.6, 20.5, 2.5, "lhc", 2), (-3, 35, 4, "ps", 1), (17, 20, 2.5, "lhc", 1), (6.6, 3.6, 2.3, "lhc", 2), (-18, 33, 4, "ps", 2), (11, 38, 4, "ps", 3), (-16, 5, 4, "ps", 1), (19, 32, 1.7, "atp", 1)]
for x, y, r, _, _ in prot: base = base[np.hypot(base[:, 0] - x, base[:, 1] - y) > r + .30]
def wave(x, y, t): return .55 * np.sin(x * .17 + t * .9) + .45 * np.sin(y * .21 - t * .7 + x * .06) + .16 * np.sin(x * .5 + y * .4 + t * 1.6)
sv, sf = icos(2); nL = len(base)
hv = [(base, 2.15, .47), (base + rng.normal(0, .2, base.shape), -2.15, .47)]
HB = np.concatenate([np.c_[b, np.full(nL, z)] for b, z, _ in hv]); 
Hd = Mat("cabezas"); rc = Hd.attr("rnd"); hc = Hd.ramp(rc, [(0, (.52, .60, .16)), (.45, (.72, .70, .26)), (.8, (.42, .62, .22)), (1, (.86, .62, .24))])
Hd.done(Hd.mixs(.30, Hd.pbr(hc, .36, Normal=Hd.bump(Hd.noise(3.2, 3), .5, .08), Coat_Weight=.25, Coat_Roughness=.15, Subsurface_Weight=.0), Hd.transl((.80, .85, .28))))
# las cabezas cercanas a la cámara llevan más polígonos
rh = rng.random(len(HB)); cerca = (HB[:, 2] > 0) & (HB[:, 1] < 15) & (np.abs(HB[:, 0]) < 9); grupos = []
for sel, sub in ((~cerca, 2), (cerca, 4)):
    v_, f_ = icos(sub); ii = np.flatnonzero(sel); V_ = (HB[ii][:, None] + v_[None] * .50 * (1 + (.10 if sub == 2 else .03) * vnoise(v_ * 1.7, 1))[None, :, None]).reshape(-1, 3).astype(np.float32)
    F_ = (f_[None] + (np.arange(len(ii)) * len(v_))[:, None, None]).reshape(-1, 3); grupos.append((mesh("cabezas", V_, F_, Hd.m, attrs={"rnd": np.repeat(rh[ii], len(v_))}), V_, ii, len(v_)))
near = base[(base[:, 1] < 6) | (cKDTree([[p[0], p[1]] for p in prot]).query(base)[0] < 5.2)]
parts = []
for x, y in near:
    for sg in (1, -1):
        for o in (-.17, .17):
            z = np.linspace(1.85, .15, 7) * sg; P = np.stack([x + o + .10 * np.sin(z * 4 + x * 3), y + .10 * np.cos(z * 3.7 + y * 2), z], 1); parts.append(tube(P, .115, 6))
Tl = Mat("colas"); Tl.done(Tl.mixs(.35, Tl.pbr((.80, .62, .22), .35), Tl.transl((1, .8, .3)))); Vt, Ft = join(parts); Vt = Vt.astype(np.float32); tails = mesh("colas", Vt, Ft, Tl.m)
# ---------- proteínas: superficies moleculares hechas de miles de átomos ----------
def blob(cs, rs, natoms, seed, ra=(.24, .36)):
    """átomos sobre la superficie de una unión de esferas"""
    r = np.random.default_rng(seed); cs, rs = np.array(cs, float), np.array(rs, float); P = []; w = rs ** 2 / (rs ** 2).sum()
    k = r.choice(len(cs), natoms * 3, p=w); d = r.normal(size=(natoms * 3, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); p = cs[k] + d * rs[k][:, None] * (1 + .16 * vnoise(d * 2.2 + k[:, None] * 3., seed))[:, None]
    ins = ((np.linalg.norm(p[:, None] - cs[None], axis=2) < rs[None] * .84).any(1)); p = p[~ins][:natoms]; sub = k[~ins][:natoms]; return p, r.uniform(*ra, len(p)), sub
av, af = icos(2); av1, af1 = icos(3)
def atoms(P, R_, col, hi=False):
    v, f = (av1, af1) if hi else (av, af); return (P[:, None] + v[None] * R_[:, None, None]).reshape(-1, 3), (f[None] + (np.arange(len(P)) * len(v))[:, None, None]).reshape(-1, 3), np.repeat(col, len(v), 0)
Pm = Mat("proteina"); c = Pm.attr("col", "Color"); Pm.done(Pm.mixs(.22, Pm.pbr(c, .42, Coat_Weight=.18, Coat_Roughness=.2), Pm.transl(c)))
pal = {"ps": [(.05, .26, .13), (.09, .38, .16), (.04, .20, .16), (.22, .44, .10), (.08, .30, .26)], "lhc": [(.07, .36, .07), (.16, .48, .06), (.05, .28, .11)], "atp": [(.78, .30, .10), (.90, .52, .16), (.60, .16, .14)]}
def make(kind, seed):
    r = np.random.default_rng(seed + 100)
    if kind == "ps": cs = [(r.uniform(-2.6, 2.6), r.uniform(-1.9, 1.9), r.uniform(-2, 2.6)) for _ in range(20)] + [(r.uniform(-1.6, 1.6), r.uniform(-1.2, 1.2), r.uniform(3, 4.6)) for _ in range(7)]; rs = r.uniform(1.1, 1.6, 27); n = 3600
    else:
        cs = [(1.25 * math.cos(a) + r.normal(0, .15), 1.25 * math.sin(a) + r.normal(0, .15), z) for a in np.arange(3) * 2.094 for z in (-2.2, -1, .2, 1.4, 2.5)]; rs = r.uniform(.95, 1.22, 15); n = 2600
    P, R_, sub = blob(cs, rs, n, seed); g = (np.array(cs)[sub][:, 0] > 0).astype(int) if kind == "ps" else sub // 5
    pc = np.array(pal[kind]); col = pc[(g * 2 + (sub % 2 if kind == "ps" else 0)) % len(pc)] * r.uniform(.72, 1.25, (len(P), 1)); return P, R_, col
lib = {(k, j): mesh("p", *(lambda a: a[:2])(A_ := atoms(*make(k, j))), Pm.m, attrs={"col": A_[2]}, link=False).data for k, j in {(p[3], p[4]) for p in prot if p[3] != "atp"}}
a_ = atoms(*make("lhc", 0), hi=True); heroD = mesh("hero", a_[0], a_[1], Pm.m, attrs={"col": a_[2]}, link=False).data
def atp():
    r = np.random.default_rng(5); ro, st = [], []
    cs = [(1.25 * math.cos(a), 1.25 * math.sin(a), z) for a in np.arange(12) * 2 * np.pi / 12 for z in (-1.7, -.5, .7, 1.8)]; P, R_, sub = blob(cs, [.55] * 48, 1300, 3); col = np.array(pal["atp"])[2 * ((sub // 4) % 2)] * r.uniform(.75, 1.25, (len(P), 1)); ro.append(atoms(P, R_, col))
    P, R_, _ = blob([(.12 * math.sin(z * 2), .12 * math.cos(z * 2), z) for z in np.arange(2.2, 7.5, .45)], [.5] * 12, 420, 4); ro.append(atoms(P, R_, np.array([(.95, .78, .30)]) * r.uniform(.8, 1.2, (len(P), 1))))
    cs = [(1.65 * math.cos(a), 1.65 * math.sin(a), z) for a in np.arange(6) * np.pi / 3 for z in (6.2, 7.5, 8.6)]; P, R_, sub = blob(cs, [1.12] * 18, 2900, 6); col = np.array([(.92, .50, .14), (.70, .20, .16)])[(sub // 3) % 2] * r.uniform(.75, 1.2, (len(P), 1)); st.append(atoms(P, R_, col))
    P, R_, _ = blob([(2.35 + .5 * math.sin((z + 2) * .3), 0, z) for z in np.arange(-1.8, 7.6, .6)], [.42] * 16, 520, 8); st.append(atoms(P, R_, np.array([(.55, .30, .50)]) * r.uniform(.8, 1.2, (len(P), 1))))
    out = []
    for g in (ro, st): o = 0; F = []; [F.append(q[1] + sum(len(z[0]) for z in g[:i])) for i, q in enumerate(g)]; out.append(mesh("atp", np.concatenate([q[0] for q in g]), np.concatenate(F), Pm.m, attrs={"col": np.concatenate([q[2] for q in g])}, link=False).data)
    return out
ar, as_ = atp(); PO = []
for i, (x, y, r_, k, j) in enumerate(prot):
    rot = rng.uniform(0, 6.28)
    if k == "atp": PO.append((x, y, rot, [(inst(ar, Matrix()), 2.6), (inst(as_, Matrix()), 0)]))
    else: PO.append((x, y, rot, [(inst(heroD if i == 0 else lib[(k, j)], Matrix()), 0)]))
# moléculas sueltas (agua, iones, ATP)
wm = Mat("agua"); wm.done(wm.mixs(.4, wm.pbr((.45, .72, .85), .2, Coat_Weight=.4), wm.transl((.6, .9, 1)))); w3 = join([(av * .17, af), (av * .11 + [.15, .10, 0], af), (av * .11 + [-.15, .10, 0], af)]); wd = mesh("w", *w3, wm.m, link=False).data
im = Mat("ion"); im.done(im.adds(im.pbr((1, .75, .25), .3, Coat_Weight=.4), im.emit((1, .6, .15), .35))); idt = mesh("i", *icos(2), im.m, link=False).data; mv = []
for i in range(520):
    p = Vector((rng.uniform(-15, 15), rng.uniform(-6, 34), 3.4 + rng.gamma(2, 2.6))); mv.append((inst(wd if i % 6 else idt, Matrix()), p, 1.0 if i % 6 else .2, Quaternion(rng.normal(size=4)).normalized()))
im.m.cycles.emission_sampling = "NONE"
world([(0, (.01, .03, .02)), (.47, (.02, .07, .04)), (.56, (.10, .24, .09)), (1, (.55, .70, .42))], .55, (2.2, .5, .7, (.8, 1, .4), .8))
sun((.70, .25, -.55), 4.6, (1, .88, .64), .05); sun((-.3, -.8, -.30), 2.2, (.62, 1, .55), .15); area((-10, -6, 10), (0, 10, 0), 6, 900, (.6, .9, 1))
cam = Cam(36); T = np.array([prot[0][0] + .55, prot[0][1] - 1.35, 3.1])
ph = rng.uniform(0, 50, (len(HB), 1))
def upd(f):
    t = f / FPS
    j = np.stack([np.sin(t * (3.1 + ph[:, 0] % 1.7) + ph[:, 0]), np.cos(t * (2.7 + ph[:, 0] % 2.1) + 2 * ph[:, 0]), np.sin(t * 2.2 + 3 * ph[:, 0])], 1) * [.09, .09, .12]
    j[:, 2] += wave(HB[:, 0], HB[:, 1], t)
    for o, V_, ii, m in grupos: o.data.vertices.foreach_set("co", (V_ + np.repeat(j[ii], m, 0).astype(np.float32)).ravel()); o.data.update()
    V = Vt.copy(); V[:, 2] += wave(V[:, 0], V[:, 1], t).astype(np.float32); tails.data.vertices.foreach_set("co", V.ravel()); tails.data.update()
    for x, y, rot, os_ in PO:
        z = float(wave(x, y, t)); e = .5; nx = -(wave(x + e, y, t) - z) / e; ny = -(wave(x, y + e, t) - z) / e; q = Vector((nx, ny, 1)).to_track_quat("Z", "Y").to_matrix()
        for o, w in os_: o.matrix_world = Matrix.Translation((x, y, z)) @ (q @ Matrix.Rotation(rot + w * t + .05 * math.sin(t + x), 3, "Z")).to_4x4()
    for o, p, r, q in mv: o.matrix_world = Matrix.Translation(p + Vector((wob(t * .9 + p.x * 3, 1), wob(t * .9 + p.y * 3, 2), wob(t * .9 + p.z * 3, 3))) * 1.6) @ (Quaternion((0, .6, .8), t * 1.5 + p.x) @ q).to_matrix().to_4x4() @ Matrix.Scale(r, 4)
    lz = .42 * t + .06 * t * t + 1.35 * max(t - 2.9, 0) ** 1.5; D = 23 * math.exp(-lz); k = float(smooth(22, 3, D))
    tg = Vector((T[0], T[1], T[2] + float(wave(T[0], T[1], t)))); vd = Vector((-.34 + .34 * k, -1, .52 + .22 * k)).normalized()
    pos = tg + vd * D + Vector((wob(t, 1), 0, wob(t, 2))) * .012 * D
    cam.set(pos, tg + Vector((0, 0, 1.6 * (1 - k))) + Vector((wob(t * .8, 3), 0, wob(t * .8, 4))) * .018 * D, D * (1 - .12 * (1 - k)), .013 * D + .02, roll=.10 * math.sin(t * .5 + 2) + .02 * wob(t, 5))
if __name__ == "__main__": run("e6", upd, 92, mist=(8, 38))
