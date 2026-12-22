"""Hoja de contactos rápida de los EXR de prueba: python ver.py salida.png nombre [f ...]"""
import sys, glob, os, numpy as np, cv2
from post import load, tonemap
import base_out as b
out, name, *fs = sys.argv[1:]
ps = sorted(glob.glob(f"{b.OUT}/{name}/*.exr") + glob.glob(f"{b.OUT}/{name}/*.raw"))
if fs: ps = [p for p in ps if int(os.path.basename(p)[:4]) in map(int, fs)]
ims = [tonemap(load(p, name.replace("_prev", ""))) for p in ps]
cv2.imwrite(out, (np.concatenate(ims, 1)[..., ::-1] * 255).astype(np.uint8)); print([os.path.basename(p) for p in ps])
