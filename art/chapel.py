"""Chapter 2: tiles and battle backdrop for the drowned chapel. art/chapel.py <dst>
Same sheet layout as terrain.py, plus wall tops (row 13) and wall faces (row 14)."""
import numpy as np, random, sys
from PIL import Image
from pixelize import LUT, shift, N4
from terrain import T, R, col, new, corners, tile_noise, xx, yy
from backdrop import BAY, W, H, X, Y, ridge
xi, yi = xx.astype(int), yy.astype(int)
def slab(im, x0, y0, x1, y1, r, base, ramp='far'):
    l = base + r.choice((0, 0, 0, 1, -1)); im[y0:y1, x0:x1] = col(ramp, l); im[y0, x0:x1-1] = col(ramp, min(l + 1, 4)); im[y0:y1-1, x0] = col(ramp, min(l + 1, 4)); im[y1-1, x0:x1] = col(ramp, l - 1); im[y0:y1, x1-1] = col(ramp, l - 1)
    for _ in range(r.randint(0, 3)): x, y = r.randint(x0 + 2, x1 - 3), r.randint(y0 + 2, y1 - 3); im[y, x:x + r.randint(1, 3)] = col(ramp, max(l - 1, 0))
    if r.random() < .22:      # a crack running through
        x, y = r.randint(x0 + 3, x1 - 4), y0 + 1
        while y < y1 - 1: im[y, x] = col(ramp, max(l - 2, 0)); y += 1; x = min(max(x + r.choice((-1, 0, 0, 1)), x0 + 1), x1 - 2)
def flag(seed):
    r = random.Random(seed + 40); im = new(); im[:] = col('far', 0); cuts = r.choice((((0, 0, 16, 16), (16, 0, 32, 16), (0, 16, 32, 32)), ((0, 0, 32, 16), (0, 16, 16, 32), (16, 16, 32, 32)), ((0, 0, 16, 32), (16, 0, 32, 16), (16, 16, 32, 32)), ((0, 0, 16, 16), (16, 0, 32, 16), (0, 16, 16, 32), (16, 16, 32, 32)), ((0, 0, 32, 32),)))
    for x0, y0, x1, y1 in cuts: slab(im, x0, y0, x1 , y1, r, 2)
    if r.random() < .3:
        for _ in range(5): x, y = r.randint(2, 28), r.randint(2, 28); im[y, x:x+2] = col('turf', 1); im[y+1, x] = col('turf', 0)
    return im
