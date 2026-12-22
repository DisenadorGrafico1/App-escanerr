"""Banda sonora 100 % sintetizada: bosque, inmersión, transiciones y drones por escala."""
import numpy as np
from scipy.signal import fftconvolve, butter, sosfilt, sosfiltfilt
from scipy.io import wavfile
from base_out import OUT
from montaje import INI, OV, TOTAL, FPS
SR = 48000; D = TOTAL / FPS; N = int(D * SR); t = np.arange(N) / SR; r = np.random.default_rng(1)
cut = [(s + OV / 2) / FPS for s in INI[1:]]
bp = lambda x, a, b, o=2: sosfilt(butter(o, [a, b], "band", fs=SR, output="sos"), x)
lp = lambda x, a, o=2: sosfilt(butter(o, a, "low", fs=SR, output="sos"), x)
def pink(n):
    f = np.fft.rfft(r.normal(size=n)); k = np.arange(len(f)); k[0] = 1; y = np.fft.irfft(f / np.sqrt(k), n); return y / y.std()
def env(a, b, fi, fo): return np.clip((t - a) / fi, 0, 1) ** 1.5 * np.clip((b - t) / fo, 0, 1) ** 1.5
def lento(f, s): x = np.interp(t, np.arange(0, D + 2, 1 / f), r.uniform(0, 1, int((D + 2) * f) + 1)[:len(np.arange(0, D + 2, 1 / f))]); return x
L = np.zeros(N); Rr = np.zeros(N)
def mete(x, a=0., pan=0., g=1.):
    i = int(a * SR); x = x[:max(0, N - i)]; L[i:i + len(x)] += x * g * np.cos((pan + 1) * np.pi / 4); Rr[i:i + len(x)] += x * g * np.sin((pan + 1) * np.pi / 4)
# --- bosque ---
e = env(0, cut[0] + .5, .15, 2.4)
for p in (-.8, .8): mete(bp(pink(N), 180, 1500) * (.35 + .9 * lento(.7, 0)) * e, 0, p, .050); mete(bp(pink(N), 2500, 9000) * (.15 + lento(1.1, 0) ** 2) * e, 0, p, .024)
def pajaro(f0, n, kind):
    out = []
    for i in range(n):
        d = r.uniform(.05, .13); u = np.arange(int(d * SR)) / SR; f = f0 * (1 + kind * .22 * np.sin(np.pi * u / d) + .10 * r.uniform(-1, 1) - .15 * kind * u / d); ph = 2 * np.pi * np.cumsum(f) / SR
        out += [np.sin(ph + .6 * np.sin(2 * np.pi * 34 * u)) * np.sin(np.pi * u / d) ** 1.4, np.zeros(int(r.uniform(.03, .10) * SR))]
    return np.concatenate(out)
for a, f, n, k, p, g in [(.45, 3900, 5, 1, -.6, .05), (1.35, 5200, 3, -1, .7, .032), (2.2, 3300, 6, 1, .25, .040), (3.3, 4500, 4, -1, -.8, .026), (3.9, 3900, 4, 1, -.5, .022)]: mete(pajaro(f, n, k), a, p, g)
mete(np.sin(2 * np.pi * 5100 * t) * (np.sin(2 * np.pi * 23 * t) > .2) * (np.sin(2 * np.pi * 1.7 * t) > .1) * e, 0, .5, .0035)
for a in (.22, .62, .95): u = np.arange(int(.03 * SR)) / SR; mete(bp(r.normal(size=len(u)), 1500, 6000) * np.exp(-u * 260), a, 0, .05)     # enfoque de la cámara
# --- transiciones ---
for i, c in enumerate(cut):
    d = 1.7; n = int(d * SR); u = np.arange(n) / SR; x = r.normal(size=n); w = np.exp(-((u - .95) / .30) ** 2) + .35 * np.exp(-((u - 1.0) / .09) ** 2); y = np.zeros(n); B = 12
    for b in range(B): fc = 140 * 1.45 ** b; y += bp(x, fc * .8, fc * 1.25) * np.exp(-((np.log2(fc) - (8.2 + 3.2 * np.exp(-((u - .95) / .28) ** 2))) / .9) ** 2)
    for p, dl in ((-.7, 0), (.7, .012)): mete(y * w, max(0, c - .95) + dl, p, .15 * (1 - .05 * i))
    u = np.arange(int(1.6 * SR)) / SR; mete(np.sin(2 * np.pi * (34 * u + 46 * (1 - np.exp(-u * 5)) / 5)) * np.exp(-u * 2.6) * np.clip(u / .012, 0, 1), c - .02, 0, .30)
