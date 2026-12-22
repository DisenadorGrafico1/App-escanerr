import numpy as np, OpenEXR, glob, os
import PyOpenColorIO as ocio
_cfg = None
def proc():
    global _cfg
    if _cfg is None:
        import importlib.util
        p = os.path.dirname(importlib.util.find_spec("bpy").origin)
        c = glob.glob(p + "/**/colormanagement/config.ocio", recursive=True)[0]
        cfg = ocio.Config.CreateFromFile(c)
        t = ocio.DisplayViewTransform(src="Linear Rec.709", display="sRGB", view="AgX", looksBypass=False)
        g = ocio.GroupTransform([ocio.LookTransform("Linear Rec.709", "Linear Rec.709", "AgX - Medium High Contrast"), t]) if False else t
        _cfg = cfg.getProcessor(g).getDefaultCPUProcessor()
    return _cfg
def tonemap(x):
    a = np.ascontiguousarray(np.clip(x, 0, 200), np.float32).copy(); proc().applyRGB(a); a = np.clip(a, 0, 1)
    a = a + .22 * (a - .45) * 4 * a * (1 - a)            # contraste suave
    l = a @ np.array([.2126, .7152, .0722], np.float32); return np.clip(l[..., None] + (a - l[..., None]) * 1.18, 0, 1)
# niebla por escena: color, densidad (sobre el pase de profundidad normalizado)
FOG = {}
def load(p, scene=None):
    if p.endswith(".raw"):
        w, h = np.fromfile(p, np.int32, 2); return np.fromfile(p, np.float32, offset=8).reshape(h, w, 3)
    f = OpenEXR.File(p, separate_channels=True); ch = f.channels(); g = {}
    for k, v in ch.items(): g[k] = v.pixels
    pre = [k[:-2] for k in g if k.endswith("Combined.R")][0]
    im = np.stack([g[f"{pre}.{c}"] for c in "RGB"], -1).astype(np.float32)
    m = [k for k in g if "Mist" in k]
    if m and scene in FOG:
        col, d, pw = FOG[scene]; a = np.clip(g[m[0]].astype(np.float32), 0, 1)[..., None] ** pw * d; im = im * (1 - a) + np.array(col, np.float32) * a
    return im