def mosaic(m, var=0):
    """Worn processional walk: small red tesserae with a brass edge."""
    f = corners(m) - .5 + tile_noise(5)*.03; ins = f > 0; im = new(); r = random.Random(9 + var); cell = np.array([[r.random() for _ in range(9)] for _ in range(9)])
    c = cell[yi//4 % 8, xi//4 % 8]; l = np.where((xi//4 + yi//4) % 2 == 0, 2, 1) + (c > .86) - (c < .10); im[ins] = LUT[R['tile'], l.clip(0, 4)][ins]; im[ins & ((xi % 4 == 3) | (yi % 4 == 3))] = col('tile', 0); im[ins & (c > .955)] = col('stone', 1)
    dia = ((xi % 16 - 8)**2 + (yi % 16 - 8)**2 < 9) & (xi//16 == yi//16); im[ins & dia] = col('brass', 1); im[ins & (abs(xi % 16 - 8) + abs(yi % 16 - 8) < 2) & dia] = col('brass', 2)
    edge = np.zeros_like(ins)
    for d in N4: edge |= ins & ~shift(ins, *d, True)
    e2 = np.zeros_like(ins)
    for d in N4: e2 |= ins & ~edge & shift(edge, *d, False)
    im[e2] = col('brass', 1); im[e2 & ((xi + yi) % 5 == 0)] = col('brass', 2); im[edge] = col('far', 0); return im
def rubble(m):
    f = corners(m) + tile_noise(31)*.16 - .5; im = new(); r = random.Random(17); im[f > .06] = col('far', 1)
    for x, y, a in sorted([(r.randint(2, 29), r.randint(4, 30), r.choice((3, 4, 4, 5, 6))) for _ in range(26)], key=lambda q: q[1]):
        if f[min(y, 31), min(x, 31)] <= .04: continue
        w, h = a, max(2, int(a*.75)); b = r.choice(('stone', 'stone', 'stone', 'roof', 'tile')); X0, Y0 = max(x - w//2, 0), max(y - h, 0); X1, Y1 = min(X0 + w, 32), min(Y0 + h, 32)
        im[max(Y0-1, 0):min(Y1+1, 32), max(X0-1, 0):min(X1+1, 32)] = col('far', 0); im[Y0:Y1, X0:X1] = col(b, 2); im[Y0, X0:X1-1] = col(b, 3); im[Y0:Y0+1, X0:X0+2] = col(b, 4); im[Y1-1:Y1, X0:X1] = col(b, 1)
    return im
def flood(m, t, var=0):
    f = corners(m) - .5; ins = f > 0; im = new(); im[ins] = col('marsh', 1); deep = f + tile_noise(41)*.10; im[ins & (deep > .30)] = col('marsh', 0); g = ins & (yi % 16 == 0); im[g & (deep < .42)] = col('marsh', 0)
    if m == 15:
        r = random.Random(90 + var)
        for _ in range(r.choice((1, 2, 2))):
            x, y, n = r.randint(3, 17), r.randint(3, 28), r.randint(5, 10); st = (t + r.randint(0, 3)) % 4; x += st//2; im[y, x:x+n] = col('marsh', 1); im[y-1, x+1:x+n-2] = col('marsh', 2 if st else 1)
            if st == 1: im[y-1, x+2:x+5] = col('marsh', 3)
            if r.random() < .3: im[y, x+1:x+4] = col('flame', 1 if st % 2 else 2)
    face = np.zeros_like(ins)
    for d in range(1, 8): face |= ins & ~shift(ins, d, 0, True)
    im[face] = col('stone', 1); im[face & ~shift(ins, 1, 0, True)] = col('stone', 2); im[face & (xi % 9 == 4)] = col('stone', 0); im[face & ~shift(ins, 4, 0, True) & shift(ins, 3, 0, False)] = col('stone', 0)
    foam = ins & ~face & shift(face, 1, 0, False); im[foam] = col('marsh', 3); im[foam & ((xi + t*2) % 7 < 3)] = col('marsh', 4)
    lip = np.zeros_like(ins)
    for d in N4: lip |= ~ins & shift(ins, *d, False)
    im[lip] = col('stone', 3); side = ins & ~face & (~shift(ins, 0, 1, True) | ~shift(ins, 0, -1, True) | ~shift(ins, -1, 0, True)); im[side] = col('marsh', 3 if t % 2 else 2); return im
def walltop(m):
    q = [(m >> i) & 1 for i in range(4)]; half = T//2; ins = np.zeros((T, T), bool); ins[:half, :half], ins[:half, half:], ins[half:, :half], ins[half:, half:] = [bool(b) for b in q]; im = new(); im[ins] = col('robe', 0); n = tile_noise(8); im[ins & (n > .45)] = col('robe', 1)
    e = np.zeros_like(ins); prev = ins.copy()
    for k, c in enumerate((('stone', 0), ('stone', 3), ('stone', 2), ('stone', 1), ('ink', 0))):
        e = np.zeros_like(ins)
        for d in ((0,1),(0,-1),(1,0),(-1,0),(1,1),(1,-1),(-1,1),(-1,-1)): e |= prev & ~shift(prev, *d, True)
        im[e] = col(*c); im[e & ((xi % 11 == 5) | (yi % 11 == 5))] = col(c[0], max(c[1] - 1, 0)); prev &= ~e
    return im
def wallface(var):
    r = random.Random(200 + var); im = new(); im[:] = col('stone', 0); 
    for j, (y0, y1) in enumerate(((5, 11), (11, 18), (18, 25), (25, 30))):
        x = -(8 if j % 2 else 0)
        while x < 32:
            w = 16; l = 1 + (r.random() < .28); a, b = max(x, 0), min(x + w - 1, 32); im[y0:y1-1, a:b] = col('stone', l); im[y0, a:b] = col('stone', l + 1); 
            if r.random() < .3: im[y1-3:y1-1, a:min(a + r.randint(3, 8), b)] = col('turf', 0 if j < 3 else 1)
            x += w
    im[0:2] = col('stone', 3); im[2:4] = col('stone', 2); im[4] = col('ink', 0); im[30:] = col('ink', 0); k = var % 8
    if k == 3:      # lancet window onto the night
        for y in range(6, 26):
            hw = 6 if y > 11 else int((6*6 - (11 - y)**2*1.0)**.5) if (11 - y) <= 6 else 0
            if hw > 0: im[y, 16-hw-1:16+hw+1] = col('stone', 3); im[y, 16-hw:16+hw] = col('mist', 0 if y > 18 else 1); im[y, 16-hw:16-hw+2] = col('mist', 2)
        im[7:26, 15:17] = col('stone', 0); im[15, 10:22] = col('stone', 0); im[25:27, 8:24] = col('stone', 3)
    if k == 5:      # torn banner
        for x in range(10, 22): h = 24 - (x*7 % 5) - (3 if x in (15, 16) else 0); im[6:h, x] = col('coat', 2 if x % 5 else 1); im[6, x] = col('brass', 3)
        im[10:18, 14:18] = col('brass', 2); im[12:16, 15:17] = col('coat', 1)
    if k == 6:      # candle niche
        im[11:25, 11:21] = col('ink', 0); im[10, 12:20] = col('stone', 3); im[18:25, 13:15] = col('linen', 3); im[20:25, 17:19] = col('linen', 2); im[14:18, 13:15] = col('gloom', 3); im[17:20, 17:19] = col('gloom', 2); im[25, 10:22] = col('stone', 3)
    return im
def details():
    def spr(rows, key):
        im = new(); h, w = len(rows), max(map(len, rows)); ox, oy = (T - w)//2, (T - h)//2
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                if c not in ' .': im[oy+y, ox+x] = col(*key[c])
        return im
    k = {'w': ('linen', 4), 'W': ('linen', 3), 'v': ('linen', 2), 'x': ('linen', 1), 'p': ('gloom', 3), 'P': ('gloom', 4), 'k': ('ink', 0), 'b': ('marsh', 0), 's': ('stone', 2), 'S': ('stone', 3), 'm': ('stone', 1), 'd': ('far', 0), 'L': ('stone', 4), 'M': ('marsh', 1), 'n': ('marsh', 2), 'N': ('marsh', 3)}
    o = {'candles': spr(["   p              ", "   P       p      ", "   w   p   P      ", "  kWv  P   w  p   ", "  kWv  w  kWv P   ", "  kWv kWv kWv w   ", " dkWvdkWvdkWvkWvd ", " xWWWvxWWvxWWWWvx ", "  xxxxxxxxxxxxxx  "], k),
         'bricks': spr(["          mSSSm    ", "   mSSm   mssssk   ", "   msssk  mssssk   ", "   mssk    kkkk    ", "    kk             ", "       mSSSSm      ", "       mssssSk     ", "       mssssk   ms ", "        kkkk    kk "], k),
         'pages': spr(["    bbbb           ", "   bwwwwb          ", "  bwwxxwb    bbb   ", "  bwxxwWb   bwwwb  ", "   bwwWb   bwxxwb  ", "    bbb     bwwWb  ", "        bb   bbb   ", "       bwwb        ", "      bwxWb        ", "       bbb         "], k),
         'puddle': spr(["       NNNNN       ", "    NNnnnnnnNN     ", "   NnnMMMMMnnnN    ", "  NnMMMMMMMMMnnN   ", "   nnMMMMMMMnn     ", "     nnnnnnn    NN ", "              NnMnN", "               nnn "], k),
         'slabs': spr(["  dddddddd   ddddddd ", " dSLLLLLSd  dSLLLSd  ", " dSsssssmd  dSsssmd  ", " dSsssssmd  dSsssmd  ", " dSsssssmd  dmmmmmd  ", " dmmmmmmmd   ddddd   ", "  ddddddd            ", "       ddddddddd     ", "      dSLLLLLLSd  dd ", "      dSssssssmd dSSd", "      dSssssssmd dsmd", "      dmmmmmmmmd  dd ", "       dddddddd      "], k)}
    return [o[n] for n in ('candles', 'bricks', 'pages', 'puddle', 'slabs')]

def scene(dst):
    rnd = random.Random(4); im = np.zeros((H, W, 4), np.uint8); xw, yw = X.astype(int), Y.astype(int)
    # block wall, darkening upward
    v = np.clip(Y/128*2.1 + .1, 0, 2.9); st = (v.astype(int) + ((v % 1) > BAY)).clip(0, 3); im[:] = LUT[R['robe'], st]; off = (yw//11 % 2)*11
    joint = (yw % 11 == 0) | ((xw + off) % 22 == 0); im[joint] = LUT[R['robe'], (st - 1).clip(0)][joint]; im[(yw % 11 == 1) & ~joint & (BAY > .55)] = LUT[R['robe'], (st + 1).clip(0, 3)][(yw % 11 == 1) & ~joint & (BAY > .55)]
    # pointed windows with the moon behind
    for i, cx in enumerate(range(40, W, 80)):
        broken = i in (2, 5)
        for y in range(14, 96):
            hw = 20 if y > 44 else (max(0, 20*20*2.6 - (44 - y)**2*1.18))**.5/1.61
            hw = int(min(hw, 20))
            if hw < 1: continue
            a, b = cx - hw, cx + hw; im[y, max(a-3, 0):b+3] = col('stone', 1); im[y, max(a-3, 0):max(a-1, 0)] = col('stone', 2); s = np.arange(max(a, 0), min(b, W)); q = np.clip((y - 10)/86*3.2, 0, 3.4); l = (int(q) + ((q % 1) > BAY[y, s])).clip(0, 3); im[y, s] = LUT[R['far'], l]
        im[96:100, cx-25:cx+25] = col('stone', 2); im[96, cx-25:cx+25] = col('stone', 3); im[100:102, cx-23:cx+23] = col('ink', 0)
        for _ in range(7): x, y = cx + rnd.randint(-15, 15), rnd.randint(28, 60); im[y, x] = col('white', rnd.choice((0, 1, 3)))
        if not broken:
            im[22:96, cx-1:cx+1] = col('stone', 0); 
            for y in (52, 74): im[y:y+2, cx-20:cx+20] = col('stone', 0)
        else:
            im[60:96, cx-1:cx+1] = col('stone', 0); im[74:76, cx-20:cx-3] = col('stone', 0)
    mx, my = 280, 44; d = np.hypot(X - mx, Y - my); glass = np.zeros((H, W), bool); glass[24:80, 262:298] = True; far = np.zeros((H, W), bool)
    for l in range(5): far |= (im[..., :3] == LUT[R['far'], l][:3]).all(-1)
    im[far & (d < 26 + BAY*10) & (BAY > .35)] = col('far', 4); im[far & (d < 11)] = col('white', 3); im[far & (np.hypot(X - mx + 3, Y - my - 2) < 4)] = col('white', 2)
    # clustered columns between the windows
    for cx in range(0, W + 1, 80):
        for o, w, l0 in ((0, 9, 1),):
            u = (X - cx)/w; m = (np.abs(u) < 1) & (Y > 12) & (Y < 126); sh = np.clip(2.5 - u*1.7 - np.abs(u)**3*1.3, 0, 3.4); q = (sh.astype(int) + ((sh % 1) > BAY)).clip(0, 3); rib = (np.abs(np.abs(u) - .38) < .09); im[m] = LUT[R['stone'], q][m]; im[m & rib] = LUT[R['stone'], (q - 1).clip(0)][m & rib]
        for y0, y1, w in ((10, 18, 14), (18, 21, 11), (114, 119, 11), (119, 128, 14)):
            a, b = max(cx - w, 0), min(cx + w, W); im[y0:y1, a:b] = col('stone', 1); im[y0, a:b] = col('stone', 3); im[y0+1:y1, a:min(a + w, W)] = col('stone', 2); im[y1-1, a:b] = col('stone', 0)
    for x in range(W):      # ribs of the vault
        k = abs((x % 80) - 40)/40; y = int(12 - 12*(1 - k*k)); im[0:max(y + 1, 0), x] = col('robe', 0); im[max(y, 0):y+3, x] = col('stone', 1); im[max(y, 0), x] = col('stone', 2)
    # brackets of cold candles
    for cx in (120, 200, 360, 440, 40, 520):
        im[104:107, cx-14:cx+14] = col('brass', 1); im[104, cx-14:cx+14] = col('brass', 3)
        for i in range(5): x = cx - 11 + i*5; h = 4 + (i*3 + cx//40) % 5; im[104-h:104, x:x+3] = col('linen', 2); im[104-h:104, x] = col('linen', 3); im[104-h-4:104-h, x+1] = col('gloom', 3); im[104-h-2:104-h, x:x+3] = col('gloom', 3); im[104-h-2, x+1] = col('gloom', 4)
    # flood: the windows stand in it upside down
    a0, a1 = 112, 128; ref = im[2*a0-a1-20:a0-20][::-1].copy(); lum = ref[..., :3].astype(int).sum(-1)/3; l = np.digitize(lum, (45, 70, 110, 170)); im[a0:a1] = LUT[R['marsh'], np.clip(l, 0, 4)]; im[a0] = col('marsh', 3); im[a0-1] = col('ink', 0)
    for _ in range(110): y = rnd.randrange(a0 + 1, a1); n = 3 + (y - a0)//2 + rnd.randrange(6); x = rnd.randrange(W - n); im[y, x:x+n] = col('marsh', rnd.choice((0, 1, 1, 2, 3)))
    for y in range(a0 + 1, a1): n = 2 + (y*7 % 6); im[y, 280-n:280+n] = col('white', 1 if y % 2 else 0)
    # near floor: lip, flagstones in perspective, mosaic walk
    im[128:130] = col('stone', 3); im[130:133] = col('stone', 1); im[133] = col('ink', 0)
    for y0, y1, w in ((134, 138, 26), (138, 143, 30), (160, 166, 42), (166, 173, 50), (173, 176, 56)):
        for i, x in enumerate(range(-((y0*7) % w), W, w)): l = 2 if rnd.random() < .7 else 1; a, b = max(x, 0), min(x + w - 1, W); im[y0:y1-1, a:b] = col('far', l); im[y0, a:b] = col('far', l + 1); im[y1-1, max(x, 0):min(x + w, W)] = col('far', 0); im[y0:y1, max(b - 1, 0):b] = col('far', 0)
    m = np.concatenate([mosaic(15, v % 16) for v in range(W//T + 1)], 1)[:, :W]; im[143:160] = m[:17]; im[143] = col('ink', 0); im[144] = col('brass', 1); im[158] = col('brass', 1); im[159] = col('ink', 0); im[144, ::5] = col('brass', 3); im[158, 2::5] = col('brass', 3)
    # tumbled pews close by, in shadow
    for x0, s in ((-10, 1), (468, -1)):
        for i in range(100):
            x = x0 + i; h = int(10 + 7*np.sin(i*.07) + (i % 25 < 4)*7)
            if 0 <= x < W: im[H-h:, x] = col('robe', 0); im[H-h, x] = col('leather', 1)
    d = details()
    for x, n in ((150, 1), (236, 0), (330, 1), (416, 0), (300, 3)): s = d[n]; y = 146; q = s[..., 3] > 0; im[y:y+T-2, x:x+T][q[:T-2]] = s[:T-2][q[:T-2]]
    Image.fromarray(im).save(dst + '/battle_bg2.png', optimize=True)
if __name__ == '__main__':
    dst = sys.argv[1]; cat = lambda f, n=16: np.concatenate([f(i) for i in range(n)], 1); det = np.zeros((T, T*16, 4), np.uint8)
    for i, a in enumerate(details()): det[:, i*T:(i+1)*T] = a
    rows = [cat(flag), cat(mosaic), cat(rubble)] + [cat(lambda m: flood(m, t)) for t in range(4)] + [cat(lambda v: mosaic(15, v))] + [cat(lambda v: flood(15, t, v)) for t in range(4)] + [det, cat(walltop), cat(wallface)]
    Image.fromarray(np.concatenate(rows, 0)).save(dst + '/tiles2.png', optimize=True); scene(dst)