# --- drones por escala (acorde que baja y luego se vuelve cristalino) ---
esc = [(cut[0] - .8, cut[1] + .4, [55, 82.4, 110, 164.8]), (cut[1] - .4, cut[3] + .4, [49, 73.4, 98, 146.8, 220]), (cut[3] - .5, cut[4] + .5, [43.7, 65.4, 130.8, 196, 293.7]), (cut[4] - .5, cut[5] + .5, [41.2, 61.7, 123.5, 246.9, 370]), (cut[5] - .5, cut[6] + .6, [36.7, 73.4, 146.8, 293.7, 440, 587.3]), (cut[6] - .5, D + 1, [32.7, 65.4, 98, 196, 392, 587.3, 784])]
for a, b, fs in esc:
    e = env(a, b, 1.3, 1.3)
    for k, f in enumerate(fs):
        for p in (-.6, .6): mod = .6 + .4 * np.sin(2 * np.pi * r.uniform(.07, .3) * t + r.uniform(0, 6)); ph = 2 * np.pi * f * (1 + r.uniform(-.0025, .0025)) * t + .8 * np.sin(2 * np.pi * .11 * t); mete((np.sin(ph) + .28 * np.sin(2 * ph + 1) + .10 * np.sin(3 * ph)) * mod * e, 0, p, .050 / (1 + .32 * k))
# líquido: burbujas y presión en el interior celular
mete(lp(pink(N), 240, 4) * env(cut[1] - .5, cut[4], .8, 1.) * (.6 + .5 * lento(1.5, 0)), 0, 0, .10)
for _ in range(85):
    a = r.uniform(cut[1], cut[4]); d = r.uniform(.03, .10); u = np.arange(int(d * SR)) / SR; f = r.uniform(260, 1100); mete(np.sin(2 * np.pi * (f * u + f * 2.2 * u ** 2)) * np.exp(-u * 32) * np.clip(u / .003, 0, 1), a, r.uniform(-.9, .9), r.uniform(.008, .05))
# agitación molecular y destellos cristalinos
for _ in range(420):
    a = r.uniform(cut[4] - .2, cut[5] + .3); u = np.arange(int(.03 * SR)) / SR; mete(np.sin(2 * np.pi * r.uniform(1200, 4200) * u) * np.exp(-u * 190), a, r.uniform(-1, 1), r.uniform(.002, .013))
for _ in range(46):
    a = r.uniform(cut[5], D - 1.0); f = r.choice([587.3, 784, 880, 1174.7, 1568, 1760, 2349]); u = np.arange(int(1.6 * SR)) / SR; mete((np.sin(2 * np.pi * f * u) + .4 * np.sin(2 * np.pi * f * 2.76 * u) * np.exp(-u * 6)) * np.exp(-u * 3.2) * np.clip(u / .004, 0, 1), a, r.uniform(-.9, .9), r.uniform(.005, .018))
# zumbido final del núcleo
f_ = 48 + 26 * np.clip((t - cut[6]) / 4, 0, 1) ** 2; e = env(cut[6], D + .3, 2.4, .6); mete(np.tanh(2.2 * np.sin(2 * np.pi * np.cumsum(f_) / SR) * (.75 + .25 * np.sin(2 * np.pi * 7 * t))) * e, 0, 0, .15)
# reverberación
n = int(2.6 * SR); u = np.arange(n) / SR; out = []
for x in (L, Rr): ir = lp(r.normal(size=n), 5200) * np.exp(-u * 2.6); ir /= np.sqrt((ir ** 2).sum()); w = np.clip((t - cut[0] + 1.5) / 2.5, .12, .55); out.append(x + fftconvolve(x, ir)[:N] * w * .8)
y = np.stack(out, 1); y = sosfiltfilt(butter(2, 24, "high", fs=SR, output="sos"), y, axis=0); y *= np.clip((D - t) / .7, 0, 1)[:, None] * np.clip(t / .08, 0, 1)[:, None]
y = np.tanh(y / np.percentile(np.abs(y), 99.7) * .75) * .89; wavfile.write(OUT + "/sonido.wav", SR, (y * 32767).astype(np.int16)); print("sonido", D, "s  rms", np.sqrt((y ** 2).mean()).round(3), [round(float(np.sqrt((y[i * SR:(i + 3) * SR] ** 2).mean())), 3) for i in range(0, int(D), 3)])
