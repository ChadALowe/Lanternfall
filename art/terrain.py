"""Ground tiles, trees and details. Tiles join because every edge depends only on its two corners."""
import numpy as np, random, os, sys
import xml.etree.ElementTree as ET
from PIL import Image
from pixelize import PAL, LUT, shift, N4
T = int(ET.parse(os.path.dirname(os.path.abspath(__file__)) + '/../data/chapter1.xml').getroot().get('tile'))
R = {n: i for i, (n, *_) in enumerate(PAL)}
col = lambda ramp, l: LUT[R[ramp], l]
yy, xx = np.mgrid[0:T, 0:T].astype(float)

def tile_noise(seed, waves=((1, .5), (2, .32), (3, .22), (5, .12))):
    r = np.random.default_rng(seed); n = np.zeros((T, T))
    for f, a in waves:
        for fx, fy in ((f, 0), (0, f), (f, f), (f, -f)): n += a*np.cos(2*np.pi*(fx*xx + fy*yy)/T + r.uniform(0, 6.28))*.5
    return n / 1.2
def corners(m):
    """Smooth 0-1 field from bits TL,TR,BL,BR."""
    a, b, c, d = [(m >> i) & 1 for i in range(4)]; u, v = (xx + .5)/T, (yy + .5)/T
    u, v = u*u*(3 - 2*u), v*v*(3 - 2*v); return (a*(1-u) + b*u)*(1-v) + (c*(1-u) + d*u)*v
def new(): return np.zeros((T, T, 4), np.uint8)

BLADES = [((0,0),(0,-1),(-1,-2),(2,0),(2,-1),(3,-2)), ((0,0),(0,-1),(0,-2),(-1,-3),(2,0),(3,-1)), ((0,0),(1,-1),(1,-2),(-1,-1))]
def grass(seed):
    r = random.Random(seed); im = new(); im[:] = col('turf', 2); n = tile_noise(77)
    im[n > .33] = col('turf', 3); im[n < -.36] = col('turf', 1)
    for _ in range(9):
        x, y = r.randint(3, T-5), r.randint(4, T-3); hi = r.random() < .6
        for dx, dy in r.choice(BLADES): im[y+dy, x+dx] = col('turf', 4 if hi else 3)
        im[y+1, x:x+3] = col('turf', 1)
    for _ in range(7): x, y = r.randint(1, T-2), r.randint(1, T-2); im[y, x] = col('turf', r.choice((1, 3)))
    return im

def path(m, var=0):
    f = corners(m) + tile_noise(5)*.17 - .5; ins = f > 0; im = new(); r = random.Random(3 + var)
    im[ins] = col('earth', 3); fine = tile_noise(11, ((4, .5), (7, .4), (9, .3)))
    im[ins & (fine < -.62)] = col('earth', 2); im[ins & (fine > .66)] = col('earth', 4)
    if m == 15:                 # full tiles come in 16 variants: pebbles, ruts, bare
        for _ in range(r.choice((0, 1, 2, 4))):
            x, y = r.randint(3, T-8), r.randint(3, T-6); im[y:y+2, x:x+3] = col('stone', 2); im[y, x:x+2] = col('stone', 3); im[y+2, x+1:x+4] = col('earth', 1)
        for _ in range(r.randint(1, 3)):
            x, y, n = r.randint(3, T-14), r.randint(3, T-4), r.randint(5, 10); im[y, x:x+n] = col('earth', 2); im[y+1, x+2:x+n-2] = col('earth', 4)
    rim = ins & (f < .075); im[rim] = col('earth', 2)
    im[ins & ~shift(ins, 1, 0, True)] = col('earth', 1); im[(~ins) & shift(ins, -1, 0, False)] = col('turf', 4)
    ragged = ins & ~shift(ins, 1, 0, True) & (xx.astype(int) % 5 < 2); im[shift(ragged, 1, 0, False) & ins] = col('turf', 1)
    return im

