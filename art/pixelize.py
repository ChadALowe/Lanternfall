"""Turn Blender passes into palette-locked pixel frames."""
import numpy as np, OpenEXR, glob, os, sys
import xml.etree.ElementTree as ET
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = HERE + '/../data/'
PAL = [(r.get('name'), [tuple(int(c[k:k+2], 16) for k in (0, 2, 4)) for c in r.get('colors').split()], bool(r.get('glow'))) for r in ET.parse(DATA + 'palette.xml').getroot()]
CFG = ET.parse(DATA + 'sprites.xml').getroot(); SS = int(CFG.get('supersample'))
STEPS = [float(x) for x in CFG.get('steps').split()]; LINE = float(CFG.get('lineDepth'))
LUT = np.array([[(*c, 255) for c in cs] for _, cs, _ in PAL], np.uint8); GLOW = np.array([g for *_, g in PAL])

def shift(a, dy, dx, fill=0):
    b = np.full_like(a, fill); H, W = a.shape[:2]
    b[max(dy,0):H+min(dy,0), max(dx,0):W+min(dx,0)] = a[max(-dy,0):H+min(-dy,0), max(-dx,0):W+min(-dx,0)]; return b
N4 = ((0,1),(0,-1),(1,0),(-1,0))

def frame(path):
    ch = OpenEXR.File(path, separate_channels=True).channels(); g = lambda n: ch['ViewLayer.' + n].pixels
    ob, ma, z, lum = g('IndexOB.X').round().astype(int), g('IndexMA.X').round().astype(int), g('Depth.Z'), g('Combined.G')
    w = np.zeros(ob.max() + 1); tab = np.load(path[:-4] + '.npy')
    for k, v in tab:
        if k < len(w): w[int(k)] = v
    H, W = ob.shape[0] // SS, ob.shape[1] // SS
    blk = lambda a: a.reshape(H, SS, W, SS).transpose(0, 2, 1, 3).reshape(H, W, -1)
    ob, ma, z, lum = map(blk, (ob, ma, z, lum)); key = ob * 1000 + ma; wt = w[ob] * (ob > 0)
    score = np.stack([((key == key[..., i:i+1]) * wt).sum(-1) for i in range(SS*SS)], -1); best = score.argmax(-1)
    k = np.take_along_axis(key, best[..., None], -1); m = (key == k) & (ob > 0); n = m.sum(-1).clip(1)
    solid = (wt.sum(-1) >= SS*SS*.46); part = (k[..., 0] // 1000) * solid; mid = k[..., 0] % 1000 - 8
    ramp, lvl = (mid // 8).clip(0), mid % 8; L = (lum*m).sum(-1)/n; Z = np.where(solid, (np.where(m, z, 0)).sum(-1)/n, 1e3)
    auto = np.digitize(L, STEPS)
    # clean isolated specks inside the same ramp
    for _ in range(2):
        nb = np.stack([np.where((shift(ramp, *d) == ramp) & (shift(part, *d) == part), shift(auto, *d), -1) for d in N4])
        alone = ((nb != auto) | (nb < 0)).all(0) & (nb >= 0).any(0); mx = nb.max(0); auto = np.where(alone, mx, auto)
    step = np.where(lvl > 0, lvl - 1, auto); glow = GLOW[ramp] & solid
    # inner lines: the farther surface darkens where parts overlap
    edge = np.zeros((H, W), bool)
    for d in N4:
        e = (shift(part, *d) != part) & (shift(part, *d) > 0) & solid & (Z - shift(Z, *d, 1e3) > LINE) & ~glow & ~(GLOW[shift(ramp, *d)])
        edge |= e
    step = np.where(edge, np.maximum(np.minimum(step - 2, 1), 0), step)
    img = np.zeros((H, W, 4), np.uint8); img[solid] = LUT[ramp[solid], step[solid]]
    # outline sits just outside the shape, in the darkest colour of what it hugs
    hard = solid & ~glow; o = np.zeros((H, W), bool)
    for d in N4:
        h = shift(hard, *d, False) & ~solid & ~o; img[h] = LUT[shift(ramp, *d)[h], 0]; o |= h
    return os.path.basename(path)[:-4], img

def sheets(src, dst):
    os.makedirs(dst, exist_ok=True); fr = {}
    with ProcessPoolExecutor(4) as ex:
        for n, im in ex.map(frame, sorted(glob.glob(src + '/*.exr'))): a, t, i = n.split('@'); fr.setdefault(a, {})[(int(t), int(i))] = im
    for a, d in fr.items():
        ts = list(dict.fromkeys(k[0] for k in sorted(d))); order = [int(x) for x in ((CFG.find(f"anim[@id='{a}']").get('turns')) or '0').split()]
        rows = [np.concatenate([d[k] for k in sorted(d) if k[0] == t], 1) for t in order if t in ts]
        Image.fromarray(np.concatenate(rows, 0)).save(f'{dst}/{a}.png', optimize=True)
    return list(fr)
if __name__ == '__main__': print(sheets(sys.argv[1], sys.argv[2]))
