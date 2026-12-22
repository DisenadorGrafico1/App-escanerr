"""Toma 7: molécula de clorofila a (anillo de porfirina, cola de fitol) vibrando; se acerca al magnesio central."""
from base import *
rng = np.random.default_rng(3); s = reset(); s.cycles.transparent_max_bounces = 20
# ---------- geometría molecular (Å) ----------
el, xyz, bonds, sp2 = [], [], [], []
def add(e, p, to=None, flat=False):
    el.append(e); xyz.append(np.array(p, float)); sp2.append(flat); i = len(el) - 1
    if to is not None: bonds.append((to, i))
    return i
def rot(p, k): a = k * np.pi / 2; return (p[0] * np.cos(a) - p[1] * np.sin(a), p[0] * np.sin(a) + p[1] * np.cos(a), 0)
Mg = add("Mg", (0, 0, .30)); ring = []
for k in range(4):
    n = add("N", rot((2.05, 0), k), Mg, True); a1 = add("C", rot((2.85, 1.10), k), n, True); a2 = add("C", rot((2.85, -1.10), k), n, True); b1 = add("C", rot((4.19, .68), k), a1, True); b2 = add("C", rot((4.19, -.68), k), a2, True); bonds.append((b1, b2)); ring.append((n, a1, a2, b1, b2))
meso = []
for k in range(4): m = add("C", rot((2.42, 2.42), k), ring[k][1], True); bonds.append((m, ring[(k + 1) % 4][2])); meso.append(m)
def out(i, d, L=1.5, z=0.): v = np.array([*xyz[i][:2], 0]); c = np.array(rot((3.4, 0), d)); u = v - c * .62; u /= np.linalg.norm(u); return xyz[i] + u * L + [0, 0, z]
add("C", out(ring[0][3], 0), ring[0][3]); v1 = add("C", out(ring[0][4], 0), ring[0][4], True); add("C", xyz[v1] + [.55, -1.15, .35], v1, True)          # metilo, vinilo
add("C", out(ring[1][3], 1), ring[1][3]); e1 = add("C", out(ring[1][4], 1), ring[1][4]); add("C", xyz[e1] + [.95, .75, .9], e1)                          # metilo, etilo
# anillo E (ciclopentanona) sobre el pirrol 2
c1 = add("C", out(ring[2][4], 2, 1.45) + [.55, .55, 0], ring[2][4], True); c2 = add("C", (np.array(xyz[meso[1]]) + [-1.25, .55, .1]), meso[1]); bonds.append((c1, c2)); add("O", xyz[c1] + [-1.1, .5, 0], c1, True)
c3 = add("C", xyz[c2] + [-.35, 1.25, .75], c2, True); add("O", xyz[c3] + [.65, .9, .55], c3, True); o = add("O", xyz[c3] + [-1.25, .35, .2], c3); add("C", xyz[o] + [-.75, 1.15, .3], o)
add("C", out(ring[2][3], 2), ring[2][3]); add("C", out(ring[3][4], 3, 1.5, .3), ring[3][4])
# propionato + cola de fitol
p = add("C", out(ring[3][3], 3, 1.5, -.3), ring[3][3]); q = add("C", xyz[p] + [.35, -1.25, -.75], p); r_ = add("C", xyz[q] + [.95, -1.1, .2], q, True); add("O", xyz[r_] + [1.15, .1, .4], r_, True); prev = add("O", xyz[r_] + [.2, -1.25, -.4], r_)
d = np.array([.55, -1.0, -.42]); d /= np.linalg.norm(d); nrm = np.cross(d, [0, 0, 1.]); nrm /= np.linalg.norm(nrm)
for i in range(16):
    bend = np.array([-.5, .1, .30]) * (i / 16) ** 1.2 * 1.5; dd = d + bend; dd /= np.linalg.norm(dd); prev = add("C", xyz[prev] + dd * 1.27 + nrm * .82 * (1 if i % 2 else -1), prev)
    if i in (2, 6, 10, 14): add("C", xyz[prev] + nrm * 1.25 * (1 if i % 2 else -1) + np.array([.1, .1, .85]), prev)