def water(m, t, var=0):
    f = corners(m) + tile_noise(23)*.15 - .5; ins = f > 0; im = new()
    im[ins] = col('marsh', 2); deep = f + tile_noise(41)*.10; im[ins & (deep > .30)] = col('marsh', 1)
    if m == 15:                 # drifting wavelets, a different set per variant
        r = random.Random(60 + var)
        for _ in range(r.choice((1, 2, 2, 3))):
            x, y, n = r.randint(3, T-15), r.randint(3, T-4), r.randint(5, 9); st = (t + r.randint(0, 3)) % 4; x += st // 2
            if st == 3: n -= 3; x += 2
            im[y, x:x+n] = col('marsh', 2); im[y-1, x+1:x+n-2] = col('marsh', 3 if st else 2)
            if st == 1 and r.random() < .7: im[y-1, x+2:x+4] = col('marsh', 4)
    # south-facing bank shows its earth; foam line where water meets it
    bank = np.zeros_like(ins)
    for d in range(1, 6): bank |= ins & ~shift(ins, d, 0, True)
    im[bank] = col('earth', 1); im[bank & ~shift(ins, 2, 0, True)] = col('earth', 2)
    im[bank & (xx.astype(int) % 7 == 3)] = col('earth', 0)
    foam = ins & ~bank & (shift(bank, 1, 0, False)); im[foam] = col('marsh', 4)
    f2 = ins & ~bank & shift(foam, 1 + t % 2, 0, False); im[f2 & ((xx.astype(int) + t) % 6 < 4)] = col('marsh', 3)
    lip = (~ins) & (shift(ins, -1, 0, False) | shift(ins, 0, 1, False) | shift(ins, 0, -1, False)); im[lip] = col('turf', 4)
    side = ins & ~bank & (~shift(ins, 0, 1, True) | ~shift(ins, 0, -1, True) | ~shift(ins, -1, 0, True)); im[side] = col('marsh', 4 if t % 2 else 3)
    im[(~ins) & shift(ins, 1, 0, False)] = col('turf', 1); return im

