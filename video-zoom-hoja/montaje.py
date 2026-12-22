"""Montaje: revelado, interpolación a 24 fps por flujo óptico, transiciones de zoom continuo, óptica de cámara, grano y codificación."""
import sys, os, glob, subprocess, numpy as np, cv2
from multiprocessing import Pool
from post import load, tonemap
from base_out import OUT
cv2.setNumThreads(1)
FPS, OW, OH, OV = 24, 1080, 1920, 16
ESC = [("e1", 146, 1.0), ("e2", 110, 1.0), ("e3", 96, 1.0), ("e4", 100, 1.0), ("e5", 92, 1.0), ("e6", 92, 1.0), ("e7", 88, 1.0), ("e8", 108, 1.0)]
INI = [0]
for _, n, _ in ESC[:-1]: INI.append(INI[-1] + n - OV)
TOTAL = INI[-1] + ESC[-1][1]
# forma (rx, ry) de la "puerta" por la que asoma la siguiente escala
PUERTA = [(1., .75), (.80, .95), (.92, .62), (1., .62), (1., .70), (.9, .62), (.86, .52)]
ESC0 = [.24, .62, .24, .24, .24, .24, .24]   # tamaño inicial de la escena entrante
RV = OUT + "/revelado"
def sst(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def revelar(a):
    n, p, ex = a; q = f"{RV}/{n}_{os.path.basename(p)[:4]}.png"
    if os.path.exists(q) and os.path.getmtime(q) > os.path.getmtime(p): return
    x = load(p, n) * ex; h, w = x.shape[:2]
    # halo óptico (en luz lineal)
    b = np.clip(x - .9, 0, 12); g = sum(k * cv2.GaussianBlur(b, (0, 0), w * s) for k, s in ((.10, .006), (.06, .02), (.035, .06))); x = x + g + .02 * cv2.GaussianBlur(np.clip(x, 0, 4), (0, 0), w * .05)
    cv2.imwrite(q, (tonemap(x)[..., ::-1] * 65535 + .5).astype(np.uint16), [cv2.IMWRITE_PNG_COMPRESSION, 1])
def rd(n, f): return cv2.resize(cv2.imread(f"{RV}/{n}_{f:04d}.png", -1).astype(np.float32) / 65535, (OW, OH), interpolation=cv2.INTER_LANCZOS4).clip(0, 1)
def flujo(a, b):
    g = [cv2.cvtColor(cv2.resize(np.uint8(np.clip(np.sqrt(i), 0, 1) * 255), (540, 960), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY) for i in (a, b)]
    d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setFinestScale(1); f = d.calc(g[0], g[1], None); return cv2.resize(cv2.GaussianBlur(f, (0, 0), 1.2), (OW, OH)) * (OW / 540)
YY, XX = np.mgrid[0:OH, 0:OW].astype(np.float32)
def warp(i, f): return cv2.remap(i, XX + f[..., 0], YY + f[..., 1], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
def cuadro(n, N, f):
    ks = CL[n]; f = max(0, min(f, N - 1))
    if f in ks:
        x = rd(n, f)
        # leve filtrado temporal compensado: elimina el parpadeo residual del trazado de rayos
        if n != "e8" and f - 2 in ks and f + 2 in ks:
            s = x * 1.0; w = np.ones((OH, OW, 1), np.float32)
            for o in (f - 2, f + 2):
                y = rd(n, o); y = warp(y, flujo(x, y)); e = cv2.GaussianBlur(np.abs(y - x).max(2), (0, 0), 2); k = (.6 * np.exp(-(e / .035) ** 2))[..., None]; s += y * k; w += k
            x = s / w
        return x
    a = max(k for k in ks if k < f); c = [k for k in ks if k > f]
    if not c: return rd(n, a)
    b = min(c); A, B = rd(n, a), rd(n, b); t = (f - a) / (b - a); fa, fb_ = flujo(A, B), flujo(B, A)
    return warp(A, -fa * t) * (1 - t) + warp(B, -fb_ * (1 - t)) * t
def zoom(i, s, blur=0.0, m=5):
    if blur < 1e-3 and abs(s - 1) < 1e-4: return i
    r = 0; m = max(m, int(blur * 130)) if blur > 1e-3 else 1
    for k in range(m):
        z = s * np.exp(blur * ((k + .5) / m - .5)); M = np.float32([[z, 0, OW / 2 * (1 - z)], [0, z, OH / 2 * (1 - z)]]); r = r + cv2.warpAffine(i, M, (OW, OH), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    return r / m
R2 = ((XX - OW / 2) / (OW / 2)) ** 2 + ((YY - OH / 2) / (OH / 2)) ** 2
def compuesto(g):
    i = max(k for k in range(len(INI)) if INI[k] <= g); n, N, _ = ESC[i]; f = g - INI[i]; x = cuadro(n, N, f)
    if i > 0 and f < OV:
        p = (f + 1) / (OV + 1); pn, pN, _ = ESC[i - 1]; o = cuadro(pn, pN, g - INI[i - 1]); v = np.sin(np.pi * p) ** 1.2
        o = zoom(o, np.exp(.55 * p ** 2), .16 * v); s = np.exp(np.log(ESC0[i - 1]) * (1 - sst(0, .92, p)) ** 1.15); x = zoom(x, s, .13 * v)
        rx, ry = PUERTA[i - 1]; gr = np.exp(1.9 * sst(.35, 1, p)); q = np.sqrt(((XX - OW / 2) / (OW / 2 * s * rx * gr)) ** 2 + ((YY - OH / 2) / (OH / 2 * s * ry * gr)) ** 2)
        al = np.maximum(1 - sst(.30, 1.0, q), sst(.70, .97, p)) * sst(0, .30, p); al = al[..., None]; x = o * (1 - al) + x * al
    # lente: aberración cromática leve, viñeta, nitidez, exposición viva, grano
    t = g / FPS; ca = .0011
    x = np.dstack([zoom(x[..., [c]].repeat(1, 2), 1 + k * ca) if k else x[..., c] for c, k in ((0, -1), (1, 0), (2, 1))])
    x = x + .45 * (x - cv2.GaussianBlur(x, (0, 0), 1.5)); ex = 1 + .012 * np.sin(t * 2.3) + .008 * np.sin(t * 5.1); x = x * ex * (1 - .30 * sst(.55, 2.1, R2))[..., None]
    r = np.random.default_rng(g); gn = cv2.GaussianBlur(r.normal(0, 1, (OH, OW)).astype(np.float32), (0, 0), .75) * 1.9; gc = cv2.resize(r.normal(0, 1, (OH // 2, OW // 2, 3)).astype(np.float32), (OW, OH)); l = x.mean(2)
    x = x + ((gn[..., None] * .012 + gc * .005) * (.45 + .9 * np.sqrt(np.clip(l * (1 - l), 0, 1)))[..., None])
    if g > TOTAL - 14: x = x * (1 - sst(TOTAL - 14, TOTAL - 1, g))
    return (np.clip(x, 0, 1) * 255 + r.uniform(0, 1, x.shape)).clip(0, 255).astype(np.uint8)
def trabajo(g): return compuesto(g).tobytes()
def lista():
    d = {}
    for n, N, ex in ESC: d[n] = sorted(int(os.path.basename(p)[:4]) for p in glob.glob(f"{OUT}/{n}/*.*"))
    return d
if __name__ == "__main__":
    os.makedirs(RV, exist_ok=True); CL = lista(); a = sys.argv[1:]; np_ = int(os.environ.get("PROCS", 4))
    with Pool(np_) as P: P.map(revelar, [(n, p, ex) for n, _, ex in ESC for p in sorted(glob.glob(f"{OUT}/{n}/*.*"))], 1)
    if a and a[0] == "ver":       # python montaje.py ver salida.png f1 f2 ...
        with Pool(np_) as P: ims = P.map(compuesto, [int(x) for x in a[2:]], 1)
        cv2.imwrite(a[1], np.concatenate([cv2.resize(i, (OW // 3, OH // 3), interpolation=cv2.INTER_AREA) for i in ims], 1)); sys.exit()
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{OW}x{OH}", "-r", str(FPS), "-i", "-", "-i", OUT + "/sonido.wav", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-profile:v", "high", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", OUT + "/zoom_hoja_al_atomo.mp4"], stdin=subprocess.PIPE)
    with Pool(np_) as P:
        for g, b in enumerate(P.imap(trabajo, range(TOTAL), 2)):
            ff.stdin.write(b)
            if g % 48 == 0: print(g, TOTAL, flush=True)
    ff.stdin.close(); ff.wait(); print("listo")