heavy = len(el); nb = {i: [] for i in range(heavy)}
for a, b in bonds: nb[a].append(b); nb[b].append(a)
for i in range(heavy):
    if el[i] != "C": continue
    miss = (3 if sp2[i] else 4) - len(nb[i])
    if miss <= 0: continue
    fix = [(xyz[j] - xyz[i]) / np.linalg.norm(xyz[j] - xyz[i]) for j in nb[i]]; H = [h / np.linalg.norm(h) for h in rng.normal(size=(miss, 3)) * ([1, 1, .05] if sp2[i] else [1, 1, 1])]
    for _ in range(300):
        for a in range(miss):
            f = sum(((H[a] - u) / (np.linalg.norm(H[a] - u) ** 3 + 1e-3) for u in fix + [H[b] for b in range(miss) if b != a]), np.zeros(3)); H[a] = H[a] + .08 * f; H[a] /= np.linalg.norm(H[a])
    for h in H: add("H", xyz[i] + h * 1.09, i)
X = np.array(xyz); X[:heavy, 2] += .10 * vnoise(X[:heavy] * .5, 4); N = len(X)
# ---------- materiales: esferas satinadas con nube electrónica tenue alrededor ----------
def at(col, rough=.3, em=0, tr=.25):
    M = Mat("at"); c = M.mix(M.facing(2.0), col, tuple(min(1, x * 1.5 + .12) for x in col)); sh = M.mixs(tr, M.pbr(c, rough, Normal=M.bump(M.noise(4.5, 5, rough=.6), .18, .06), Coat_Weight=.35, Coat_Roughness=.12), M.transl(c))
    if em: sh = M.adds(sh, M.emit(col, em))
    M.m.cycles.emission_sampling = "NONE"; return M.done(sh)
mats = {"C": at((.045, .085, .070)), "N": at((.06, .16, .78)), "O": at((.80, .07, .045)), "H": at((.74, .78, .72)), "Mg": at((.50, .72, .10), .3, .16, .35)}; Rad = {"C": .40, "N": .42, "O": .42, "H": .24, "Mg": .74}
sv, sf = icos(5); balls = {e: mesh(e, sv * Rad[e], sf, mats[e], link=False).data for e in Rad}
Bm = Mat("enlace"); Bm.done(Bm.mixs(.3, Bm.pbr((.16, .30, .16), .3, Coat_Weight=.3), Bm.transl((.4, .8, .3)))); cy = mesh("b", *tube(np.array([[0, 0, z] for z in np.linspace(0, 1, 6)]), .13, 20), Bm.m, link=False).data
cl = membrane("nube", (.97, 1.0, .95), (.35, .85, .38), .0, .20, 2.6, .25, gloss=.28); clM = membrane("nubeMg", (.98, 1.0, .92), (.80, 1.0, .30), .02, .42, 2.0, .2, emis=.10, gloss=.4)
sh = {e: mesh("n" + e, sv * r, sf, clM if e == "Mg" else cl, link=False).data for e, r in {"C": .92, "N": .90, "O": .88, "Mg": 1.28}.items()}
hero = [inst(balls[e], Matrix()) for e in el]; shells = {i: inst(sh[el[i]], Matrix()) for i in range(heavy)}; sticks = [inst(cy, Matrix()) for _ in bonds]
# copias de fondo: otras clorofilas del complejo, una sola malla cada una
lowb = icos(3); Vs, Fs, Cs, o_ = [], [], [], 0; colr = {"C": (.05, .10, .07), "N": (.06, .16, .78), "O": (.8, .07, .05), "H": (.7, .75, .68), "Mg": (.62, .9, .12)}
def app(V, F, c):
    global o_
    Vs.append(V); Fs.append(F + o_); Cs.append(np.tile(c, (len(V), 1))); o_ += len(V)
for i in range(N): app(lowb[0] * Rad[el[i]] * 1.15 + X[i], lowb[1], colr[el[i]])
for a, b in bonds:
    V, F = tube(np.linspace(X[a], X[b], 3), .14, 8); F = np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]]); app(V, F, (.12, .28, .12))
Mb = Mat("fondo_mol"); c_ = Mb.attr("col", "Color"); Mb.done(Mb.mixs(.25, Mb.pbr(c_, .35, Coat_Weight=.25), Mb.transl(c_))); bg = mesh("bg", np.concatenate(Vs), np.concatenate(Fs), Mb.m, attrs={"col": np.concatenate(Cs)}, link=False).data
Tc = Vector((0, 0, .3)); far = []
while len(far) < 26:
    p = Vector((rng.uniform(-26, 26), rng.uniform(-34, 22), rng.uniform(-62, -7)))
    if abs(p.z) < 13 and math.hypot(p.x, p.y) < 10: continue
    if all((p - q[0]).length > 9.5 for q in far): far.append((p, Quaternion(rng.normal(size=4)).normalized(), inst(bg, Matrix()), rng.uniform(0, 50)))