def tall(m):
    f = corners(m) + tile_noise(31)*.12 - .5; im = new(); r = random.Random(8); im[f > .03] = col('grass', 1)
    pts = [(x + r.randint(-1, 2), y + r.randint(0, 4)) for y in range(4, T, 4) for x in range((y // 4 % 2)*3 + 1, T, 5)]
    for x, y in sorted(pts, key=lambda p: p[1]):
        if not (2 <= x < T-3 and y < T) or f[y, x] <= 0: continue
        for dx, h, l in r.choice((((-1, 6, 2), (1, 5, 2), (0, 8, 3)), ((-2, 4, 2), (2, 6, 3), (0, 7, 3), (1, 4, 2)), ((-1, 5, 3), (1, 8, 3), (0, 6, 2)))):
            for q in range(h):
                X, Y = x + dx + (1 if dx > 0 else -1 if dx < 0 else 0)*(q > h*.6), y - q
                if 0 <= X < T and 0 <= Y < T: im[Y, X] = col('grass', 1 if q < h*.3 else l if q < h - 1 else min(l + 1, 4))
    edge = (im[..., 3] > 0) & ~shift(im[..., 3] > 0, -1, 0, True); im[edge] = col('grass', 0); return im

def tree(seed, ramp, w=60, h=70):
    """Canopy = overlapping domes; each leaf clump takes one shade from the dome beneath it."""
    r = np.random.default_rng(seed); Y, X = np.mgrid[0:h, 0:w].astype(float); cx = w/2; z = np.full((h, w), -1e3); nx, ny = np.zeros((h, w)), np.zeros((h, w)); idb = np.zeros((h, w), int)
    domes = [(0, 20, 17), (-14, 30, 14), (14, 29, 14), (-5, 34, 15), (9, 38, 12), (-17, 40, 9), (0, 12, 11), (18, 38, 8), (-9, 18, 11), (10, 17, 11)]
    for i, (dx, dy, rad) in enumerate(domes):
        a, b = cx + dx + r.uniform(-1.5, 1.5), dy + r.uniform(-1.5, 1.5); q = ((X-a)**2 + ((Y-b)*1.12)**2)/rad**2; hz = np.sqrt(np.clip(1-q, 0, 1))*rad + b*.55
        s = (q < 1) & (hz > z); z[s] = hz[s]; nx[s] = ((X-a)/rad)[s]; ny[s] = ((Y-b)*1.12/rad)[s]; idb[s] = i + 1
    gx, gy = np.meshgrid(np.arange(-2, w+4, 4.6), np.arange(-2, h+4, 4.0)); gx = (gx + (np.arange(gx.shape[0]) % 2)[:, None]*2.3 + r.uniform(-1.1, 1.1, gx.shape)).ravel(); gy = (gy + r.uniform(-1, 1, gy.shape)).ravel()
    d = (X[..., None] - gx)**2 + ((Y[..., None] - gy)*1.15)**2; c = d.argmin(-1); px, py = gx[c].round().astype(int).clip(0, w-1), gy[c].round().astype(int).clip(0, h-1)
    ok = idb[py, px] > 0; on = ok & (np.sqrt(d.min(-1)) < 3.4)      # clumps give the ragged edge
    light = -.62*nx[py, px] - .72*ny[py, px] + .22 + r.uniform(-.13, .13, gx.size)[c] - .010*(py - 26)
    light += -.10*((X - gx[c]) + 1.2*(Y - gy[c]))                     # each clump: lit top-left, dark under
    lv = np.digitize(light, (-.52, -.06, .42, .92)); im = np.zeros((h, w, 4), np.uint8)
    # trunk
    for y in range(40, h - 5):
        half = 3.4 + max(0, (y - (h - 14)))*.55; x0, x1 = int(round(cx - half)), int(round(cx + half))
        for x in range(x0, x1 + 1): im[y, x] = col('leather', 1 if y < 54 else 3 if x < cx - half*.35 else 2 if x < cx + half*.35 else 1)
        if y > 54 and y % 5 == 2: im[y, x0 + 3:x0 + 5] = col('leather', 1)
    im[on] = LUT[R[ramp], lv[on]]; solid = im[..., 3] > 0; out = np.zeros((h, w), bool)
    for dd in N4: out |= shift(solid, *dd, False) & ~solid
    im[out] = col(ramp, 0); im[out & (Y > 56)] = col('leather', 0); return im

def details():
    out = {}
    def sprite(rows, key):
        im = new(); h = len(rows); w = max(map(len, rows)); ox, oy = (T - w)//2, (T - h)//2
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                if c != ' ' and c != '.': im[oy+y, ox+x] = col(*key[c])
        return im
    k = {'g': ('leaf', 2), 'G': ('leaf', 3), 'd': ('turf', 0), 'w': ('white', 3), 'y': ('amber', 4), 'r': ('coat', 3), 'p': ('gloom', 3), 's': ('stone', 2), 'S': ('stone', 4), 'm': ('stone', 3), 'k': ('stone', 1),
         'l': ('leaf', 3), 'L': ('leaf', 4), 'D': ('leaf', 1), 'b': ('marsh', 0), 'e': ('grass', 3), 'E': ('grass', 4), 'n': ('grass', 1), 'B': ('leather', 2), 'C': ('leather', 3), 'o': ('coat', 4)}
    out['flowers'] = sprite(["  w          p     ", " wyw        pyp    ", "  w   r      p     ", "  g  ryr    Gg     ", " Gg   r     gd  w  ", "  d   g        wyw ", "     Gg    w    w  ", "      d   wyw   g  ", "  p        w   Gg  ", " pyp       g    d  ", "  p       Gd       ", "  g                ", " Gd                "], k)
    out['stones'] = sprite(["            mmS     ", "           mSSmms   ", "   mm      mmmmsk   ", "  mSSms    smmskk   ", " mSmmmsk   kskkkd   ", " smmmskk    dddd    ", " kskskkk            ", "  ddddd      ms     ", "            mSsk    ", "             kkd    "], k)
    out['lily'] = sprite(["     llll            ", "   llLLLlll          ", "  lLLLlllDll         ", "  lLllllD bl    lll  ", "  llllllllll   lLLll ", "   Dllllll    lLlDl b", "    DDDDD  o  llllll ", "  bbbb    oyo  DDDD  ", "          DoD bbb    "], k)
    out['steps'] = sprite(["  bmmmb        bmmb  ", " bmSSSmb      bmSSmb ", " mSSSSSm      mSSSSm ", " mSSSmmk      mSSmmk ", " bkmmkkb      bkmkkb ", "  bbbbb        bbbb  ", "                     ", "       bmmmmb        ", "      bmSSSSmb       ", "      mSSSSSSm    bmb", "  bmb mSSSmmmk   bmSm", " bmSm bkmmmkkb   bkkb", " bkkb  bbbbbb     bb ", "  bb                 "], k)
    out['reeds'] = sprite(["       C            ", "   C   B    C       ", "   B   B e  B       ", "   B e B e  B   e   ", " e B e n e  B  e    ", " e n E n E en  e  e ", "  en E nEe en eE  e ", "  En EnnE  En eE e  ", "  EnnEnn EeEn E En  ", "   nnEnnnEnnnnE En  ", "   nnnnn nnnnnnnn   ", "    bbbbbbbbbbbb    "], k)
    return out

if __name__ == '__main__':
    dst = sys.argv[1]; rows = [np.concatenate([grass(s) for s in range(16)], 1), np.concatenate([path(m) for m in range(16)], 1), np.concatenate([tall(m) for m in range(16)], 1)]
    rows += [np.concatenate([water(m, t) for m in range(16)], 1) for t in range(4)]
    rows += [np.concatenate([path(15, v) for v in range(16)], 1)] + [np.concatenate([water(15, t, v) for v in range(16)], 1) for t in range(4)]; det = details(); d = np.zeros((T, T*16, 4), np.uint8)
    for i, n in enumerate(('flowers', 'stones', 'lily', 'reeds', 'steps')): d[:, i*T:(i+1)*T] = det[n]
    Image.fromarray(np.concatenate(rows + [d], 0)).save(dst + '/tiles.png', optimize=True)
    Image.fromarray(tree(3, 'leaf')).save(dst + '/oak.png'); Image.fromarray(tree(8, 'amber')).save(dst + '/maple.png')