# átomos sueltos de la proteína desenfocados + destellos
fz = []; cols = [balls["C"], balls["H"], balls["O"], balls["N"], balls["H"], balls["C"]]
for i in range(240):
    p = Vector((rng.uniform(-15, 15), rng.uniform(-22, 18), rng.uniform(-24, 13)))
    if math.hypot(p.x, p.y) < 4.5 + max(p.z, 0) * .35 and p.z > -2: continue
    fz.append((inst(cols[i % 6], Matrix()), p, rng.uniform(.6, 1.1)))
world([(0, (.006, .025, .018)), (.45, (.015, .06, .035)), (.7, (.14, .30, .12)), (1, (.75, .90, .55))], .60, (2.4, .5, .66, (1, .92, .5), 1.6))
sun((.55, -.35, -.75), 4.2, (1, .90, .70), .06); area((-14, 9, 4), (0, 0, 0), 7, 2400, (.35, .80, 1)); area((10, -12, -9), (0, 0, 0), 7, 2200, (.75, 1, .30))
pl = bpy.data.lights.new("exc", "POINT"); pl.color = (.75, 1, .30); pl.shadow_soft_size = .6; po = bpy.data.objects.new("exc", pl); coll().objects.link(po)
G = Mat("telon"); G.done(G.emit(G.ramp(G.noise(.045, 3), [(.35, (.004, .018, .012)), (.55, (.02, .08, .03)), (.74, (.26, .42, .08))]), .8)); G.m.cycles.emission_sampling = "NONE"; mesh("telon", [(-120, -120, -80), (120, -120, -80), (120, 120, -80), (-120, 120, -80)], [(0, 1, 2, 3)], G.m)
cam = Cam(36); ph = rng.uniform(0, 100, (N, 3)); fr = rng.uniform(5, 10, (N, 3)); amp = np.array([{"H": .075, "C": .045, "N": .035, "O": .06, "Mg": .025}[e] for e in el])[:, None]
def upd(f):
    t = f / FPS; Y = X + amp * np.sin(fr * t + ph) + .05 * np.sin(1.7 * t + X[:, [1]] * .5) * np.array([0, 0, 1.0]) * np.abs(X[:, [1]]) ** .7
    Q = (Matrix.Rotation(-.18 + .10 * t, 3, "Z") @ Matrix.Rotation(.10 * math.sin(t * .8), 3, "X")); Y = Y @ np.array(Q).T
    for o, p in zip(hero, Y): o.matrix_world = Matrix.Translation(p)
    for i, o in shells.items(): o.matrix_world = Matrix.Translation(Y[i]) @ Matrix.Scale(1 + .03 * math.sin(3 * t + ph[i, 0]), 4)
    for o, (a, b) in zip(sticks, bonds): dv = Vector(Y[b] - Y[a]); o.matrix_world = Matrix.Translation(Y[a]) @ dv.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, dv.length, 1))
    for p, q, o, h in far: o.matrix_world = Matrix.Translation(p + Vector((wob(t * .3 + h, 1), wob(t * .3 + h, 2), 0)) * 1.2) @ (Quaternion((0, 0, 1), .15 * t) @ q).to_matrix().to_4x4()
    for o, p, r in fz: o.matrix_world = Matrix.Translation(p + Vector((wob(t * .6 + p.x, 4), wob(t * .6 + p.y, 5), wob(t * .6 + p.z, 6))) * .9) @ Matrix.Scale(r, 4)
    pulse = math.exp(-((t - 1.15) / .16) ** 2) + math.exp(-((t - 2.45) / .2) ** 2); po.location = Vector(Y[0]) + Vector((0, 0, 1.9)); pl.energy = 40 + 420 * pulse
    lz = .46 * t + .06 * t * t + 1.35 * max(t - 2.7, 0) ** 1.5; D = 24 * math.exp(-lz); k = float(smooth(23, 3.0, D)); tg = Vector(Y[0]) * k + Vector((.6, -1.8, 0)) * (1 - k)
    vd = Vector((-.62 * (1 - k * .8), -.75 * (1 - k * .75), 1)).normalized(); pos = tg + vd * D + Vector((wob(t, 1), wob(t, 2), 0)) * .012 * D
    cam.set(pos, tg + Vector((wob(t * .8, 3), wob(t * .8, 4), 0)) * .018 * D, max((Vector(Y[0]) - pos).length - .6, .15), .013 * D + .015, roll=.25 * (1 - k) + .02 * wob(t, 5), up=(0, 1, 0))
if __name__ == "__main__": run("e7", upd, 88, mist=(12, 70))
