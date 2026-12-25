"""Chapters 3 to 8: ground sheets and battle backdrops. python3 art/places.py <dst> [village shore orchard mine hall crown]
Sheet layout is the one of chapel.py. Every tile is painted on a canvas PAD pixels wider than itself, with the corner field
carried on past its rim, and everything that crosses a rim is decided by the corners of that rim alone. So neighbours agree."""
import numpy as np, random, sys
from PIL import Image
from pixelize import LUT, shift, N4
from terrain import T, R
from backdrop import BAY, W, H, X, Y, ridge
PAD = 16; D = T + 2*PAD; gy, gx = np.mgrid[-PAD:T+PAD, -PAD:T+PAD]; N8 = N4 + ((1, 1), (1, -1), (-1, 1), (-1, -1)); INK = 'ink0'
c = lambda s: LUT[R[s[:-1]], int(s[-1])]                     # 'turf2' -> colour
cs = lambda s: np.array([c(q) for q in s.split()])
flat = lambda s: np.tile(c(s), (D, D, 1)).astype(np.uint8)
new = lambda h=D, w=D: np.zeros((h, w, 4), np.uint8)
cut = lambda a: a[PAD:PAD+T, PAD:PAD+T]
smooth = lambda u: u*u*(3 - 2*u)
_e = smooth(np.clip((np.minimum((gx % T) + .5, T - (gx % T) - .5) - 1)/7, 0, 1))*smooth(np.clip((np.minimum((gy % T) + .5, T - (gy % T) - .5) - 1)/7, 0, 1))
inside = (gx % T > 0) & (gx % T < T - 1) & (gy % T > 0) & (gy % T < T - 1)

# ---------------------------------------------------------------- fields
def wave(seed, waves=((1, .5), (2, .32), (3, .22), (5, .12)), kx=1, ky=1):
    """Noise that repeats every tile, about -1 to 1. kx/ky stretch it."""
    r = np.random.default_rng(seed); n = np.zeros((D, D))
    for f, a in waves:
        for fx, fy in ((f, 0), (0, f), (f, f), (f, -f)): n += a*np.cos(2*np.pi*(fx*kx*gx + fy*ky*gy)/T + r.uniform(0, 6.28))*.5
    return n/1.2
def varied(seed, v, *a, **k): return wave(seed, *a, **k)*(1 - _e) + wave(seed*37 + v + 900, *a, **k)*_e     # same at the rim, its own inside
def at(m, x, y):
    p, q, r, s = [(m >> i) & 1 for i in range(4)]; u, v = smooth(np.clip((np.asarray(x) + .5)/T, 0, 1)), smooth(np.clip((np.asarray(y) + .5)/T, 0, 1)); return (p*(1-u) + q*u)*(1-v) + (r*(1-u) + s*u)*v
def field(m): return at(m, gx, gy)
def depth(ins, n):
    """1 at the rim of a region, 2 one step in, ... up to n+1."""
    d = ins.astype(int); cur = ins.copy()
    for i in range(n):
        e = cur.copy()
        for q in (N4 if i % 2 else N8): e &= shift(cur, *q, True)
        cur = e; d += cur
    return d
def grow(a, ds=N4):
    o = a.copy()
    for q in ds: o |= shift(a, *q, False)
    return o
def below(ins, n):          # rows of a region that lie within n px under its upper rim: 1 .. n, 0 further down
    o = np.zeros(ins.shape, int)
    for d in range(n, 0, -1): o[ins & ~shift(ins, d, 0, True)] = d
    return o
def quad(m, wob=None):
    """The hard quarters of a wall top; wob = how far its rim may spill outwards."""
    q = [(m >> i) & 1 for i in range(4)]; h = T//2; a = b = e = f = np.zeros((D, D)) if wob is None else None
    if wob is not None: a, b, e, f = [np.round((wave(wob + i, ((2, .6), (3, .5), (5, .4)), kx=k, ky=1-k) + .7)*1.7).clip(0, 4) for i, k in enumerate((0, 0, 1, 1))]
    o = np.zeros((D, D), bool); L, R_, U, B = gx < h + a, gx >= h - b, gy < h + e, gy >= h - f
    for bit, z in zip(q, (L & U, R_ & U, L & B, R_ & B)): o |= z & bool(bit)
    return o

class Cells:
    """Stones, facets and planks: a jittered grid of sites that repeats every tile."""
    def __init__(s, seed, nx, ny, jit=.3, sx=1., sy=1., stagger=.5):
        r = np.random.default_rng(seed); j, i = np.mgrid[0:ny, 0:nx]; s.n = nx*ny; w, h = T/nx, T/ny; s.w, s.h = w, h
        x = ((i + .5 + (j % 2)*stagger - stagger/2 + r.uniform(-jit, jit, i.shape))*w).ravel(); y = ((j + .5 + r.uniform(-jit, jit, i.shape))*h).ravel(); x, y = x % T, y % T
        s.x = np.concatenate([x + a*T for a in (-1, 0, 1) for b in (-1, 0, 1)]); s.y = np.concatenate([y + b*T for a in (-1, 0, 1) for b in (-1, 0, 1)])
        d = np.sqrt(((gx[..., None] - s.x)*sx)**2 + ((gy[..., None] - s.y)*sy)**2); o = np.argsort(d, -1)[..., :2]; s.k = o[..., 0]; q = np.take_along_axis(d, o, -1); s.gap = q[..., 1] - q[..., 0]
        s.b = s.k % s.n; s.dx, s.dy = gx - s.x[s.k], gy - s.y[s.k]; mid = s.k//s.n == 4; far = ~((gx > 0) & (gx < T-1) & (gy > 0) & (gy < T-1)); s.free = np.array([not (far & mid & (s.b == i)).any() for i in range(s.n)])
        s.rand = lambda seed, v=0: np.where(s.free, np.random.default_rng([seed, v]).random(s.n), np.random.default_rng([seed, 999]).random(s.n))[s.b]
    def seen(s, m, amp=.0, seed=1, over=0.):
        """Whole stones only: a stone that crosses the rim asks the rim."""
        X_, Y_ = s.x.copy(), s.y.copy(); hw, hh = s.w*.8, s.h*.8
        for q, h in ((X_, hw), (Y_, hh)): t = np.floor(q/T)*T; l = q - t; q[:] = np.where(l < h, t - 1, np.where(l > T - h, t + T + 1, q))
        r = np.random.default_rng(seed).uniform(-1, 1, s.n); return (at(m, X_, Y_) + np.tile(r, 9)*amp*(np.abs(at(m, X_, Y_) - .5) < .49) - .5 + over > 0)[s.k]

# ---------------------------------------------------------------- little drawings
def art(rows, key):
    im = new(len(rows), max(map(len, rows)))
    for y, row in enumerate(rows):
        for x, q in enumerate(row):
            if q not in ' .': im[y, x] = c(key[q])
    return im
def put(im, s, x, y):          # x = middle, y = lowest row
    h, w = s.shape[:2]; x0, y0 = int(x) - w//2, int(y) - h + 1; a, b, e, f = max(-x0, 0), max(-y0, 0), min(w, im.shape[1] - x0), min(h, im.shape[0] - y0)
    if e > a and f > b: q = s[b:f, a:e]; o = q[..., 3] > 0; im[y0+b:y0+f, x0+a:x0+e][o] = q[o]
def scatter(im, m, things, over=0.):
    """things = (x, y, drawing). Anything that would cross a rim appears only if that rim says so."""
    z = []
    for x, y, s in things:
        h, w = s.shape[:2]; l, r, u, d = x - w//2 <= 0, x + (w - 1)//2 >= T - 1, y - h + 1 <= 0, y >= T - 1
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                X_ = a*T + (-1 if l else T + 1 if r else x); Y_ = b*T + (-1 if u else T + 1 if d else y)
                if at(m, X_, Y_) - .5 + over > 0: z.append((y + b*T, x + a*T, s))
    for y, x, s in sorted(z, key=lambda q: q[:2]): put(im, s, x + PAD, y + PAD)
def rows_of(nx, ny, seed, jx=2, jy=2, x0=0, y0=0):
    r = random.Random(seed); return [((x0 + int((i + .5*(j % 2) + .25)*T/nx) + r.randint(-jx, jx)) % T, (y0 + int((j + .5)*T/ny) + r.randint(-jy, jy)) % T) for j in range(ny) for i in range(nx)]
def tuft(seed, n, lo, hi, tones, spread=.9, base=None, head=None):
    """Fan of bent blades; tones run root to tip."""
    r = random.Random(seed); im = new(20, 21); t = tones.split()
    for i in range(n):
        a = spread*(2*(i + .5)/n - 1) + r.uniform(-.12, .12); h = r.randint(lo, hi)*(1 - .35*abs(a)); x = 10 + a*2.2; k = r.choice((0, 0, 1))
        for q in range(int(h)):
            u = q/h; X_, Y_ = int(round(x + a*7*u*u + a*2*u)), 19 - q
            if 0 <= X_ < 21 and Y_ >= 0: im[Y_, X_] = c(t[min(int(u*len(t)) + k, len(t) - 1)])
        if head and i % 2 == 0 and Y_ > 0: im[Y_-1:Y_+1, X_] = c(head)
    if base: im[19, 7:14] = c(base)
    w = np.nonzero(im[..., 3].any(0))[0]; e = max(10 - w[0], w[-1] - 10); hh = np.nonzero(im[..., 3].any(1))[0][0]; return im[hh:, 10-e:11+e]
def splat(tone_hi, tone, tone_lo, r, seed):
    """A flat round drop with a lit rim."""
    n = 2*r + 3; y, x = np.mgrid[0:n, 0:n] - n//2; q = random.Random(seed); a = q.uniform(0, 6); d = np.hypot(x, y*1.45) - r*(.80 + .2*np.sin(np.arctan2(y, x)*3 + a)); im = new(n, n); im[d < .8] = c(tone_lo); im[shift(d < .5, 0, 0)] = c(tone); im[(d < -.2) & (x + y < -r*.5)] = c(tone_hi); return im
def face_canvas(tone): im = np.tile(c(tone), (T, T, 1)).astype(np.uint8); return im, im
def rect(im, x0, y0, x1, y1, tone):
    h, w = im.shape[:2]; im[max(y0, 0):max(min(y1, h), 0), max(x0, 0):max(min(x1, w), 0)] = c(tone)
def line(im, x0, y0, x1, y1, tone, w=1):
    n = int(max(abs(x1 - x0), abs(y1 - y0), 1)*1.5) + 1
    for i in range(n + 1): x, y = x0 + (x1 - x0)*i/n, y0 + (y1 - y0)*i/n; rect(im, int(round(x)), int(round(y)), int(round(x)) + w, int(round(y)) + 1, tone)
def rim(im, ins, tones, dark):
    """Raised rim of a wall top, outermost first: lit on its left and upper sides."""
    d = depth(ins, len(tones) + 1); lit = np.zeros_like(ins); k = len(tones)
    lit = ~shift(ins, k, 0, True) | ~shift(ins, 0, k, True)
    for i, (hi, lo) in enumerate(tones): e = d == i + 1; im[e] = c(lo); im[e & lit] = c(hi)
    im[d == k + 1] = c(dark); return d

# ================================================================ 3 village: crooked streets round a canal
COB = Cells(5, 5, 6, .26, 1, 1.2); SLATE = Cells(31, 4, 5, .10, .8, 1.3)
def v_base(v):
    n = varied(77, v); im = flat('turf1'); im[n < -.34] = c('turf0'); im[n > .46] = c('turf2'); r = random.Random(300 + v)
    for _ in range(6):
        x, y = r.randint(4, 26) + PAD, r.randint(5, 27) + PAD; t = r.choice(('turf2', 'turf2', 'turf3')); im[y+1, x-1:x+3] = c('turf0')
        for dx, dy in r.choice((((0, 0), (0, -1), (-1, -2), (2, 0), (2, -1)), ((0, 0), (1, 0), (1, -1), (-1, -1)), ((0, 0), (0, -1), (2, 0), (3, -1)))): im[y+dy, x+dx] = c(t)
    for _ in range(3): x, y = r.randint(3, 28) + PAD, r.randint(3, 28) + PAD; im[y, x] = c('grass1')
    return cut(im)
def v_path(m, v=0):
    on = COB.seen(m, .16, 2); joint = COB.gap < 1.35; h = COB.rand(4, v); q = COB.rand(9, v); l = -(COB.dx*.55 + COB.dy*.95)/2.9 + (h - .5)*.7; k = np.digitize(l, (-.85, .55, 1.15)); im = new()
    a, b, e = cs('tallow0 earth1 earth1 leather2'), cs('umber1 leather2 leather2 tan1'), cs('ash0 raven3 raven3 ash1'); t = np.where((q < .5)[..., None], a[k], np.where((q < .78)[..., None], b[k], e[k]))
    im[on] = t[on]; im[on & joint] = c('leather0'); im[on & (h > .90) & (np.abs(COB.dx + 1) < 1.2) & (np.abs(COB.dy + 1) < .8)] = c('tan2')       # wet stones catch the lamps
    o = grow(on) & ~on; im[o] = c('umber0'); im[shift(o, 1, 0, False) & ~on & ~o] = c('turf0'); return cut(im)
VK = {'g': 'leaf2', 'G': 'leaf3', 'd': 'leaf1', 'D': 'leaf0', 'k': 'kelp3', 'K': 'kelp4', 'p': 'plum3', 'P': 'plum4', 'q': 'plum2', 'r': 'coat3', 'R': 'coat4', 's': 'coat2', 'w': 'bone3', 'W': 'bone4', 'y': 'amber3', 'b': 'leather2', 'B': 'leather3', 'h': 'hair2'}
GLOVE = art(["   p   ", "  pP   ", "   pp  ", "  qPp  ", "  pPqp ", "  qpp  ", "   Ppq ", "  qpp  ", "   g   ", " G g G ", "  Ggg G", " GgGgg ", " dgdgd ", "  ddd  "], VK)
MALLOW = art(["  r    ", " rRs   ", "  s g  ", "  g rR ", " Gg sr ", "  gg   ", " G gG  ", " gGgg G", "  dgGg ", " dgdgd ", "  ddd  "], VK)
LEAFY = art(["   k   k   ", " k kK kk k ", " kkgKkgKk  ", "k gkKgkKgkk", " kgkgkkgkg ", "dkgdkkgdgkd", " dgddgdgdd ", "  DdDDdDD  "], VK)
BEANS = art(["   B    ", "   B G  ", "  gBG   ", "  GBg   ", " G Bg G ", "  gBGg  ", "  GBg   ", " g BG   ", "  GBgG  ", " GgBg   ", "  gBGg  ", " ddBdd  "], VK)
THIST = art(["  P  ", " pPp ", " qpq ", "  k  ", "k k k", " kkk ", "  k  ", " dkd "], VK)
def v_tall(m):
    im = new(); f = field(m) + wave(31)*.10 - .5; s = f > .02; im[s] = c('leaf0'); im[s & (wave(12) > .2)] = c('leaf1'); im[grow(s) & ~s] = c('turf0'); p = rows_of(4, 6, 8, 1, 1, 0, 2); o = [LEAFY, GLOVE, LEAFY, BEANS, MALLOW, LEAFY, LEAFY, THIST, LEAFY, GLOVE, LEAFY, LEAFY]
    scatter(im, m, [(x, y, o[(i*5 + i//4) % 12]) for i, (x, y) in enumerate(p)]); return cut(im)
def quay(im, ins, lip, face, foot, h, course, joint):
    """Lip all round, a wall face under the northern lip. Returns the rows of open water."""
    b = below(ins, h); f = b > 0; im[f] = c(face[1]); im[f & (b % course == 0)] = c(face[0]); o = ((b - 1)//course % 2)*joint//2; im[f & ((gx + o) % joint == 0)] = c(face[0]); im[f & (b % course == 1)] = c(face[2]); im[f & (b > h - 2)] = c(foot); im[b == 1] = c(face[0])
    ed = grow(ins, N8) & ~ins; im[ed] = c(lip[0]); im[ed & (shift(ins, -1, 0, False) | shift(ins, 0, -1, False))] = c(lip[1]); im[ed & ((gx % joint == joint//2) & (gy % 8 != 7) & (shift(ins, -1, 0, False) | shift(ins, 1, 0, False)))] = c(lip[2]); return ins & ~f, f
def v_water(m, t, v=0):
    f = field(m) + wave(23, ((2, .5), (3, .4)))*.05 - .5; ins = f > 0; im = new(); im[ins] = c('water1'); im[ins & (f + varied(41, v)*.14 > .30)] = c('marsh0'); w, b = quay(im, ins, ('stone2', 'stone3', 'stone1'), ('tile0', 'tile1', 'tile2'), 'kelp1', 9, 4, 8)
    d = depth(w, 2); im[(d == 1) & w] = c('marsh2'); im[(d == 1) & shift(b, 1, 0, False)] = c('marsh3' if t % 2 else 'marsh2'); im[(d == 1) & shift(b, 1, 0, False) & ((gx + 2*t) % 8 < 3)] = c('marsh3')
    if m == 15:
        r = random.Random(60 + v)
        for _ in range(r.choice((1, 2, 2, 3))):
            x, y, n, st = r.randint(3, 17) + PAD, r.randint(4, 28) + PAD, r.randint(5, 10), (t + r.randint(0, 3)) % 4; x += st//2; im[y, x:x+n] = c('water1'); im[y-1, x+1:x+n-2] = c('marsh2' if st else 'water1')
            if st == 1: im[y-1, x+2:x+5] = c('marsh3')
        if v % 5 == 1:       # a window, broken up by the ripples
            for i in range(9): n = (3, 5, 4, 6, 3, 4, 2, 3, 1)[i]; x = PAD + 14 + ((i*3 + t) % 4) - n//2; im[PAD + 7 + i*2, x:x+n] = c('amber2' if i % 3 else 'amber3') if (i + t) % 5 else c('marsh2')
    return cut(im)
def v_top(m):
    ins = quad(m, 40); im = new(); im[ins] = c('roof0'); j = SLATE.gap < .9; q = SLATE.rand(3); im[ins & (q > .72)] = c('raven1'); im[ins & (SLATE.dy < -1.6) & ~j & (q > .35)] = c('roof1'); im[ins & (SLATE.dy > 2.0)] = c('ink2'); im[ins & j] = c(INK)
    rim(im, ins, (('leather1', 'leather0'), ('roof3', 'roof1'), ('roof2', 'roof1')), INK); return cut(im)
def v_face(v):
    im, _ = face_canvas('tallow1'); r = random.Random(410 + v); k = v % 8; n = cut(varied(8, v)); im[n > .30] = c('raven3'); im[n < -.45] = c('sand1')
    beam = lambda x0, y0, x1, y1, w=3: (line(im, x0 - 1, y0, x1 - 1, y1, 'leather0', w + 2), line(im, x0, y0, x1, y1, 'leather2', w), line(im, x0, y0, x1, y1, 'leather3', 1))
    def rail(y, h=3): rect(im, 0, y - 1, T, y + h + 1, 'leather0'); rect(im, 0, y, T, y + h, 'leather2'); rect(im, 0, y, T, y + 1, 'leather3')
    if v == 6: k = 1
    if k in (0, 5): beam(8, 7, 3, 25); beam(22, 25, 27, 7)
    if k in (1,): beam(4, 25, 28, 7)
    if k in (2,): beam(16, 6, 14, 26); beam(4, 25, 13, 16, 2)
    if k == 3:                 # lit, with someone's washing-up on the sill
        rect(im, 8, 8, 25, 23, 'leather0'); rect(im, 9, 9, 24, 21, 'flame2'); rect(im, 9, 9, 24, 16, 'flame3'); rect(im, 11, 10, 15, 14, 'flame4'); rect(im, 16, 9, 17, 21, 'leather1'); rect(im, 9, 15, 24, 16, 'leather1'); rect(im, 6, 21, 27, 23, 'leather3'); rect(im, 6, 23, 27, 24, 'leather0'); rect(im, 19, 18, 22, 21, 'leather1')
    if k == 4:                 # shuttered
        rect(im, 8, 8, 25, 23, 'leather0')
        for x in (9, 17): rect(im, x, 9, x + 7, 22, 'scarf1'); [rect(im, x + 1, y, x + 6, y + 1, 'scarf0') for y in (11, 14, 17, 20)]; rect(im, x, 9, x + 7, 10, 'scarf2')
        rect(im, 6, 22, 27, 24, 'leather2')
    if k == 6:                 # door, slightly too narrow
        rect(im, 10, 7, 23, 32, 'leather0'); [rect(im, x, 9, x + 2, 31, 'leather2') for x in (12, 15, 18)]; rect(im, 12, 9, 21, 10, 'leather3'); rect(im, 12, 14, 21, 15, 'ink3'); rect(im, 12, 25, 21, 26, 'ink3'); rect(im, 19, 19, 21, 21, 'brass3')
    if k == 7:                 # ivy
        for _ in range(46): x, y = int(np.clip(r.gauss(15, 6), 3, 28)), r.randint(7, 27); im[y, x:x+2] = c(r.choice(('leaf1', 'leaf2', 'leaf2', 'leaf3'))); im[y+1, x] = c('leaf0')
    if k != 6: rail(26, 2)
    else: rect(im, 0, 25, 10, 29, 'leather0'); rect(im, 0, 26, 10, 28, 'leather2'); rect(im, 23, 25, T, 29, 'leather0'); rect(im, 23, 26, T, 28, 'leather2')
    rect(im, 0, 5, 2, 29, 'leather2'); rect(im, 0, 5, 1, 29, 'leather3'); rect(im, 2, 5, 3, 29, 'leather0'); rect(im, 31, 5, 32, 29, 'leather0')
    rect(im, 0, 29, T, T, 'stone1'); rect(im, 0, 31, T, T, INK); [rect(im, x, 29, x + 1, 31, 'stone0') for x in (5, 13, 20, 28)]
    for x in range(T): h = 4 + (x % 8 in (3, 4, 5)); im[:h, x] = c('roof2'); im[h, x] = c(INK); im[h+1, x] = im[h+1, x] if (im[h+1, x] == c('leather0')).all() else c('raven2'); im[:h, x] = c('roof1') if x % 8 == 0 else c('roof2'); im[0, x] = c('roof3')
    return im
def v_decor():
    k = {**VK, 'l': 'amber2', 'L': 'amber3', 'o': 'rust2', 'O': 'rust3', 'n': 'turf0', 'M': 'marsh1', 'm': 'marsh2', 'N': 'marsh3', 'f': 'brine4', 'c': 'leather3', 'C': 'leather4', 'e': 'leather1', 'x': INK, 'v': 'bone2', 'u': 'bone1', 'T': 'leather2'}
    return [art(["    l            ", "   lLo     O     ", "    on    OoO  n ", "  n       noo    ", "       Ll   n  o ", "  O   lLLl    oOo", " OoO   lon     on", " noo    n   L    ", "   n       lLl   ", "      o     on   ", "     OOo         ", "      nn     l   "], k),
            art(["       mmmmm        ", "    mmMMMMMMmm      ", "   mMMNNMMMMMMmm    ", "  mMMMMMMMMfNMMMm   ", "  mMMMMMMMMMMMMMMm  ", "   mmMMMMNNMMMMmm   ", "     mmmMMMMmm   mm ", "        mmmm    mMNm", "                 mm "], k),
            art(["        xxxxxxxxxx  ", "       xCCCCCCCCCx  ", "       xcTTTTTTTex  ", "       xcceeeeecex  ", " xxxxxxxcTccTTcTex  ", "xCCCCCCxceTTccTTex  ", "xcTTTTexcTTTTTTTex  ", "xccTTcexeeeeeeeeex  ", "xcTccTexxxxxxxxxxxx ", "xccTTcex  xCCCCCxn  ", "xeeeeeex  xvWvvux   ", " xxxxxx   xxxxxxxn  ", "  nnnnnn   nnnnn    "], k),
            art(["     kKk            ", "   kKKkgK    kKk    ", "  kKkKkkgk  kKkKk   ", "  gkKkkkgd gkKkkgk  ", "  dgkkkggd dgkkkgd  ", "   ddgggd   ddggd   ", "    nnnn  kKk nn    ", "        kKkKkk      ", "        gkKkkgd     ", "        dgkkggd     ", "         dddgd      ", "          nnn       "], k),
            art(["   vWWv        n    ", "  vWuuWv    vWWWv   ", "  WuWWuW    WuuuWv  ", "  vWuWWv    vWWuuW  ", "   vWWn      nvWWv  ", "    n     vv    n   ", "        vWWWWv      ", "       vWuuWuWn     ", "        nvWWWv      ", "          nnn       "], k)]
VILLAGE = dict(n=3, base=v_base, path=v_path, tall=v_tall, water=v_water, decor=v_decor, top=v_top, face=v_face)

# ================================================================ 4 shore: sand, mud and a sea that comes and goes
BASALT = Cells(52, 6, 3, .30, 1, .34)
def s_base(v):
    n = varied(61, v, ((1, .6), (2, .5), (3, .2))); p = np.sin(2*np.pi*4*gy/T + 1.2*np.sin(2*np.pi*gx/T + .7) + 1.5*varied(63, v, ((1, .7), (2, .4)))); im = flat('sand1'); im[(p > .1)] = c('bone1')
    im[(p > .90) & (n > -.05)] = c('sand2'); im[(p < -.86) & (n < .25)] = c('ash1'); r = random.Random(500 + v)
    for _ in range(r.randint(1, 3)): x, y = r.randint(4, 27) + PAD, r.randint(4, 27) + PAD; im[y, x:x+2] = c('sand3' if r.random() < .5 else 'sand0'); im[y+1, x+1] = c('sand0')
    return cut(im)
def gloss(v): return varied(72, v, ((1, .8), (2, .4)), ky=3) + .25*varied(73, v, ((2, .5), (3, .5)))
def s_path(m, v=0):
    f = field(m) + wave(71)*.13 - .5; ins = f > 0; im = new(); g = gloss(v); r = random.Random(520 + v); im[ins] = c('raven2'); im[ins & (g < -.42)] = c('ink4'); im[ins & (g < -.42) & shift(g >= -.42, 1, 0, False)] = c('raven1'); w = ins & (g > .30) & (f > .12); im[w] = c('ash0'); w &= g > .46; im[w] = c('umbra2')
    hi = w & ~shift(w, 1, 0, False); im[hi] = c('umbra3'); im[hi & (gx % 16 > 9)] = c('umbra4')
    if m == 15:                # worm casts and one long wet gleam
        for _ in range(r.randint(1, 3)): x, y = r.randint(4, 24) + PAD, r.randint(4, 27) + PAD; im[y, x:x+3] = c('raven3'); im[y-1, x+1] = c('raven3'); im[y+1, x+1:x+4] = c('raven1')
        if v % 3 != 1: x, y, n = r.randint(4, 14) + PAD, r.randint(5, 26) + PAD, r.randint(7, 12); im[y, x:x+n] = c('umbra3'); im[y, x+2:x+n-3] = c('umbra4'); im[y+1, x+1:x+n-1] = c('umbra1')
    d = depth(ins, 2); im[d == 1] = c('raven1'); up = ins & ~shift(ins, 1, 0, True); im[up] = c('raven0'); im[(d == 2) & (shift(ins, 1, 0, True) & ~shift(ins, 2, 0, True))] = c('raven1'); im[ins & ~shift(ins, -1, 0, True)] = c('raven3')
    im[grow(ins) & ~ins] = c('sand0'); return cut(im)
def s_water(m, t, v=0):
    e = (0, 1, 2, 1)[t]; f = field(m) + wave(81)*.12 - .5; ins = f > 0; d = depth(ins, 12); im = new(); n = varied(83, v); im[ins] = c('brine1'); im[ins & (d > 11) & (n < -.42)] = c('marsh1'); im[(d > 0) & (d < 9 + e)] = c('marsh2'); im[(d > 0) & (d < 7 + e) & (((gx + gy) % 2 == 0) | (d < 5 + e))] = c('brine2')
    im[(d > 0) & (d <= 1 + e)] = c('raven2'); im[(d > 0) & (d == 1 + e) & ((gx + 2*gy) % 3 == 0)] = c('umbra3'); foam = (d == 2 + e) | ((d == 3 + e) & (wave(85, ((3, .6), (5, .5))) > -.10)); im[foam] = c('brine4'); im[(d == 2 + e) & (wave(86, ((3, .6), (4, .5))) > .05)] = c('white3')
    o = (d == 6 + e) & (wave(87, ((2, .6), (5, .5))) > .10); im[o] = c('brine3')
    if m == 15:
        r = random.Random(560 + v)
        for _ in range(r.choice((1, 2, 3))):
            x, y, k, st = r.randint(4, 17) + PAD, r.randint(5, 27) + PAD, r.randint(6, 11), (t + r.randint(0, 3)) % 4; y += st == 2
            im[y, x:x+k] = c('water1'); im[y-1, x+1:x+k-1] = c('brine2'); im[y-2, x+2:x+k-3] = c('brine3' if st in (1, 2) else 'brine2')
            if st == 1: im[y-2, x+3:x+k-4] = c('brine4')
    return cut(im)
MARRAM = [tuft(700 + i, n, lo, hi, 'moss1 moss2 moss2 moss3 moss4', .95, 'umber1', h) for i, (n, lo, hi, h) in enumerate(((9, 7, 12, None), (7, 6, 10, None), (11, 8, 14, 'straw3'), (6, 5, 8, None)))]
def s_tall(m):
    im = new(); f = field(m) + wave(91)*.12 - .5; s = f > .06; im[s] = c('sand2'); im[s & (f + wave(92)*.2 < .20)] = c('sand1'); im[s & (wave(93) < -.15)] = c('moss1'); o = s & ~shift(s, -1, 0, True); im[o] = c('sand0')
    scatter(im, m, [(x, y, MARRAM[(i*3 + i//5) % 4]) for i, (x, y) in enumerate(rows_of(4, 6, 95, 1, 1, 0, 2))]); return cut(im)
def s_top(m):
    ins = quad(m, 140); im = new(); n = wave(142); im[ins] = c('kelp0'); im[ins & (n > .52)] = c('leaf0'); im[ins & (n < -.40)] = c('umbra0'); im[ins & (gx % 7 == 3) & ((gy + gx//7*3) % 6 < 2) & (n > -.1)] = c('kelp1')
    rim(im, ins, (('umbra2', 'umbra0'), ('umbra4', 'umbra2'), ('umbra3', 'umbra1'), ('kelp3', 'kelp1')), 'kelp0'); return cut(im)
def s_face(v):
    q = BASALT; h = q.rand(5, v); l = -(q.dx*.95)/2.7 + (h - .5)*1.5 - q.dy*.02; im = cs('umbra0 umbra1 umbra2 umbra2 umbra3')[np.digitize(l, (-1.0, -.35, .45, 1.15))]; im[q.gap < .75] = c('umbra0'); im[(np.abs(q.dy + 5 + h*3) < .8) & (q.gap > .8)] = c('umbra3'); im = cut(im).copy(); r = random.Random(540 + v); k = v % 8
    if k == 2:                 # a crack that breathes out weed
        for y in range(4, 27): x = 15 + int(2.4*np.sin(y*.5)); rect(im, x, y, x + 2 + (y > 14), y + 1, INK)
        for i in range(12): x, y = r.randint(12, 20), r.randint(15, 27); im[y:y+3, x] = c(r.choice(('kelp2', 'kelp3')))
    if k == 5:                 # sea cave
        for y in range(11, 30): w = int(9*min(1, ((y - 10)/7)**.5)); rect(im, 16 - w - 1, y - 1, 16 + w + 1, y, 'umbra0'); rect(im, 16 - w, y, 16 + w, y + 1, INK)
        for x in (13, 18): im[19, x] = c('brine3')
    if k == 3:                 # rungs hammered into the rock
        for y in range(6, 28, 4): rect(im, 12, y, 21, y + 1, 'rust3'); rect(im, 12, y + 1, 21, y + 2, 'rust0'); rect(im, 12, y, 13, y + 2, 'rust1'); rect(im, 20, y, 21, y + 2, 'rust1')
    if v == 14:                # nesting ledge
        rect(im, 6, 15, 25, 17, 'umbra4'); rect(im, 6, 17, 25, 19, 'umbra0'); [rect(im, x, 12, x + 3, 15, 'bone3') or rect(im, x, 12, x + 1, 13, 'bone4') for x in (11, 15)]; rect(im, 9, 14, 20, 16, 'moss2')
    for x in range(T):         # tide mark, barnacles and hanging weed
        y = 26 + (x*5 % 7)//3; im[y:T, x] = c('umbra0'); im[y, x] = c('kelp2' if x % 3 else 'kelp1'); im[y+1:min(y + 2 + x*7 % 3, 31), x] = c('kelp1')
        if x*11 % 13 == 2: im[y-3:y-1, x] = c('bone1')
        im[:3 + (x*3 % 5 == 1), x] = c('umbra3'); im[0, x] = c('umbra4')
    im[31] = c('umbra0'); return im
def s_decor():
    k = {'w': 'sand4', 'W': 'white3', 'v': 'sand3', 'u': 'sand2', 'd': 'sand0', 'p': 'plum4', 'P': 'plum3', 'r': 'coat4', 'R': 'coat3', 's': 'coat2', 'g': 'kelp2', 'G': 'kelp3', 'h': 'kelp1', 'k': 'kelp0', 'K': 'kelp4', 'b': 'leather2', 'B': 'leather3', 'C': 'leather4', 'e': 'leather0', 'E': 'leather1', 'x': 'umbra0', 'o': 'bone3', 'O': 'bone4', 'q': 'bone2', 'z': 'bone1', 'n': 'rust3', 'N': 'steel2'}
    return [art(["      vwv             ", "     vwpwv      d     ", "    uvwpwvu    vww    ", "    dupwpud    wWpd   ", "     dddddn    dpd    ", "                      ", "  rr         vwwv     ", " rRRr       vwuuwv    ", " sRsRd      wuwwuwd   ", "  sssd      wwuuwvd   ", "     vv      vwwvdd   ", "    vwwd      dddd    ", "     dd               "], k),
            art(["     g        Gg     ", "    gG   hg  gG      ", "   gGh  gGg gGh  g   ", "    gGg  hGgG   gG   ", "  h  hGghgGGgg gGh   ", " gGg  gGGGKGGhgG   g ", "  hGggGKGGhGGGGhggGg ", "    hGGGhkhGKGGGGGh  ", "  ggGGhkhgGGhhGGhk   ", " gGhhk hgGhkk hhGgg  ", "  h   gGhk      hhGg ", "      hk          h  "], k),
            art(["         R          ", "        RrR         ", "        RrR         ", "        rCr         ", " RRrrrrrCrrrrrRR    ", "  sRrCrCrrCrCrRsd   ", "    sRrrrCrrRsd     ", "     RrCrrrR d      ", "    RrrRsRrrR       ", "    RrRsdsRrRd      ", "   RrRsd  sRrRd     ", "   RRsd     RRd     ", "    dd       d      "], k),
            art(["                eeee  ", "          eeeeeeCCCBe ", "   eeeeeeCCCCCBBBBbe  ", "  eCCCBBBBBBxBbbbbee  ", " eBBxbbbbbbbbeeeee    ", "  ebbbeeeeeee   ee    ", "   eee   eee  eeCBe   ", "       eeCCBeeCBBbe   ", " eee eeCBBBbBBBbee    ", "eCCBeCBBBbbbbbee   ee ", " ebbebbNbeeeee    eCBe", "  ee eeee         ebe "], k),
            art(["                     ", "    zoOOo            ", "   zoOoooo    o   o  ", "   oOxxoxxz   oo oo  ", "   ooxxoxxz    ooo   ", "   zoooxooz  zoOoooooo", "    zoxoxz  z   qoz  ", "    zoooo      oo zz ", "     zzz z  z o    z ", "  Oo      zoz oo  zo ", "  oOooooooooz  z zoOoz", "  oo     zz     zoz  "], k)]
SHORE = dict(n=4, base=s_base, path=s_path, tall=s_tall, water=s_water, decor=s_decor, top=s_top, face=s_face)

# ================================================================ 5 orchard: pale grass, white trees, wax
DRY = Cells(33, 5, 6, .30, .8, 1.25); BRIAR = Cells(35, 6, 6, .4)
def o_base(v):
    n = varied(177, v); im = flat('ash1'); im[n < -.38] = c('umbra3'); im[n < -.74] = c('steel1'); r = random.Random(600 + v)
    for _ in range(8):
        x, y = r.randint(4, 26) + PAD, r.randint(5, 27) + PAD; hi = r.random(); im[y+1, x:x+3] = c('umbra3')
        for dx, dy in r.choice((((0, 0), (0, -1), (-1, -2), (2, 0), (2, -1), (3, -2)), ((0, 0), (1, -1), (1, -2), (-1, -1)), ((0, 0), (0, -1), (2, 0), (3, -1)))): im[y+dy, x+dx] = c('ash2' if hi < .8 else 'ash3')
    return cut(im)
WAXY = [splat('bone4', 'bone3', 'bone1', r_, s) for r_, s in ((2, 1), (3, 2), (4, 3), (3, 4), (2, 5), (5, 6))]
def o_path(m, v=0):
    f = field(m) + wave(105)*.17 - .5; ins = f > 0; im = new(); n = varied(111, v, ((3, .4), (5, .4), (7, .3))); g = varied(112, v); im[ins] = c('leather2'); im[ins & (g < -.25)] = c('earth1'); im[ins & (g > .35)] = c('umber2'); im[ins & (n > .66)] = c('earth2'); im[ins & (n < -.66)] = c('umber1'); r = random.Random(620 + v)
    if m == 15:
        for _ in range(r.choice((0, 0, 1, 1, 2))): put(im, WAXY[r.randrange(6)], r.randint(9, 23) + PAD, r.randint(13, 24) + PAD)
        for _ in range(r.randint(1, 3)): x, y = r.randint(4, 24) + PAD, r.randint(4, 27) + PAD; im[y, x:x+3] = c('earth2'); im[y+1, x+1:x+4] = c('earth0')
    im[depth(ins, 1) == 1] = c('umber1'); im[ins & ~shift(ins, 1, 0, True)] = c('earth0'); o = ~ins & shift(ins, -1, 0, False); im[o] = c('ash2'); im[ins & (gx % 5 < 2) & shift(ins & ~shift(ins, 1, 0, True), 1, 0, False)] = c('steel1'); return cut(im)
WHITE = [tuft(720 + i, n, lo, hi, 'raven3 ash1 ash2 ash3 ash4', .75, 'ash0', h) for i, (n, lo, hi, h) in enumerate(((8, 9, 14, 'bone4'), (7, 8, 11, None), (9, 9, 13, None), (6, 7, 12, 'bone3')))]
def o_tall(m):
    im = new(); f = field(m) + wave(131)*.12 - .5; s = f > .03; im[s] = c('steel1'); im[s & (wave(12) > .1)] = c('stone1'); im[grow(s) & ~s] = c('umbra3')
    scatter(im, m, [(x, y, WHITE[(i*3 + i//4) % 4]) for i, (x, y) in enumerate(rows_of(5, 6, 135, 1, 1, 0, 2))]); return cut(im)
def o_water(m, t, v=0):
    f = field(m) + wave(123)*.13 - .5; ins = f > 0; im = new(); im[ins] = c('bone3'); n = varied(141, v, ((1, .9), (2, .3))); im[ins & (n > .42)] = c('linen3')
    b = below(ins, 9); hang = 4 + np.round(wave(125, ((3, .6), (5, .6), (4, .4)), ky=0)*2.6 + 1.2).clip(0, 4); im[b > 0] = c('umber1'); im[(b > 0) & (b % 4 == 0)] = c('umber0'); im[(b > hang) & (b == 9)] = c('tallow1'); cur = (b > 0) & (b <= hang); im[cur] = c('bone3'); im[cur & (b == 1)] = c('bone4'); im[cur & (b == hang)] = c('bone1'); im[cur & (gx % 4 == 1) & (b > 1)] = c('bone2')
    w = ins & (b == 0); d = depth(w, 2); im[(d == 2)] = c('bone2'); im[(d == 1)] = c('bone1'); lip = grow(ins, N8) & ~ins; im[lip] = c('bone3'); im[lip & (shift(ins, 1, 0, False) | shift(ins, 0, 1, False))] = c('bone1'); im[lip & shift(ins, -1, 0, False)] = c('bone4')
    k = (d == 0) & w; fold = grow(d == 2) & k; im[grow(fold, N8) & k & ~fold & (wave(127, ((3, .6), (4, .5))) > .1)] = c('white3')
    if m == 15:                # a gloss on it, and something breathing under the skin
        r = random.Random(660 + v)
        for _ in range(r.choice((0, 1, 1, 2))):
            x, y, z = r.randint(8, 23) + PAD, r.randint(8, 24) + PAD, r.randint(4, 7); u = (gx + PAD - x)/z; e = np.abs(gy + PAD - y - 1.6*u*u) < .6; im[e & (np.abs(u) < 1)] = c('white3'); im[shift(e, 1, 0, False) & (np.abs(u - .15) < .9)] = c('bone2')
        if v % 3 == 0:
            x, y, st = r.randint(9, 22) + PAD, r.randint(9, 22) + PAD, (t + v) % 4; e = np.hypot(gx + PAD - x, (gy + PAD - y)*1.6); im[(np.abs(e - 2 - st*1.6) < .8)] = c('bone2'); im[(np.abs(e - 3 - st*1.6) < .6)] = c('bone4')
            if st == 0: im[y-1:y+1, x-1:x+1] = c('bone4'); im[y+1, x-1:x+1] = c('bone1')
    return cut(im)
def o_top(m):
    ins = quad(m, 150); im = new(); q = BRIAR; im[ins] = c('umbra0'); im[ins & (q.gap < .8) & (q.rand(3) > .25)] = c('raven2'); im[ins & (q.gap < .8) & (q.rand(3) > .72)] = c('raven3'); im[ins & (np.hypot(q.dx, q.dy) < 1.2) & (q.rand(4) > .86)] = c('ash1')
    rim(im, ins, (('ash0', 'ink2'), ('ash3', 'ash1'), ('ash2', 'ash1'), ('ash2', 'stone1'), ('ash1', 'stone1')), INK); d = depth(ins, 5); j = (d > 0) & (d < 6); lr = ~shift(ins, 0, 5, True) | ~shift(ins, 0, -5, True); im[j & np.where(lr, (gy + 3) % 8 == 0, (gx + 3) % 8 == 0)] = c('ash0'); return cut(im)
def o_face(v):
    q = DRY; h = q.rand(6, v); l = -(q.dx*.5 + q.dy*1.1)/2.6 + (h - .5)*1.1; im = cs('ash0 stone1 ash1 ash1 raven4 ash2')[np.digitize(l, (-1.2, -.55, .15, .8, 1.25))]; im[q.gap < 1.1] = c('ash0'); im[(q.gap < 1.1) & (q.dy > 0)] = c('ink2'); lich = (cut(varied(9, v, ((2, .5), (4, .5), (6, .4)))) > .66); im = cut(im).copy(); im[lich & (cut(q.gap) > 1.1)] = c('kelp3'); r = random.Random(640 + v); k = v % 8
    if k == 3:                 # a stub burning in a gap
        rect(im, 10, 11, 22, 24, 'ash0'); rect(im, 11, 12, 21, 23, INK); rect(im, 11, 22, 21, 23, 'bone1'); rect(im, 14, 17, 18, 23, 'bone3'); rect(im, 14, 17, 15, 23, 'bone4'); rect(im, 15, 13, 17, 17, 'flame2'); rect(im, 15, 14, 17, 17, 'flame3'); rect(im, 15, 15, 16, 17, 'flame4'); rect(im, 12, 21, 20, 23, 'bone2')
    if k in (1, 6):            # wax has come over the top
        for x in range(5, 27):
            n = int(5 + 5*abs(np.sin(x*.55 + v)) + 9*(x % 6 in (2, 3))*r.uniform(.6, 1)); im[3:3+n, x] = c('bone3' if x % 6 != 5 else 'bone2'); im[3+n-1, x] = c('bone1'); im[3+n-2, x] = c('bone4' if x % 6 in (2, 3) else 'bone2')
    if k == 5:                 # white roots pushing through
        for x0, s in ((9, 1), (21, -1), (15, 1)):
            x = x0
            for y in range(4, 31): im[y, int(x)] = c('ash3'); im[y, int(x) + 1] = c('stone1'); x += s*.35*np.sin(y*.4) + r.choice((-.3, 0, .3))
    for x in range(T): b = (x % 8); im[0:4, x] = c('ash2') if b else c('ash0'); im[0, x] = c('ash3') if b else c('ash1'); im[3, x] = c('ash1') if b else c('ash0'); im[4, x] = c(INK) if (im[4, x] != c('bone3')).any() else im[4, x]; im[30 - (x*5 % 7 < 3):, x] = c('ash0'); im[31, x] = c('ink2')
    return im
def o_decor():
    k = {'w': 'ash4', 'W': 'white3', 'v': 'ash3', 'p': 'plum4', 'd': 'umbra3', 'r': 'coat3', 'R': 'coat4', 's': 'coat2', 'q': 'coat1', 'g': 'kelp3', 'G': 'kelp4', 'h': 'kelp2', 'o': 'bone3', 'O': 'bone4', 'z': 'bone2', 'y': 'bone1', 'b': 'ash2', 'B': 'ash3', 'e': 'raven3', 'E': 'raven2', 'x': 'ash0', 'n': 'steel1', 't': 'umber3', 'T': 'umber4', 'u': 'umber2', 'l': 'leather1'}
    return [art(["    w         Ww    ", "   Wv    w     v    ", "          vw        ", "  w            pW   ", " vW    Wp       w  w", "       wv   w      v", "   p        Wv      ", "  wW  w         w   ", "   v      pw   Wv   ", "      vW   W        ", "  w    w      w     ", "        d    vW   w ", "   Wv      w        ", "    d               "], k),
            art(["    l               ", "   rlr      l       ", "  rRrrs    glg      ", "  rrrrs   gGggh  l  ", "  srrsq   ggggh rlr ", "   sqqn   hgghnrRrsq", "    nn     hhn rrrsq", "       l   nn  ssqqn", "      rlrs      nnn ", "     rRrlls         ", "     rrrsls l       ", "     srrsqngGg      ", "      ssqn ghhn     ", "       nn   nn      "], k),
            art(["         zoOz        ", "       zoOOOooz      ", "      zOOOoooooy     ", "  zz  zoooozzooz     ", " zOoz yoooooooozy    ", " yoozy yzooooozy     ", "  yyy   yyzoozy  zz  ", "     zz   yoozy zOoy ", "    zOoz  yozy   yy  ", "    yozy   yy        ", "     yy              "], k),
            art(["  x              xx  ", " xBx    xxx    xxBx  ", "  xBxxxxBBBxxxxBBbx  ", "   xBBBBbbbBBBBbbxE  ", "    xbbbxxxxbbbxxE   ", "   xxxxxBBbxxxxBxx   ", " xxBBBBBbbbBBxxxBBxx ", "xBBbbbbxxxxbbBBxxbBBx", " xxxxxxBBxExxxbBBxxx ", "   E xBbbx    xxbBx E", "    xBbxxE      xbBx ", "     xx E        xx  "], k),
            art(["      xxxxxxx       ", "    xxTTTtTTTxx     ", "   xTTtttutttTTx    ", "   xTtuTTTTuttTx    ", "  xBTtuTttTuttTbx   ", "  xBxTtuuuuttTxbx   ", "  xBBxxTTTTTxxbex   ", "  xBbbbxxxxxbbbex   ", "  xBBbebBbbebbeex   ", " xBBbbebbbbebbeeex  ", " xBbxbeebbbeexbeexx ", "xBbxExxbbeexxExbbeex", " xxE  Exxxx   Exxxx "], k)]
ORCHARD = dict(n=5, base=o_base, path=o_path, tall=o_tall, water=o_water, decor=o_decor, top=o_top, face=o_face)

# ================================================================ 6 mine: old rock, silk, and a hole with no floor
CRAG = Cells(62, 4, 5, .36, 1, 1.15); SCREE = Cells(64, 6, 7, .34, 1, 1.2); FACE6 = Cells(66, 4, 4, .36, 1, .9)
def m_base(v):
    q = CRAG; h = q.rand(2, v); l = -(q.dx*.5 + q.dy*.8)/4 + (h - .5)*1.3; im = cs('far1 far2 umbra2 stone1 robe3 roof2')[np.digitize(l, (-1.25, -.75, -.10, .62, 1.35))]; e = q.gap < .8; im[e] = c('far1'); im[e & (q.dy < 0) & (h > .55)] = c('roof2'); n = varied(67, v); im[(n < -.52)] = c('far1'); r = random.Random(700 + v)
    for _ in range(r.randint(1, 4)): x, y = r.randint(4, 26) + PAD, r.randint(4, 27) + PAD; im[y, x:x+2] = c('umbra3'); im[y+1, x:x+3] = c('umbra1')
    return cut(im)
def m_path(m, v=0):
    """Treads eight pixels deep, worn hollow in the middle."""
    f = field(m) + wave(75)*.10 - .5; ins = f > 0; im = new(); r = random.Random(720 + v); s = random.Random(5); row = gy//8 % 4; yy = gy % 8; im[ins] = c('ash1'); n = varied(76, v); im[ins & (n > .46)] = c('tallow1'); im[ins & (n < -.40)] = c('raven3')
    im[ins & (yy == 0)] = c('ash2'); im[ins & (yy == 0) & (n < -.1)] = c('raven4'); im[ins & (yy == 6)] = c('raven2'); im[ins & (yy == 7)] = c('raven1')
    for j in range(4):
        x = (5, 0, 20, 0)[j]
        if x: im[ins & (row == j) & (yy < 7) & (gx % T == x)] = c('raven2'); im[ins & (row == j) & (yy < 6) & (gx % T == x + 1)] = c('raven4')
        if m == 15 and j and r.random() < .30: x = r.randint(5, 24) + PAD; k = PAD + j*8; im[k:k+2, x:x+r.randint(3, 6)] = c('raven3'); im[k+6, x:x+4] = c('raven1')      # a chipped edge
    im[depth(ins, 1) == 1] = c('raven1'); im[grow(ins) & ~ins] = c('far1'); return cut(im)
S6 = {'w': 'ash3', 'v': 'ash2', 'u': 'ash2', 't': 'ash1', 's': 'ash0', 'o': 'bone2', 'O': 'bone3', 'q': 'tallow2', 'p': 'tallow1', 'd': 'umbra1', 'D': 'umbra0', 'r': 'stone1', 'R': 'stone2', 'l': 'stone3', 'k': 'stone0'}
SILK = [art(["    vwv    ", "   vwoqv   ", "  vwOoqqu  ", "  woOoqpu  ", " vwoooqpus ", " uwooqqpus ", " uooqqppts ", "vtuqqpptssu", "  tsssssst ", " d dddddd  "], S6), art(["   v  w    ", "    vwv    ", " v vwoov v ", "  vwooqqv  ", " uwoqqppus ", "vutqqppttsv", "  tssssst  ", "  d dddd   "], S6), art(["  llR   ", " lRRRr  ", "lRRRrrk ", "RRRrrrk ", "rRrrrkk ", " rrkkk  ", " dddddd "], S6), art([" lR  ", "lRRr ", "RRrk ", "rrkk ", " ddd "], S6)]
def m_tall(m):
    im = new(); f = field(m) + wave(77)*.13 - .5; s = f > .03; q = SCREE; h = q.rand(1); im[s] = c('umbra1'); im[s & (q.gap > 1) & (h > .45)] = c('stone1'); im[s & (q.gap > 1) & (h > .45) & (q.dx + q.dy < -1.5)] = c('stone2'); im[grow(s) & ~s] = c('far1')
    p = rows_of(3, 4, 78, 2, 1, 1, 4); o = [0, 3, 2, 2, 1, 3, 3, 0, 2, 3, 2, 1]; th = [(x, y, SILK[o[i]]) for i, (x, y) in enumerate(p)]; web = np.zeros((D, D), bool)
    for i, (x, y, z) in enumerate(th):      # threads slung from bundle to bundle
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                for n in ((i + 1) % 12, (i + 4) % 12):
                    x1, y1 = p[n]; x1 += T*((x - x1 > 16) - (x1 - x > 16)); y1 += T*((y - y1 > 16) - (y1 - y > 16))
                    for u in np.linspace(0, 1, 40):
                        X_, Y_ = int(round(x + (x1 - x)*u + a*T)) + PAD, int(round(y - 3 + (y1 - y)*u + 3*np.sin(np.pi*u) + b*T)) + PAD
                        if 0 <= X_ < D and 0 <= Y_ < D: web[Y_, X_] = True
    im[web & s] = c('raven4'); im[web & s & (gx % 5 == 0)] = c('ash3'); scatter(im, m, th); return cut(im)
def m_water(m, t, v=0):
    f = field(m) + wave(79, ((2, .5), (3, .4), (5, .4)))*.13 - .5; ins = f > 0; im = new(); im[ins] = c('void0'); q = FACE6; b = below(ins, 15); h = q.rand(7); wall = b > 0; l = (h - .5)*2.2 - q.dx*.12; k = np.digitize(l, (-.5, .5)) + 1 - (b > 5) - (b > 9)
    im[wall] = cs('void1 umbra0 umbra1 umbra2')[k.clip(0, 3)][wall]; im[wall & (q.gap < 1) & (b < 11)] = c('void1'); im[(b > 12) & ((gx + gy) % 2 == 0)] = c('void0'); im[b > 13] = c('void0'); im[b == 1] = c('umbra3'); im[b == 2] = c('umbra1')
    d = depth(ins, 5); im[(d > 0) & (d < 4) & ~wall] = c('umbra0'); im[(d > 3) & (d < 6) & ~wall & ((gx + gy) % 2 == 0)] = c('void1'); lip = grow(ins, N8) & ~ins; im[lip] = c('umbra1'); im[lip & (shift(ins, -1, 0, False) | shift(ins, 0, -1, False))] = c('stone2')
    if m == 15:                # dust, sinking; far down now and then something pale
        r = random.Random(740 + v); n = varied(80, v, ((1, .8), (2, .4))); im[(n + (0, .04, .07, .04)[t] > .50) & ((gx + gy) % 2 == 0)] = c('void1')
        for i in range(r.randint(2, 4)):
            x, y, s = r.randint(3, 28) + PAD, r.randint(3, 22) + PAD, r.randint(0, 3); st = (t + s) % 4; im[y + st*2, x + (st > 1)] = c(('umbra2', 'umbra3', 'umbra4', 'umbra2')[st])
        if v % 8 == 5: x, y = 15 + PAD, 16 + PAD; o = (np.abs(gx + PAD - x) + np.abs(gy + PAD - y)*1.5 < 6 + (t % 2)); im[o & ((gx + gy) % 2 == 0)] = c('umbra1'); im[y, x-2] = im[y, x+2] = c('umbra3' if t != 2 else 'void1')
    return cut(im)
def m_top(m):
    ins = quad(m, 160); im = new(); q = CRAG; im[ins] = c('void0'); im[ins & (q.gap < .9)] = c('void1'); im[ins & (q.rand(3) > .7) & (q.gap > 1) & (q.dx + q.dy < -3)] = c('umbra0')
    rim(im, ins, (('umbra1', 'umbra0'), ('umbra4', 'umbra2'), ('umbra3', 'umbra1'), ('umbra2', 'umbra0')), 'void1'); return cut(im)
def m_face(v):
    q = FACE6; h = q.rand(8, v); l = -(q.dx*.9 + q.dy*.6)/4.6 + (h - .5)*1.5; im = cs('umbra0 umbra1 umbra2 stone1 umbra3')[np.digitize(l, (-1.1, -.35, .45, 1.15))]; im[q.gap < .9] = c('umbra0'); im = cut(im).copy(); im[(cut(gy) > 23) & (cut(q.gap) > .9) & (cut(gx + gy) % 2 == 0)] = c('umbra0'); r = random.Random(760 + v); k = v % 8
    if k in (0, 6):            # a pit prop and its lintel
        rect(im, 0, 4, T, 10, 'leather0'); rect(im, 0, 5, T, 9, 'leather2'); rect(im, 0, 5, T, 6, 'leather3'); [rect(im, r.randint(2, 24), y, r.randint(26, 31), y + 1, 'leather1') for y in (7, 8)]
        rect(im, 12, 9, 20, T, 'leather0'); rect(im, 13, 9, 19, T, 'leather2'); rect(im, 13, 9, 15, T, 'leather3'); rect(im, 17, 12, 18, 28, 'leather1'); [rect(im, a, 9 + i, a + 2, 11 + i, 'leather2') for i in range(6) for a in (20 + 5 - i, 10 - 5 + i)]
        rect(im, 14, 6, 15, 7, 'steel2'); rect(im, 17, 6, 18, 7, 'steel2')
    if k == 3:                 # a cold lamp on a nail
        rect(im, 15, 7, 16, 11, 'rust2'); rect(im, 13, 11, 19, 13, 'brass1'); rect(im, 13, 11, 18, 12, 'brass2'); rect(im, 13, 13, 19, 19, 'umbra0'); rect(im, 14, 14, 15, 18, 'umbra3'); rect(im, 13, 19, 19, 21, 'brass1'); [rect(im, x, 13, x + 1, 19, 'brass1') for x in (12, 16, 19)]
    if k == 7:                 # silk spun into a corner, moths asleep on it
        for i in range(9): line(im, 2 + i*3, 3, 15 + int(6*np.sin(i)), 12 + i*2, 'ash1')
        for x, y in ((11, 14), (19, 11), (16, 20)): im[y, x-2:x+3] = c('bone2'); im[y-1, x-2] = im[y-1, x+2] = c('bone3'); im[y+1, x-1:x+2] = c('bone1'); im[y, x] = c('umber1')
    if k == 2:                 # a seam of something bright
        x, y = 3, 24
        while x < 30: im[y, x:x+2] = c('mist1'); im[y+1, x:x+2] = c('scarf0'); im[y, x] = c('mist2' if r.random() < .3 else 'mist1'); x += 2; y = int(np.clip(y + r.choice((-2, -1, 0, 1)), 8, 27))
    for x in range(T): n = 2 + (x*7 % 5 == 1); im[:n, x] = c('umbra3'); im[0, x] = c('umbra4'); im[n, x] = c('umbra0') if (im[n, x] != c('leather0')).any() else im[n, x]
    im[30:] = c('umbra0'); return im
def m_decor():
    k = {**S6, 'w': 'ash4', 'v': 'ash3', 'o': 'bone3', 'O': 'bone4', 'q': 'bone2', 'p': 'bone1', 'b': 'umber1', 'B': 'umber2', 'e': 'umber3', 'L': 'leather2', 'M': 'leather3', 'n': 'leather0', 'i': 'rust1', 'I': 'rust2', 'J': 'rust3', 'S': 'steel2', 'g': 'mist2', 'G': 'mist3', 'y': 'brass2', 'Y': 'brass3', 'z': 'brass1', 'x': 'umbra0', 'a': 'umbra4', 'A': 'umbra3'}
    return [art(["  q o              ", "  oqbqo      p p   ", " qoObOoq    pqbqp  ", "  qpbpq      pbp   ", "    b              ", "                   ", "        o   o      ", "       oOq qOo     ", "       qOobOOq     ", "        qobop      ", "  p p   op po    p ", " pqbqp           qp", "  pbp            b ", "                   "], k),
            art(["                    ", "    vv        vv    ", "   vwou      vwou   ", "  vwOoqu    vwoqus  ", "  wOooqps   woqqps  ", "  woqoqps   woqpps  ", "  uoqqpps   uqqpts  ", "  uqqppts  vuqppts v", " vtqpptsv    tptts  ", "v  ttts  v  v sss v ", "   dddd      dddd   ", "      vwu           ", "     vwoqs          ", "     uoqps v        ", "      tts           ", "      ddd           "], k),
            art(["  nLLLn     nLLLn    nLLLn     n", "  nLMLn     nLMLn    nLMLn     n", "JJJJJJJJJJJJJJJJJJJJJJJJ  JJJJJJ", "IIIIIIIIIIIIIIIIIIIIIIIIJ IIIIII", "xxxxxxxxxxxxxxxxxxxxxxxxIxxxxxxx", "  nLMLn     nLMLn    nLMLn     n", "  nLMLn     nMMLn    nLMLn     n", "  nLLLn     nLLLn    nLLLn     n", "  nLMLn     nLMLn    nLMLn     n", "  nLMLn     nLMLn    nLMMn     n", "JJJJJJJJ JJJJJJJJJJJJJJJJJJJJJJJ", "IIIIIIII IIIIIIIIIIIIIIIIIIIIIII", "xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx", "  nLLLn     nLLLn    nLLLn     n", "   nnn       nnn      nnn       "], k),
            art(["      zYYz           ", "     zyyyyz       G  ", "    zzzzzzzz     gg  ", "     x   gx       x  ", "    xx  Gg x  g      ", "     xG g xx  xG     ", "    zzzzzzz    x     ", "     zyyyz g         ", "  g    zz x     zY   ", "  gG            yz x ", "   x   gG      zz    ", "        gx           "], k),
            art(["       a             ", "   A        A        ", "        A       a    ", "  a  A     A  A      ", "     A a A   A    A  ", " A     A  a A  A     ", "    a A  A A    a    ", "  A   A  A  a A      ", "      a  A   A    A  ", "    A    a A   A     ", "       A      a      ", "   a       A         "], k)]
MINE = dict(n=6, base=m_base, path=m_path, tall=m_tall, water=m_water, decor=m_decor, top=m_top, face=m_face)

# ================================================================ 7 hall: boards, carpet, and mirrors where the floor should be
def grain(im, y0, x0, x1, seed, lo):
    r = random.Random(seed)
    for _ in range(2): x = r.randint(x0, max(x0, x1 - 8)); y = y0 + r.randint(2, 5); im[y, x:min(x + r.randint(4, 9), x1)] = c(lo)
def h_base(v):
    im = new(T, T); r = random.Random(800 + v); tone = (('earth1', 'bone0', 'umber1'), ('bone0', 'earth1', 'umber1'), ('earth1', 'sand0', 'umber1'), ('earth1', 'bone0', 'umber1'))
    for j in range(4):
        hi_, y = tone[j], j*8; rect(im, 0, y, T, y + 8, hi_[0]); k = r.random()
        if k < .22: a, b = r.randint(3, 7), r.randint(23, 28); rect(im, a, y, b, y + 8, hi_[1]); [rect(im, x, y, x + 1, y + 7, 'leather1') for x in (a, b)]; [rect(im, x, y + 3, x + 1, y + 4, 'leather0') for x in (a - 2, a + 2, b - 2, b + 2)]
        elif k < .5: a = r.randint(6, 25); rect(im, a, y, a + 1, y + 7, 'leather1'); [rect(im, x, y + 3, x + 1, y + 4, 'leather0') for x in (a - 2, a + 2)]
        grain(im, y, 3, 28, 810 + v*7 + j, hi_[2]); rect(im, 0, y, T, y + 1, 'leather2'); rect(im, 0, y + 7, T, y + 8, 'leather1')
    if v % 7 == 3: x, y = r.randint(8, 20), r.randint(1, 3)*8 - 1; rect(im, x, y, x + 5, y + 1, 'leather0')
    return im
def h_path(m, v=0):
    f = field(m) + wave(5)*.02 - .5; ins = f > 0; im = new(); n = varied(812, v, ((2, .5), (3, .4), (5, .3))); im[ins] = c('coat2'); u, w = np.abs(gx % T - 15.5), np.abs(gy % T - 15.5); z = u + w
    mot = (np.abs(z - 10) < .8) | (np.abs(z - 22) < .8) | (z < 4); im[ins & mot] = c('coat1'); im[ins & (z < 2)] = c('brass1'); im[ins & (z > 29)] = c('coat1'); im[ins & ((gx % 4 == 1) & (gy % 4 == 2) | (gx % 4 == 3) & (gy % 4 == 0)) & ~mot & (n > -.3)] = c('tile2')
    if m == 15 and v % 5 == 2: im[(varied(815, v) > .38) & (_e > .4)] = c('coat1'); im[(varied(815, v) > .60) & (_e > .4)] = c('umber1')      # trodden through
    d = depth(ins, 5); im[d == 1] = c('leather0'); im[d == 2] = c('brass2'); im[(d == 2) & ((gx + gy) % 4 == 0)] = c('brass3'); im[d == 3] = c('brass1'); im[d == 4] = c('coat1'); im[(d == 5) & ((gx + gy) % 4 == 0)] = c('brass1'); o = grow(ins) & ~ins; im[o] = c('leather1'); return cut(im)
def shard(seed, n, size):
    """A broken pane: a dark polygon with one bright edge and a streak of somewhere else in it."""
    r = random.Random(seed); s = 2*size + 3; y, x = np.mgrid[0:s, 0:s] - s//2; a0 = r.uniform(0, 6); ins = np.ones((s, s), bool); nx = np.zeros((s, s)); best = np.full((s, s), 99.)
    for i in range(n): a = a0 + 2*np.pi*i/n + r.uniform(-.4, .4); q = size*r.uniform(.45, .85) - (x*np.cos(a) + y*np.sin(a)*1.3); ins &= q > 0; e = q < best; best[e] = q[e]; nx[e] = (-np.cos(a) - np.sin(a))
    im = new(s, s); im[grow(ins) & ~ins] = c('raven0'); k = r.choice(('steel1', 'umbra2', 'mist0', 'umbra2', 'umbra3')); im[ins] = c(k); im[ins & (np.abs((x + y*.8) % 7 - 3) < 1)] = c({'steel1': 'umbra3', 'umbra3': 'steel1', 'mist0': 'umbra3', 'umbra2': 'steel1'}[k]); im[ins & (best < 1) & (nx > .2)] = c('steel2'); im[ins & (best < 1) & (nx > 1.1)] = c('steel3'); im[ins & (best < 1) & (nx < -.6)] = c('steel0'); yy = np.nonzero(im[..., 3].any(1))[0]; return im[yy[0]:yy[-1]+1]
SHARDS = [shard(i, n, z) for i, (n, z) in enumerate(((3, 6), (4, 5), (3, 4), (4, 7), (3, 5), (5, 4), (3, 3), (4, 3)))]; BRASSY = art([" bbbbbb  ", "bYyyyyzb ", "bzbbbbyzb", " b    bzb"], {'b': 'leather0', 'Y': 'brass3', 'y': 'brass2', 'z': 'brass1'})
def h_tall(m):
    im = new(); f = field(m) + wave(831)*.13 - .5; s = f > .02; im[s] = c('raven1'); im[s & (wave(12) > .1)] = c('umbra1'); im[grow(s) & ~s] = c('leather1'); p = rows_of(4, 6, 836, 2, 2, 0, 1); im[s & ((gx*7 + gy*13) % 23 == 3)] = c('steel2'); im[s & ((gx*5 + gy*11) % 29 == 7)] = c('steel3')
    scatter(im, m, [(x, y, BRASSY if i in (6, 17) else SHARDS[(i*5 + i//5) % 8]) for i, (x, y) in enumerate(p)]); return cut(im)
def h_water(m, t, v=0):
    f = field(m) - .5; ins = f > 0; im = new(); n = varied(841, v, ((1, .8), (2, .4))); im[ins] = c('umbra0'); im[ins & (n > .28) & ((gx + gy) % 2 == 0)] = c('void2'); k = (gx + gy) % T; sheen = ((k > 5) & (k < 10)) | (k == 12) | ((k > 22) & (k < 24)); im[ins & sheen] = c('void2'); im[ins & sheen & (n > -.25)] = c('umbra1'); im[ins & (k == (6, 7, 8, 7)[t]) & (n > -.2)] = c('umbra2')
    b = below(ins, 14); im[(b > 3) & ((gx + gy) % 2 == 0) & (b < 12)] = c('leather1'); im[(b > 3) & (b < 7)] = c('leather1'); im[(b > 3) & (b < 13) & (gx % 8 == (1, 2, 1, 0)[t])] = c('umbra0')           # the room, upside down
    im[(b > 0) & (b < 4)] = c('leather0'); im[b == 2] = c('leather2'); d = depth(ins, 3); im[(d == 1) & (b == 0)] = c('leather0'); im[(d == 2) & ((b == 0) | (b > 3))] = c('umbra2'); lip = grow(ins, N8) & ~ins; im[lip] = c('brass1'); im[lip & (shift(ins, -1, 0, False) | shift(ins, 0, -1, False))] = c('brass2'); im[lip & ((gx + gy) % 8 == 0)] = c('brass3')
    if m == 15:
        r = random.Random(860 + v)
        if v % 4 == 1:         # candles that are not in the room
            for x0, y0, h in ((10, 9, 7), (16, 6, 9), (21, 10, 6)):
                x = x0 + PAD; y = y0 + PAD; im[y:y+h, x-1:x+1] = c('umbra2'); j = (t + x0) % 3; im[y+h+1:y+h+4+(j > 0), x-1 + (j == 1)] = c('flame1'); im[y+h+1:y+h+3, x-1] = c('flame2'); im[y+h+7, x-2:x+1] = c('amber0')
        if v % 8 == 6:         # somebody standing under the floor, looking up
            x, y = 15 + PAD, 6 + PAD; w = (0, 0, 1, 0)[t]
            for i in range(19): z = int((3, 3, 4, 4, 5, 5, 5, 5, 6, 6, 5, 4, 2, 3, 3, 3, 3, 2, 1)[i]); im[y+i, x-z+w*(i % 2):x+z+w*(i % 2)] = c('umbra1' if i < 12 else 'umbra3')
            im[y+15, x-2] = im[y+15, x+1] = c('void0'); im[y+14, x-2] = im[y+14, x+1] = c('void0')
        for _ in range(2): x, y = r.randint(4, 27) + PAD, r.randint(4, 27) + PAD; im[y, x] = c(('umbra2', 'umbra3', 'umbra4', 'umbra3')[(t + x) % 4])
    return cut(im)
def h_top(m):
    ins = quad(m); im = new(); im[ins] = c('raven0'); im[ins & (gy % 8 == 0)] = c('leather0'); im[ins & ((gx + (gy//8 % 2)*16) % T == 7)] = c('leather0'); rim(im, ins, (('leather0', INK), ('leather3', 'leather1'), ('brass2', 'brass1'), ('leather2', 'leather1'), ('leather1', 'leather0')), INK); return cut(im)
def h_face(v):
    im = new(T, T); r = random.Random(880 + v); k = v % 8; rect(im, 0, 0, T, 21, 'shroud1'); u, w = xs, ys = np.mgrid[0:T, 0:T][1], np.mgrid[0:T, 0:T][0]
    z = np.abs(xs % 8 - 3.5) + np.abs((ys + 4*(xs//8 % 2)) % 8 - 3.5); im[(z < 2) & (ys < 21)] = c('shroud2'); im[(z > 6) & (ys < 21)] = c('raven1')
    rect(im, 0, 20, T, T, 'leather0'); rect(im, 0, 20, T, 22, 'leather3'); rect(im, 0, 21, T, 22, 'leather1')                      # dado
    for x in (0, 16): rect(im, x + 1, 23, x + 15, 30, 'leather2'); rect(im, x + 1, 23, x + 15, 24, 'leather3'); rect(im, x + 3, 25, x + 13, 29, 'leather1'); rect(im, x + 3, 25, x + 13, 26, 'leather0'); rect(im, x + 12, 25, x + 13, 29, 'leather2')
    rect(im, 0, 30, T, 31, 'leather1'); rect(im, 0, 31, T, 32, INK)
    if v in (1, 6, 8, 12):     # a keeper, with the face taken out
        q = {1: 'coat', 12: 'scarf', 6: 'robe', 8: 'umber'}[v]; x0, x1 = (7, 25) if v < 8 else (9, 23); rect(im, x0 - 1, 4, x1 + 1, 20, INK); rect(im, x0, 4, x1, 19, 'brass1'); rect(im, x0, 4, x1 - 1, 5, 'brass3'); rect(im, x0, 4, x0 + 1, 18, 'brass2'); rect(im, x0 + 2, 6, x1 - 2, 17, 'umber0')
        rect(im, x0 + 4, 13, x1 - 4, 17, q + '1'); rect(im, x0 + 3, 14, x1 - 3, 17, q + '1'); rect(im, x0 + 4, 13, x0 + 6, 17, q + '2'); rect(im, 14, 8, 18, 13, 'skin1'); rect(im, 13, 7, 19, 9, 'hair1' if v % 3 else 'ash1')
        for i, (a, b, e, g) in enumerate(((12, 7, 19, 11), (12, 9, 18, 13), (18, 6, 13, 13), (14, 6, 20, 9))): line(im, a, b, e, g, 'linen3' if i % 2 else 'linen2')
    if k == 3:                 # long clock, stopped
        rect(im, 11, 4, 21, 31, 'leather0'); rect(im, 12, 4, 20, 31, 'leather2'); rect(im, 12, 4, 13, 31, 'leather3'); rect(im, 13, 6, 19, 12, 'brass1'); rect(im, 14, 7, 18, 11, 'linen3'); rect(im, 16, 7, 17, 10, INK); rect(im, 14, 9, 17, 10, INK); rect(im, 14, 14, 18, 27, INK); rect(im, 16, 14, 17, 22, 'brass1'); rect(im, 15, 21, 18, 24, 'brass2'); rect(im, 15, 21, 16, 22, 'brass3')
    if k == 5:                 # sconce, out
        rect(im, 15, 13, 17, 18, 'brass1'); rect(im, 11, 14, 21, 15, 'brass2'); [rect(im, x, 9, x + 2, 14, 'linen2') or rect(im, x, 9, x + 1, 14, 'linen3') or rect(im, x, 7, x + 1, 9, INK) for x in (11, 15, 19)]; rect(im, 14, 13, 18, 14, 'brass3')
    if k == 7:                 # paper hanging loose
        for i in range(9): rect(im, 17 + i//2, 5 + i, 25 - i//3, 6 + i, 'raven2'); 
        line(im, 17, 5, 21, 14, 'shroud3'); rect(im, 21, 14, 25, 17, 'shroud2'); rect(im, 21, 14, 25, 15, 'shroud3')
    rect(im, 0, 0, T, 3, 'leather2'); rect(im, 0, 0, T, 1, 'brass2'); rect(im, 0, 3, T, 4, INK); [rect(im, x, 1, x + 2, 2, 'leather3') for x in range(1, T, 4)]; return im
def h_decor():
    k = {'S': 'steel4', 's': 'steel3', 't': 'steel2', 'u': 'steel1', 'x': INK, 'd': 'leather0', 'r': 'coat2', 'R': 'coat3', 'q': 'coat1', 'g': 'scarf2', 'G': 'scarf3', 'h': 'scarf1', 'w': 'linen4', 'v': 'linen3', 'z': 'linen2', 'y': 'linen1', 'b': 'brass2', 'B': 'brass3', 'c': 'brass1', 'f': 'flame3', 'F': 'flame4', 'e': 'flame2', 'i': 'raven2', 'k': 'umber2', 'K': 'umber3', 'j': 'umber1', 'p': 'coat3'}
    return [art(["        x           ", "       xSx     xx   ", "  xx   xsSx   xtSx  ", " xSsx  xttsx  xutsx ", " xttsx  xttx   xuux ", "  xuutx  xx     xx  ", "   xxx      xx      ", "      xx   xSsx  x  ", " x   xSsx  xttsxxSx ", "xSx  xtttx xuux xtx ", "xtsx xuutx  xx   x  ", " xx   xxx           "], k),
            art(["       xxxxxxx       ", "      xRrrrrrqx      ", "     xRrbbbrqqx      ", "     xrrrrrrqxvx     ", "     xqqqqqqxvzx     ", "     xvvvvvvzzx xxxx ", "      xxxxxxxxxxGggx ", " xxxxxxx      xGgbghx", "xKkkkkkjx    xGggghx ", "xkjbbjkjxxx  xgggghzx", "xkkkkkkjvvx  xhhhhvzx", "xjjjjjjjzx   xvvvzzx ", " xvvvvvvzx    xxxxx  ", "  xxxxxxx            "], k),
            art(["          f          ", "    f     F      e   ", "    F     e      f   ", "    e    dwd     F   ", "   dwd   dvd    dwd  ", "   dvd   dvd    dvd  ", "   dvzd dvvzd   dvzd ", "  dvvzd dwvzd  dvvzd ", " dvwvvzydvvzzdyvwvzzd", "  dyzzyd dyyd  dyzyd ", "   dddd   dd    ddd  "], k),
            art(["   wwwww             ", "  wvyyvwz    dddd    ", "  wyyyvwz   dvwwwwd  ", " dwvyyywz  dvwyywwvd ", "  wyyvywzd dwwppwwzd ", "  wvyyvwz  dwwppwvzd ", "  zwwwwzd   dvwwvzd  ", "   zzzzd     dddd    ", "      ddd  wwwwwww   ", "   dvwwwvd wyyvyywz  ", "  dwyyywwzdwvyyyvwz  ", "   dvwpwzd wyyyvywzd ", "    dddd   wwwwwwwz  ", "            zzzzzzd  "], k),
            art(["    ii              ", "   iiii       i     ", "   iiii      iii    ", "    ii        i     ", "    ii              ", "              ii    ", "             iiii   ", "             iiii   ", "              ii    ", "    ii        ii    ", "   iiii             ", "   iiii       ii    ", "    ii        ii    ", "    ii              "], k)]
HALL = dict(n=7, base=h_base, path=h_path, tall=h_tall, water=h_water, decor=h_decor, top=h_top, face=h_face)

# ================================================================ 8 crown: the top of the lighthouse, with nothing under it
CHUNK = Cells(92, 5, 5, .36, 1, 1.1)
def night(v, t, vary=True):
    """Night seen from above it: haze, cloud tops far down, stars that blink."""
    w = varied if vary else (lambda s, v, *a, **k: wave(s, *a, **k)); im = flat('void1'); n = w(901, v, ((1, .9), (2, .3))); z = (gx + gy) % 2 == 0; im[(n > .15) & z] = c('void2'); im[(n > .48)] = c('void2')
    q = (w(903, v, ((1, .8),), ky=2) + w(904, v, ((2, .6), (3, .3)), ky=2)*.5)*(.6 + .4*n) + (0, .03, .06, .03)[t]; im[(q > .30) & z] = c('umbra1'); im[q > .42] = c('umbra1'); im[(q > .58) & z] = c('umbra2'); im[(q > .68)] = c('umbra2'); r = random.Random(910 + v)
    for _ in range(r.randint(3, 6)):
        x, y, s = r.randint(2, 29) + PAD, r.randint(2, 29) + PAD, r.randint(0, 3); b = r.random()
        if q[y, x] < .25: im[y, x] = c(('umbra3', 'umbra4', 'white0', 'umbra4')[(t + s) % 4] if b < .6 else 'white3')
        if b > .90 and q[y, x] < .25 and (t + s) % 4 < 2: im[y, x-1] = im[y, x+1] = im[y-1, x] = im[y+1, x] = c('void4')
    return im
def c_base(v):
    im = new(T, T); r = random.Random(920 + v); n = cut(varied(921, v)); hi = {'stone2': 'umbra4', 'cloth3': 'stone2', 'umbra3': 'cloth3', 'far3': 'cloth3'}
    def block(x0, x1, y0, tone):
        rect(im, x0, y0, x1, y0 + 16, tone); a, b = max(x0, 0), min(x1, T); im[y0:y0+16, a:b][(n[y0:y0+16, a:b] > .35)] = c(hi[tone]) if tone != 'stone2' else c('cloth3'); rect(im, x0, y0, x1, y0 + 1, hi[tone]); rect(im, x0, y0, x0 + 1, y0 + 16, hi[tone]); rect(im, x0, y0 + 15, x1, y0 + 16, 'steel1'); rect(im, x1 - 1, y0, x1, y0 + 16, 'steel1')
    s = r.choice((None, None, 14, 18, 11)); t = lambda: r.choice(('cloth3', 'cloth3', 'stone2', 'umbra3'))
    if s: block(0, s, 0, t()); block(s, T, 0, t())
    else: block(0, T, 0, t())
    block(-16, 16, 16, 'cloth3'); block(16, 48, 16, 'cloth3'); rect(im, 0, 16, 1, T, 'cloth3'); im[16, 0] = c('stone2'); im[31, 0] = c('steel1'); im[31, 31] = c('steel1'); rect(im, 31, 17, 32, 31, 'cloth3')
    if r.random() < .45:       # weather
        x, y = r.randint(5, 26), r.randint(3, 6)
        for _ in range(r.randint(7, 20)): im[y, x] = c('roof1'); x = int(np.clip(x + r.choice((-1, 0, 0, 1)), 2, 29)); y = min(y + 1, 29)
    if r.random() < .35: x, y = r.randint(5, 24), r.randint(4, 26); [im.__setitem__((y + r.randint(-2, 2), x + r.randint(-3, 3)), c(r.choice(('moss2', 'moss3', 'straw1')))) for _ in range(7)]
    for _ in range(3): x, y = r.randint(3, 27), r.randint(3, 28); im[y, x:x+2] = c('steel1')
    return im
def c_path(m, v=0):
    f = field(m) + wave(5)*.02 - .5; ins = f > 0; im = new(); n = varied(931, v); im[ins] = c('umbra2'); im[ins & (n > .40)] = c('cloth2'); im[ins & (n < -.45)] = c('far1'); u, w = gx % T - 15.5, gy % T - 15.5; e = np.hypot(u, w); a = np.arctan2(w, u); lit = (u + w) < 0
    for r0, hi, lo in ((12.6, 'brass2', 'brass1'),):
        g = np.abs(e - r0) < .62; worn = (m == 15) & (np.sin(a*2 + v*1.7) > .82) & (v % 3 == 0); g &= ~worn; im[ins & g] = c(lo); im[ins & g & lit] = c(hi); im[ins & g & (np.abs(a + 2.36) < .25)] = c('brass3'); im[ins & worn & (np.abs(e - r0) < .62)] = c('far1')
    ray = (e > 9.5) & (e < 12.4) & (np.abs((a*6/np.pi + .5) % 1 - .5) < .09); im[ins & ray] = c('leather2'); z = np.hypot(T/2 - np.abs(u), T/2 - np.abs(w)); im[ins & (z < 2.4)] = c('brass1'); im[ins & (z < 1.1)] = c('brass2')
    k = v % 8 if m == 15 else 0; moon = e < 4.2; im[ins & moon] = c('brass1')          # the moon goes round the floor
    if k in (0, 4): im[ins & moon & (lit | (e < 2))] = c('brass2')
    if k in (1, 2, 3): im[ins & moon & (np.hypot(u - (-5, -3, -2)[k-1], w) < 4.6)] = c('umbra1')
    if k in (5, 6, 7): im[ins & moon & (np.hypot(u + (-5, -3, -2)[k-5], w) < 4.6)] = c('umbra1')
    d = depth(ins, 4); im[d == 1] = c('steel0'); im[d == 2] = c('brass1'); im[(d == 2) & (~shift(ins, 2, 0, True) | ~shift(ins, 0, 2, True))] = c('brass2'); im[(d == 2) & ((gx + gy) % 8 == 0)] = c('brass3'); im[d == 3] = c('steel0'); return cut(im)
RUBBLE = [art(["  llll  ", " lLlRRr ", "lLRRRRrk", "lRRRRrrk", "RRRRrrrk", "rrrrrkk ", " kkkkkk "], {'l': 'stone4', 'L': 'stone4', 'R': 'stone3', 'r': 'stone2', 'k': 'stone0'}), art([" llR  ", "lLRRr ", "RRRrrk", "Rrrrkk", " kkkk "], {'l': 'stone4', 'L': 'stone3', 'R': 'stone2', 'r': 'stone1', 'k': 'stone0'}), art([" lR ", "lRrk", "Rrkk", " kk "], {'l': 'stone3', 'R': 'stone2', 'r': 'stone1', 'k': 'stone0'}), art(["  oOOo    ", " oO  Oo   ", " oi  oOOo ", " ioooOi Oo", "  iiioi oi", "     iooi ", "      ii  "], {'O': 'rust3', 'o': 'rust2', 'i': 'rust0'}), art(["oOOo  oOOo", "Oi Ooooi O", "o  Oiiio o", "ioooi iooi", " iii   ii "], {'O': 'steel2', 'o': 'steel1', 'i': 'steel0'})]
def c_tall(m):
    im = new(); f = field(m) + wave(941)*.14 - .5; s = f > .03; im[s] = c('stone1'); im[s & (wave(12) > .05)] = c('steel1'); im[s & ((gx*7 + gy*5) % 17 == 2)] = c('stone3'); im[s & ((gx*3 + gy*11) % 19 == 5)] = c('stone0'); im[grow(s) & ~s] = c('steel1'); o = [0, 2, 3, 1, 2, 1, 0, 1, 2, 0, 1, 2, 1, 4, 0, 2, 1, 2, 0, 1]
    scatter(im, m, [(x, y, RUBBLE[o[i % 20]]) for i, (x, y) in enumerate(rows_of(4, 5, 943, 2, 1, 0, 2))]); return cut(im)
def c_water(m, t, v=0):
    f = field(m) + wave(951, ((2, .4), (3, .5), (5, .4)))*.11 - .5; ins = f > 0; im = night(v, t); q = CHUNK; b = below(ins, 13); h = q.rand(4); deep = 7 + np.round(h*6); w = (b > 0) & (b <= deep); k = np.digitize((h - .5)*1.6 - q.dx*.12 - (b - 5)*.22, (-.8, .2, 1.)); im[w] = cs('stone0 roof1 stone1 stone2')[k][w]; im[w & (q.gap < .9)] = c('stone0'); im[(b > 0) & (b == deep)] = c('steel0'); im[(b == deep + 1)] = c('void0'); im[b == 1] = c('stone2')
    im[~ins] = 0; d = depth(ins, 2); im[(d == 1) & (b == 0)] = c('void0'); im[(d == 2) & (b == 0) & ((gx + gy) % 2 == 0)] = c('void0'); lip = grow(ins, N8) & ~ins; im[lip] = c('stone1'); im[lip & (shift(ins, -1, 0, False) | shift(ins, 0, -1, False))] = c('stone4'); return cut(im)
def c_top(m):
    ins = quad(m, 170); im = night(0, 0, False); im[~ins] = 0; d = rim(im, ins, (('stone1', 'stone0'), ('stone4', 'stone2'), ('stone3', 'stone2'), ('stone3', 'stone1'), ('stone1', 'stone0')), 'void0'); h = wave(172, ((2, .5), (3, .5), (5, .4)), ky=1); gone = (d > 2) & (d < 6) & (h > .42); im[gone] = c('void1'); im[(d > 1) & (d < 6) & ~gone & grow(gone)] = c('stone1'); im[(d > 1) & (d < 6) & ~gone & ((gx % 16 == 6) & ((gy + 3) % 16 > 5) | (gy % 16 == 6) & ((gx + 3) % 16 > 5))] = c('stone1'); return cut(im)
def c_face(v):
    im = new(T, T); r = random.Random(980 + v); k = v % 8; rect(im, 0, 0, T, T, 'stone0')
    for j, (y0, y1) in enumerate(((4, 12), (16, 24), (24, 31))):
        for x in range(-(8 if j % 2 else 0), T, 16): q = r.choice((2, 2, 2, 1)) if x >= 0 and x + 16 <= T else 2; rect(im, x, y0, x + 15, y1 - 1, f'stone{q}'); rect(im, x, y0, x + 15, y0 + 1, f'stone{q+1}'); rect(im, x, y0, x + 1, y1 - 1, f'stone{q+1}')
    for _ in range(6): x, y = r.randint(2, 28), r.randint(5, 29); im[y, x:x+2] = c('stone1')
    rect(im, 0, 12, T, 16, 'brass0'); rect(im, 0, 13, T, 15, 'brass1'); rect(im, 0, 13, T, 14, 'brass2'); [rect(im, x, 13, x + 2, 15, 'brass3') for x in range(3, T, 8)]
    gap = v in (3, 14)
    if gap:                    # broken clean through
        s = cut(night(v, 0)); w = {3: 0, 14: -2}[v]
        for y in range(21):    # stones gone course by course
            a, b = ((3, 28), (6, 26), (8, 24), (11, 21))[(y > 3) + (y > 11) + (y > 15)]; a, b = max(a + w + (y*7 % 5 == 1), 2), min(b + w - (y*5 % 7 == 2), 30); im[y, a-1:b+2] = c('stone0'); im[y, a:b] = s[y, a:b]; im[y, b:b+2] = c('stone3' if y % 4 else 'stone2'); im[y, a-1:a] = c('stone1')
        for y, x0, x1 in ((4, 25, 28), (12, 24, 26), (16, 21, 24), (4, 3, 6), (12, 6, 8), (16, 8, 11), (21, 10, 22)): im[y, max(x0 + w, 1):min(x1 + w + 1, 31)] = c('stone4')
        im[22, 10+w:23+w] = c('stone1')
    elif k == 1:               # an iron ring, and what was tied to it
        for a in np.linspace(0, 6.28, 26): im[int(20 + 3.4*np.sin(a)), int(15.5 + 3.4*np.cos(a))] = c('rust3' if a > 3.2 else 'rust1')
        rect(im, 14, 15, 18, 18, 'rust1'); [rect(im, 14 + i % 2, 23 + i*2, 16 + i % 2, 25 + i*2, 'rust2' if i % 2 else 'rust3') for i in range(4)]
    elif k == 5:               # slit window
        rect(im, 13, 16, 19, 28, 'stone0'); rect(im, 14, 17, 18, 27, 'void1'); im[19, 15] = im[24, 16] = c('white1'); rect(im, 12, 27, 20, 29, 'stone3')
    elif k in (0, 7):
        x, y = r.randint(8, 22), 4
        while y < 30: im[y, x] = c('stone0'); im[y, x+1] = c('stone3') if r.random() < .4 else im[y, x+1]; y += 1; x = int(np.clip(x + r.choice((-1, 0, 1)), 3, 28))
    if not gap: rect(im, 0, 0, T, 3, 'stone3'); rect(im, 0, 0, T, 1, 'stone4'); rect(im, 0, 3, T, 4, 'stone0'); [rect(im, x, 1, x + 1, 3, 'stone1') for x in (7, 23)]
    rect(im, 0, 31, T, T, 'steel0'); return im
def c_decor():
    k = {'w': 'white3', 'v': 'ash3', 'u': 'ash2', 't': 'ash1', 'd': 'steel1', 'O': 'rust4', 'o': 'rust3', 'i': 'rust1', 'j': 'rust0', 'x': 'raven0', 'X': 'raven1', 'y': 'raven2', 'Y': 'gloom2', 'z': 'gloom1', 'g': 'scarf1', 'c': 'steel0', 'l': 'stone3', 'b': 'brass2', 'B': 'brass3', 'n': 'brass1', 'M': 'mist4', 'm': 'mist3', 'p': 'mist2', 'q': 'mist1', 'Q': 'mist0'}
    return [art(["               w     ", "   xx         wv     ", "    xXx      wvu     ", "     xXyx   wwvu     ", "      xXyx wwvu      ", "       xxt wvvud     ", "          tvvu d     ", "  w       tuu d      ", "  wv     t   d       ", "  wvv    d     xx    ", "   wvu        xXyx   ", "    vut      xXyxx   ", "     td     xxx      ", "      t    t         ", "       d             "], k),
            art(["   oOo               ", "  Oi iO oOOo         ", "  o   ooi  iO   oOo  ", "  ioo oi oOo ooOi iO ", "    iii oi iooi   o  ", "         iooi iooo i ", " oOOo      ii   i    ", "Oi  iOoOOo      oOo  ", "o  ooi   iO  oOOi iO ", " iooi iooo ooi  io o ", "  ii    iioi iooo ii ", "           ii   ii   "], k),
            art(["        xxxxx       ", "    xxxxXXXXxxx     ", "   xXXyyXXXXXXXxx   ", "  xXyzzyXXXXXXXXXx  ", "  xXyYgzyXXXXXXXXx  ", "  xXXyzyyXXXyyXXx   ", "   xXXXXXXXyzgyx  xx", "    xxXXXXXXyyXx xXx", "  x   xxXXXXXxx   x ", " xXx    xxxxx       ", "  x                 "], k),
            art(["   c                ", "    c        c      ", "    cl      c       ", "     cl    cl    c  ", "     ccccccl    c   ", "  cc   cl  c   cl   ", "    cccl   cccccl   ", "      cl     cl  c  ", "     c c    c     c ", "    cl  cccc l      ", "   c    l   c       ", "  cl         cl     ", " c            cl    ", "               c    "], k),
            art(["      nnnnn          ", "    nnBBBbbnn        ", "   nBqppqqQQbn       ", "  nBqMmppqqQQbn      ", "  nBpmppqqqQQbn      ", "  nbppqqqqQQQbn  nnn ", "  nbqqqqqQQqQbn nBbbn", "  nbqqQQQQqpQbnnBmpbn", "   nbQQQQqpQbnnbpqQn ", "    nnbbbbbnnd nbbn  ", "     ddnnnnnd   nn   ", "       ddddd         "], k)]
CROWN = dict(n=8, base=c_base, path=c_path, tall=c_tall, water=c_water, decor=c_decor, top=c_top, face=c_face)

# ================================================================ battle backdrops: 560 x 176, fighters stand at y 150 on a strip from 143 to 160
xw, yw = X.astype(int), Y.astype(int); chk = (xw + yw) % 2 == 0
def dith(v, tones):            # v counts steps through the tones
    t = cs(tones); v = np.clip(v, 0, len(t) - 1.001); return t[(v.astype(int) + ((v % 1) > BAY)).clip(0, len(t) - 1)]
def tiles(fn, y0, y1, seed, off=0):
    r = random.Random(seed); a = np.concatenate([fn(r.randrange(16)) for _ in range(W//T + 1)], 1)[:, :W]; return a[(np.arange(y0, y1) + off) % T]
def ground(im, base, path, seed, back=128, off=3):
    """Base ground from `back` down, darker towards the back, with the calm strip in it."""
    for i, y in enumerate(range(back, H, T)): y1 = min(y + T, H); im[y:y1] = tiles(base, 0, y1 - y, seed + i)
    im[143:160] = tiles(lambda v: path(15, v), 0, 17, seed + 9, off)
def stars(im, sky, n, seed, y1=70):
    r = random.Random(seed)
    for _ in range(n):
        x, y = r.randrange(W), r.randrange(y1)
        if sky[y, x]: im[y, x] = c(r.choice(('umbra4', 'umbra3', 'white0', 'white3')))
def poly(pts):                 # filled polygon as a mask
    o = np.zeros((H, W), bool); n = len(pts)
    for i in range(n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % n]
        with np.errstate(divide='ignore', invalid='ignore'): o ^= ((y0 > Y) != (y1 > Y)) & (X < (x1 - x0)*(Y - y0)/(y1 - y0 if y1 != y0 else 1e-9) + x0)
    return o

def v_scene():
    im = new(H, W); im[:] = dith(Y/96*5.2, 'void1 void2 far0 far1 roof1 far2'); sky = np.ones((H, W), bool); stars(im, sky, 60, 3, 60); r = random.Random(8)
    for x, y, w in ((60, 22, 46), (190, 34, 70), (330, 16, 60), (450, 40, 74), (540, 26, 40)):          # torn cloud, lit from the far side
        m = (np.abs(Y - y - 2*np.sin(X*.09)) < (3.6*(1 - ((X - x)/w)**2)).clip(0) + BAY*1.4 - .7) & (np.abs(X - x) < w); im[m] = c('far2'); im[m & ~shift(m, 1, 0, False)] = c('umbra3')
    def roofs(base, lo, hi, w0, w1, tone, edge, seed):
        q = random.Random(seed); x = -20
        while x < W + 20:
            w, h, lean = q.randint(w0, w1), q.randint(lo, hi), q.uniform(-.16, .16); y = base - h; p = poly([(x - 3, base), (x - 3 + lean*h*.4, y + h*.52), (x + w*.5 + lean*h, y), (x + w + 3 + lean*h*.4, y + h*.52), (x + w + 3, base)]); im[p] = c(tone); im[p & ~shift(p, 1, 0, False) & ~shift(p, 0, 1, False)] = c(edge)
            if q.random() < .55: a = int(x + w*q.uniform(.55, .8)); b = int(y + h*.10); rect(im, a, b, a + 5, b + 18, tone); rect(im, a - 1, b, a + 6, b + 2, edge); rect(im, a, b, a + 1, b + 14, edge)
            x += int(w*q.uniform(.62, .9))
        im[base:128] = c(tone)
    roofs(104, 40, 66, 26, 44, 'umbra1', 'far2', 5)
    for x, y in ((92, 40), (402, 36)):                 # two chimneys still smoke
        for i in range(26): a = x + 3*np.sin(i*.35) + i*.7; e = np.hypot(X - a, Y - (y - i*1.4)) < 1.4 + i*.13; im[e & (BAY > .25 + i*.022)] = c('far3')
    im[(Y > 84) & (Y < 128) & (BAY < (Y - 84)/60)] = c('roof1')          # damp air in the street
    def house(cx, w, hw, hr, lean, kind, seed, lit=()):
        q = random.Random(seed); v = 129 - Y; u = X - cx - lean*v; t = q.choice((('raven3', 'raven2', 'ash0'), ('stone1', 'roof1', 'umbra1'), ('tallow1', 'raven2', 'tallow0'))); up = hw*.52; ww = w/2 + 3*(v > up); wall = (np.abs(u) < ww) & (v > 0) & (v < hw)
        im[wall] = c(t[1]); im[wall & (u < -ww*.2)] = c(t[0]); im[wall & (u > ww*.55)] = c(t[2]); im[wall & (v > up - 5) & (v < up)] = c(INK); k = np.clip((v - hw)/hr, 0, 1)
        if kind: g = (v >= hw) & (np.abs(u) < w/2*(1 - k)); im[g] = c(t[1]); im[g & (u < -2)] = c(t[0]); rf = (v > hw - 5) & (v < hw + hr + 7) & (np.abs(u) < (w/2 + 7)*(1 - np.clip((v - hw + 5)/(hr + 12), 0, 1))) & ~((np.abs(u) < w/2*(1 - k) - 1) & (v >= hw - 5)); 
        else: rf = (v > hw - 4) & (v < hw + hr*.8) & (np.abs(u + (v - hw)*.05) < w/2 + 7 - (v - hw)*.16)
        tim = wall & ((np.abs(np.abs(u) - ww + 1.5) < 1.6) | (np.abs(v - up) < 1.6) | (np.abs(v - hw + 2) < 2) | (np.abs(np.abs(u) - w*.17) < 1.1) | ((v > up) & (np.abs(np.abs(u) - w*.17 - (v - up)*.55) < 1.2))); im[tim] = c('leather0'); im[tim & ~shift(tim, 0, 1, False)] = c('leather1')
        im[rf] = c('umbra1'); im[rf & (u < 0)] = c('roof1'); s = ((v.astype(int) % 5 == 0) | ((u.astype(int) + (v.astype(int)//5 % 2)*3) % 7 == 0)); im[rf & s] = c('roof0'); top = rf & ~shift(rf, 1, 0, False); im[top] = c('roof3'); im[top & (u > 2)] = c('roof2'); low = rf & ~shift(rf, -1, 0, False); im[low] = c(INK)
        z = [(s_*w*.33, up*.5) for s_ in (-1, 1)] + [(s_*w*.33, up + (hw - up)*.48) for s_ in (-1, 1)] + [(0, up + (hw - up)*.48)] + ([(0, hw + hr*.30)] if kind else [])
        for i, (a, b) in enumerate(z):
            if i < 2 and (i + seed) % 2: d = (np.abs(u - a) < 5) & (v < up*.80) & (v > 0); im[d] = c(INK); im[d & (np.abs(u - a) < 4) & (v < up*.80 - 1)] = c('leather1'); im[d & (np.abs(u - a) < 1)] = c('leather0'); continue
            f = (np.abs(u - a) < 5.5) & (np.abs(v - b) < 7); g = (np.abs(u - a) < 4.4) & (np.abs(v - b) < 5.8); im[f] = c('leather1'); im[g] = c('umbra0'); im[g & (np.abs(u - a + v - b) < 1.2)] = c('umbra2')
            if i in lit: im[g] = c('flame2'); im[g & (v > b)] = c('flame3'); im[g & (v > b + 1) & (u < a)] = c('flame4'); im[(np.hypot(u - a + 1, v - b + 6) < 3) & g | (np.hypot(u - a + 1, (v - b + 1.6)) < 1.8) & g] = c('umber0')
            im[g & ((np.abs(u - a) < .6) | (np.abs(v - b) < .6))] = c('leather0'); im[(np.abs(u - a) < 7) & (np.abs(v - b + 8) < 1)] = c('leather2')
    for a in ((-2, 74, 62, 34, .0, 0, 4), (72, 56, 70, 40, .06, 1, 11), (134, 60, 54, 34, -.07, 0, 6), (196, 50, 74, 42, .05, 1, 3), (322, 58, 66, 44, -.09, 1, 8, (4,)), (384, 64, 52, 36, .07, 0, 13), (448, 52, 72, 40, -.05, 1, 5), (508, 58, 58, 32, .05, 0, 9), (562, 70, 66, 40, .0, 1, 2)): house(*a)
    cold = ~np.isin(im.view(np.uint32)[..., 0], cs('flame2 flame3 flame4').astype(np.uint8).view(np.uint32)); wx, wy = 316, 78
    d = np.hypot(X - wx, (Y - wy)*1.1); hal = cold & (Y < 129); im[hal & (d < 19) & (BAY > .30 + d/27)] = c('amber1'); im[hal & (d < 10) & (BAY > .15 + d/12)] = c('amber2')
    # street lamps. One of them has more elbows than a lamp should
    def lamp(x, y0, h, odd=False):
        pts = [(x, y0), (x, y0 - h*.4), (x, y0 - h*.75), (x, y0 - h)] if not odd else [(x, y0), (x - 3, y0 - h*.3), (x + 2, y0 - h*.55), (x - 2, y0 - h*.8), (x + 1, y0 - h)]
        for (a, b), (e, f) in zip(pts, pts[1:]): line(im, a, b, e, f, INK, 3); line(im, a, b, e, f, 'umbra3', 1)
        x, y = pts[-1]; rect(im, x - 5, int(y0) - 2, x + 7, int(y0), INK); y = int(y); rect(im, x - 4, y - 11, x + 7, y, INK); rect(im, x - 2, y - 9, x + 5, y - 1, 'umbra1'); rect(im, x - 2, y - 9, x, y - 1, 'umbra3'); rect(im, x - 5, y - 13, x + 8, y - 11, 'umbra2'); rect(im, x - 2, y - 16, x + 5, y - 13, INK); rect(im, x, y - 18, x + 3, y - 16, 'umbra2')
        if odd: im[y-6, x] = im[y-6, x+3] = c('bone3'); line(im, x + 4, y + 10, x + 11, y + 24, INK, 2); line(im, x + 11, y + 24, x + 8, y + 38, INK, 1); line(im, x + 4, y + 10, x + 11, y + 24, 'umbra2', 1)
    im[127:129] = c(INK); ground(im, v_base, v_path, 20, 129); im[129:143] = tiles(lambda v: v_path(15, v), 0, 14, 77, 8); dim = im[129:141]; z = (BAY[129:141] < .55 - (Y[129:141] - 129)/22); dim[z] = c('leather0'); im[141] = c('stone1'); im[142] = c('stone0'); im[143] = c(INK); im[160] = c('earth0'); im[161] = c('leaf1')
    lamp(166, 141, 58); lamp(256, 141, 60); lamp(424, 141, 62, True)
    rr = random.Random(2)      # the lit window lies in pieces on the wet stones
    for y in range(130, 159): n = 2 + rr.randint(0, 5) + (y - 130)//7; x = wx - n//2 + rr.randint(-3, 3); im[y, x:x+n] = c('amber2' if y % 3 else 'amber3') if y % 2 or y < 142 else im[y, x:x+n]
    d = [a for a in v_decor()]
    for x, n in ((60, 0), (150, 4), (232, 0), (396, 1), (470, 0), (330, 4)): put(im, d[n], x, 176 - (x % 7))
    for x0, s in ((0, 1), (W - 1, -1)):                # railings close by
        for i in range(0, 70, 9): x = x0 + s*(i + 2); h = 26 - i//5 + (i//9 % 3 == 1)*4; rect(im, x - 1, H - h, x + 2, H, INK); im[H-h-2:H-h, x] = c(INK); im[H-h:H, x-1] = c('umbra1')
        rect(im, min(x0, x0 + s*70), H - 10, max(x0, x0 + s*70) + 1, H - 7, INK)
    return im

def s_scene():
    im = new(H, W); hz = 104; im[:] = dith(Y/hz*5.0, 'void1 void2 umbra1 far1 far2 mist0'); sky = Y < hz; stars(im, sky, 50, 5, 60); mx, my, mr = 330, 70, 47; d = np.hypot(X - mx, Y - my); r = random.Random(12)
    im[sky & (d < 84 + BAY*24) & (BAY > .45)] = c('far2'); im[sky & (d < 66 + BAY*16) & (BAY > .40)] = c('umbra3'); im[sky & (d < 53 + BAY*6) & (BAY > .35)] = c('far4'); moon = sky & (d < mr); v = 3.2 - (X - mx + (Y - my)*1.1)/mr*1.1; im[moon] = dith(v - (d/mr)**4*.7, 'tallow2 bone2 bone3 straw4 linen4')[moon]
    for a, b, q in ((-16, -14, 9), (8, -22, 6), (14, 4, 11), (-8, 14, 7), (-26, 6, 5), (24, -10, 4), (2, -4, 4), (26, 20, 6)): e = np.hypot(X - mx - a, (Y - my - b)*1.15); im[moon & (e < q) & (BAY > .25)] = c('bone2'); im[moon & (e < q*.6) & (BAY > .5)] = c('tallow2'); im[moon & (np.abs(e - q) < .7) & (X - mx - a + Y - my - b > q*.5)] = c('linen4')
    for x, y, w in ((120, 30, 80), (430, 46, 90), (330, 88, 84), (40, 60, 60), (240, 62, 58), (520, 78, 64)):     # flat cloud, dark before the moon
        m = sky & (np.abs(Y - y - 1.5*np.sin(X*.07 + x)) < (3.4*(1 - ((X - x)/w)**2)).clip(0) + BAY*1.2 - .6) & (np.abs(X - x) < w); im[m] = c('umbra1'); im[m & ~shift(m, 1, 0, False)] = c('umbra2'); im[m & ~shift(m, 1, 0, False) & (d < 74)] = c('umbra4')
    # sea
    sea = (Y >= hz) & (Y < 131); im[sea] = dith((Y - hz)/27*2.4, 'umbra2 brine1 brine1 scarf0')[sea]; im[hz] = c('brine2')
    for _ in range(260): y = r.randrange(hz + 1, 131); n = 3 + (y - hz)//2 + r.randrange(7); x = r.randrange(-6, W); rect(im, x, y, x + n, y + 1, r.choice(('brine0', 'brine1', 'brine1', 'brine2', 'marsh1')))
    for y in range(hz, 143):
        for _ in range(5): w = 10 + (y - hz)*.75; x = int(mx + r.gauss(0, w*.5)); n = r.randint(2, 7); rect(im, x, y, x + n, y + 1, r.choice(('bone3', 'bone2', 'straw3', 'linen4')) if y < 132 else 'umbra3')
    # stacks and cliffs close the view at both ends
    l, gap = crag(27, 420); t = np.clip(np.abs(np.arange(W) - 262)/280, 0, 1); q = random.Random(4); h = np.zeros(W); x = 0
    while x < W:               # headlands that come down in steps
        n = q.randint(9, 26); h[x:x+n] = np.interp(t[min(x + n//2, W-1)], (0, .66, .72, .86, 1), (0, 0, 14, 44, 66)) + q.uniform(-6, 6); x += n
    stk = np.abs(np.arange(W) - 118) < 9; h[stk] = 30 - (np.abs(np.arange(W) - 118)[stk])*1.0; stk = np.abs(np.arange(W) - 474) < 7; h[stk] = 24 - np.abs(np.arange(W) - 474)[stk]
    for x in range(W):
        if h[x] > 3: h[x] += (x*7 % 3)*.8 + 2*np.sin(x*.4)
    head = (Y > 120 - h) & (Y < 121) & (h > 3); im[head] = dith(l*.9 + 1.0, 'void1 umbra0 umbra0 umbra1')[head]; im[head & (gap < 1.0)] = c('void1'); im[head & ~shift(head, 1, 0, False)] = c('umbra3'); im[head & ~shift(head, 2, 0, False) & shift(head, 1, 0, False)] = c('umbra1'); im[head & ~shift(head, 0, 1, True) | head & ~shift(head, 0, -1, True)] = c('umbra1')
    ft = head & (Y > 118); im[ft] = c('brine1'); im[ft & (np.sin(X*.9) + np.sin(X*.37) > -.2) & (Y > 119)] = c('brine3')
    # the wreck
    K, L_ = 'void0', 'umbra2'; bar = (np.abs(X - 300) < 118) & (Y > 122 + ((X - 300)/118)**2*6 + np.sin(X*.2)*.6) & (Y < 131); im[bar] = c('raven1'); im[bar & ~shift(bar, 1, 0, False)] = c('umbra4')
    hull = poly([(216, 126), (208, 106), (214, 92), (226, 101), (262, 108), (330, 111), (362, 106), (384, 90), (392, 92), (380, 118), (366, 126)]); im[hull] = c(K); im[hull & ~shift(hull, 1, 0, False)] = c('umbra3')
    for i in range(5): y = 108 + i*4; im[hull & (np.abs(Y - y - (X - 300)**2*-.0006) < .6)] = c('umbra0')
    for x, y, n in ((232, 108, 15), (238, 112, 11), (322, 113, 21), (328, 117, 12), (356, 109, 10)): g = hull & (np.abs(X - x - n/2) < n/2 + (yw % 2)) & (Y >= y) & (Y < y + 3); im[g] = c('umbra1'); im[g & (yw == y + 2)] = c('umbra2'); [rect(im, x + i, y, x + i + 1, y + 3, K) for i in range(3, n, 6)]      # strakes gone
    for i, x in enumerate((250, 266, 282, 298, 314, 330, 346)):        # ribs
        h = (34, 44, 26, 50, 46, 30, 38)[i]
        for j in range(h): a = x + (x - 300)*.10*np.sin(j/h*2.2) + 5*np.sin(j/h*3.1)*(1 if x > 300 else -1); w = 3 - (j > h*.6); rect(im, int(a), 111 - j, int(a) + w, 112 - j, K)
    line(im, 288, 114, 306, 14, K, 5); line(im, 289, 100, 306, 16, 'umbra2', 1); line(im, 268, 38, 346, 50, K, 3); line(im, 346, 50, 352, 58, K, 2); [line(im, a, 40 + (a - 268)//7, 300 + (a - 300)//4, 106, K, 1) for a in (270, 340)]
    line(im, 334, 49, 334, 56, K, 1); b = [2, 2, 3, 3, 4, 4, 4, 5, 5, 6, 7, 8]                        # a bell where the sail was
    for j, w in enumerate(b): rect(im, 334 - w, 56 + j, 335 + w, 57 + j, K)
    rect(im, 333, 68, 336, 71, K); [rect(im, 334 - b[j], 56 + j, 335 - b[j] + 1, 57 + j, 'brass1') for j in range(12)]
    for a, y0, n in ((276, 41, 16), (290, 44, 10), (318, 47, 13)):     # rags
        for j in range(n): rect(im, a + int(2*np.sin(j*.4)), y0 + j, a + 6 - j//4 + int(2*np.sin(j*.4)), y0 + j + 1, K)
    # tide line, mud, sand
    im[131:143] = tiles(lambda v: s_path(15, v), 0, 12, 31); edge = 131 + np.round(np.sin(np.arange(W)*np.pi/W*14)*1.4 + 1.5).astype(int)
    for x in range(W): im[128:edge[x], x] = c('brine1'); im[edge[x]-1, x] = c('brine4'); im[edge[x], x] = c('white3' if x*7 % 5 < 3 else 'brine3'); im[edge[x]+1, x] = c('raven1')
    im[143:161] = tiles(lambda v: s_path(15, v), 0, 18, 32, 12)
    for y in range(134, 160, 2):
        for _ in range(2): n = r.randint(3, 11); x = int(mx + r.gauss(0, 20)); rect(im, x, y, x + n, y + 1, 'umbra4' if y % 4 else 'bone2')
    im[161:H] = tiles(s_base, 0, H - 161, 33); e = 160 + np.round(np.cos(np.arange(W)*np.pi/W*9)*1.3).astype(int)
    for x in range(W): im[158:e[x], x] = im[158:e[x], x]; im[e[x], x] = c('raven0'); im[e[x]+1:162, x] = c('sand0')
    dd = s_decor(); [put(im, dd[n], x, y) for x, n, y in ((180, 0, 175), (420, 2, 176), (250, 1, 176), (476, 4, 172))]
    for i in range(46):                                # grass close by, against the light
        s = 1 if i % 2 else -1; x = (0 if s > 0 else W - 1) + s*int(abs(r.gauss(0, 34))); t = tuft(900 + i, 9, 12, 19, 'void0 void0 umbra0 umbra1', .8); put(im, t, x, H - 1)
    return im

LOBES = [(0, .47, .09), (-.38, .50, .085), (.39, .49, .08), (-.18, .52, .12), (.18, .51, .12), (-.29, .63, .12), (.30, .61, .12), (.03, .63, .15), (-.15, .74, .13), (.17, .73, .12), (0, .84, .13)]
def waxen(im, x, y, h, tones, seed):
    """A white tree that has begun to run: lobe over lobe, each with its own fringe. tones: line, deep, shade, body, light."""
    r = random.Random(seed); o, dp, s, b, l = tones; big = h > 44; v = (y - Y)/h; near = np.abs(X - x) < h*.6
    if x + h*.6 < 0 or x - h*.6 > W: return
    t = (np.abs(X - x - np.sin(v*5 + seed)*h*.022) < h*.042 + np.clip(.13 - v, 0, 1)*h*.55 - v*h*.012) & (v >= 0) & (v < .62)
    for k in (-1, 1): t |= (np.abs(X - x - k*(v - .30)*h*.62) < h*.020) & (v > .28) & (v < .60)
    im[grow(t) & ~t & near] = c(o); im[t] = c(s); im[t & (X - x - np.sin(v*5 + seed)*h*.022 < -h*.008)] = c(b); im[t & (X - x > h*.018)] = c(dp)
    if big: im[t & (np.abs((X - x + 2*np.sin(v*9)) % 4 - 1) < .5) & (np.sin(v*21 + X) > .1)] = c(b)
    for dx, hy, rad in LOBES:
        cx, cy, q = x + (dx + r.uniform(-.03, .03))*h, y - (hy + r.uniform(-.02, .02))*h, rad*h*r.uniform(.92, 1.12); nx, ny = (X - cx)/q, (Y - cy)*1.18/q; ry = 1 + .10*np.sin(np.arctan2(ny, nx)*5 + seed + dx*30); m = nx*nx + ny*ny < ry; drip = np.zeros((H, W), bool); tip = drip.copy(); step = 3 if big else 2; a = int(cx - q*.92)
        while a < cx + q*.92:
            y0 = cy + q/1.18*np.sqrt(max(0, 1 - ((a - cx)/q)**2)) - 2; L = h*(.03 + .15*r.random()**2.0); w = 1 + (h > 60 and r.random() < .55); drip[int(max(y0, 0)):int(max(y0 + L, 0)), max(a, 0):max(a + w, 0)] = True; tip[int(max(y0 + L - 2, 0)):int(max(y0 + L, 0)), max(a, 0):max(a + w, 0)] = True; a += step + r.choice((0, 0, 1))
        e = m | drip; im[grow(e) & ~e] = c(o if big else dp); li = -.62*nx - .74*ny + .16 + (BAY - .5)*.22 + .10*np.sin(X*.55 + ny*3); im[m] = c(b); im[m & (li < -.18)] = c(s); im[m & (li < -.72)] = c(dp); im[m & (li > .62)] = c(l); im[drip & ~m] = c(b); im[tip] = c(l) if big else c(b); im[drip & ~m & ~tip & (X > cx + q*.3)] = c(s)
def o_scene():
    im = new(H, W); im[:] = dith(Y/112*5.4, 'umbra0 umbra1 umbra2 far3 umbra3 ash1 raven4'); r = random.Random(6); d = np.hypot(X - 280, (Y - 98)*2.2); im[(d < 120 + BAY*60) & (Y < 112) & (BAY > .5)] = c('raven4'); im[(d < 60 + BAY*50) & (Y < 112) & (BAY > .45)] = c('ash2')      # something pale at the end of the rows
    gr = Y >= 110; im[gr] = dith((Y - 110)/20*2.0, 'raven4 ash1 umbra3')[gr]
    rows = []
    for z in np.arange(9.0, 1.0, -.62):                # rows run away to the middle
        for lane in (-3, -2, -1, 1, 2, 3, 4, -4): x = 280 + lane*150/z*1.0; rows.append((z, x, lane))
    for z, x, lane in rows:
        y = 106 + 25/z*1.0; h = 168/z*.80
        if h > 104 or x < -40 or x > W + 40 or (abs(x - 280) < 20 + 30/z): continue
        t = ('umbra3', 'umbra3', 'umbra3', 'raven4', 'ash2') if z > 6 else ('steel1', 'umbra3', 'umbra3', 'ash2', 'ash2') if z > 4.2 else ('stone1', 'steel1', 'raven4', 'ash2', 'ash3') if z > 2.7 else ('ash0', 'ash1', 'raven4', 'ash3', 'ash4')
        waxen(im, x + r.uniform(-1, 1)*8/z, y, h, t, int(z*10) + lane*7)
        if z in (rows[0][0],) : continue
    fog = (Y > 92) & (Y < 126) & (BAY < .42 - np.abs(Y - 110)/44 + .10*np.sin(X*.05) ); im[fog] = c('ash2')
    ground(im, o_base, o_path, 40, 129); im[(Y >= 122) & (Y < 129)] = c('umbra3'); q = (Y >= 122) & (Y < 129) & (BAY < .4); im[q] = c('ash1')
    for x in range(W):
        k = r.random()
        if k < .5: im[128 - int(k*8):129, x] = c('ash2' if k > .25 else 'raven4')
    for x in range(W): e = 143 + round(np.cos(x*np.pi/W*16)*.8); im[142:e, x] = c('umbra3'); im[e, x] = c('umber0'); im[e+1, x] = c('umber1'); e = 160 + round(np.cos(x*np.pi/W*11)*.9); im[e, x] = c('ash2'); im[e+1:e+3, x] = c('steel1')
    waxen(im, 34, 141, 132, ('ink4', 'raven3', 'ash2', 'bone3', 'white3'), 3); waxen(im, 530, 140, 126, ('ink4', 'raven3', 'ash2', 'bone3', 'white3'), 11)
    for x, y, n in ((34, 139, 4), (530, 139, 5)): [put(im, WAXY[(x + i) % 6], x + (i - 2)*15, y + 2 + i % 3) for i in range(n)]
    dd = o_decor(); [put(im, dd[n], x, y) for x, n, y in ((150, 0, 174), (236, 1, 176), (352, 0, 175), (420, 4, 176), (300, 2, 176))]
    for i in range(34): x = r.choice((0, W)) + int(r.gauss(0, 40)); put(im, tuft(950 + i, 8, 9, 15, 'umbra0 umbra1 umbra2 umbra3', .8), x, H - 1)
    bough = 7 + np.round(5*np.abs(np.cos(np.arange(W)*np.pi/W*3)) + 2*np.sin(np.arange(W)*.05)*np.sin(np.arange(W)*np.pi/W)).astype(int)      # a bough overhead
    for x in range(W):
        e = bough[x] - 3; im[0:e, x] = c('raven1'); im[e:e+2, x] = c('raven2')
        if x % 7 in (2, 3): L = 3 + (x//7*37 % 17)*(1 if x//7 % 3 else 2)//2; im[e:e+L, x] = c('tallow2' if x % 7 == 3 else 'bone3'); im[e+L-1, x] = c('bone4')
    return im

def cocoon2d(im, x, y, h, tones, seed, body=True):
    """Hangs from a thread at y. Someone is folded up inside."""
    r = random.Random(seed); o, s, b, l = tones; u, v = (X - x)/(h*.20), (Y - y)/h; g = np.where(v < .34, np.sin(np.clip(v/.34, 0, 1)*np.pi/2)**.9, np.sqrt(np.clip(1 - ((v - .34)/.66)**2, 0, 1))); m = (v > 0) & (v < 1) & (np.abs(u) < g); im[grow(m) & ~m] = c(o); sh = u + .35*(v - .4) + (BAY - .5)*.25; im[m] = c(b); im[m & (sh > .30)] = c(s); im[m & (sh < -.42)] = c(l)
    if body:
        q = (np.hypot(u/.46, (v - .27)/.105) < 1) | ((np.abs(u) < .62 - np.abs(v - .52)*.6) & (v > .38) & (v < .80)); im[m & q] = c(s); im[m & q & (sh > .05)] = c(o); im[m & (np.hypot(u/.30, (v - .27)/.065) < 1) & (BAY > .3)] = c(o)
    for i in range(max(3, int(h/9))): a = .12 + .8*i/max(3, int(h/9)); im[m & (np.abs(v - a - u*.10*(1 if i % 2 else -1)) < .5/h)] = c(l if i % 2 else s)
    line(im, x, 0, x, y, l if h > 40 else b); [line(im, x + r.randint(-3, 3), y + h*.1, x + r.randint(-int(h*.7), int(h*.7)), 0, s) for _ in range(2)] if h > 40 else None
def crag(seed, n=900):         # a cliff of facets, on the whole picture
    r = np.random.default_rng(seed); sx, sy = r.uniform(-10, W + 10, n), r.uniform(-10, H + 10, n); best = np.full((H, W), 1e9); second = best.copy(); dx = np.zeros((H, W)); dy = dx.copy(); q = dx.copy(); t = r.random(n)
    for i in range(n):
        d = (X - sx[i])**2 + ((Y - sy[i])*.75)**2; k = d < best; second = np.where(k, best, np.minimum(second, d)); best = np.where(k, d, best); dx = np.where(k, X - sx[i], dx); dy = np.where(k, Y - sy[i], dy); q = np.where(k, t[i], q)
    return -(dx*.6 + dy*.7)/9 + (q - .5)*1.1, np.sqrt(second) - np.sqrt(best)
def m_scene():
    im = new(H, W); d = np.hypot((X - 290)*.62, (Y - 72)); im[:] = dith(4.3 - d/34, 'void0 void1 umbra0 umbra1 umbra2'); l, gap = crag(4); far = l*.8 + 3.4 - d/40; im[:] = dith(far, 'void0 void1 umbra0 umbra1 far2'); im[(gap < 1.1) & (d < 110)] = c('umbra0'); r = random.Random(3)
    x, y, s = 168, 22, 1       # a stair crossing the far wall
    while y < 122:
        n = (11, 10, 9, 8)[min((y - 22)//26, 3)] + 6
        for i in range(n):
            rect(im, x, y, x + 5, y + 2, 'umbra3'); rect(im, x, y + 2, x + 5, y + 5, 'void1')
            if i % 4 == 1: rect(im, x + 2, y - 7, x + 3, y, 'umbra2')
            x += 5*s*2//2; y += 2 if i % 3 else 1
        rect(im, x - 6, y, x + 12, y + 3, 'umbra3'); rect(im, x - 6, y + 3, x + 12, y + 6, 'void1'); line(im, x - 4, y + 4, x - 4, y + 13, 'umbra1'); y += 3; s = -s
    rect(im, 243, 74, 247, 79, INK); rect(im, 244, 75, 246, 78, 'flame3'); e = np.hypot(X - 245, Y - 76); im[(e > 3) & (e < 7 + BAY*7) & (BAY > .55)] = c('amber1')       # somebody is still down there
    T1, T2, T3 = ('umbra0', 'umbra1', 'umbra2', 'umbra3'), ('umbra0', 'raven2', 'raven3', 'raven4'), ('ink2', 'tallow1', 'bone2', 'bone4')
    for x, y, h in ((214, 26, 28), (262, 12, 24), (318, 30, 30), (356, 14, 26), (386, 40, 28), (190, 52, 26), (300, 58, 22)): cocoon2d(im, x, y, h, T1, x, False)
    for x, y, h in ((170, 18, 48), (236, 34, 44), (340, 22, 50), (412, 26, 46)): cocoon2d(im, x, y, h, T2, x)
    # near walls, propped
    lx = 96 + 16*np.sin(yw[:, 0]*.05) + 5*np.sin(yw[:, 0]*.21); rx = W - 92 - 14*np.sin(yw[:, 0]*.043 + 1) - 5*np.sin(yw[:, 0]*.24); side = (X < lx[:, None] + BAY*2) | (X > rx[:, None] - BAY*2); im[side] = dith(l*1.1 + 2.0 - np.where(X < 280, 0, .35) - np.clip(Y - 100, 0, 40)/40, 'void1 umbra0 umbra1 umbra2 umbra3')[side]; im[side & (gap < 1.2)] = c('void1'); rimr = side & ~(shift(side, 0, -1, True) & shift(side, 0, 1, True)); im[rimr] = c('umbra3')
    top = Y < 9 + 4*np.cos(X*np.pi/W*6) + 3*np.sin(X*.13)*np.sin(X*np.pi/W); im[top] = c('void0'); im[top & ~shift(top, -1, 0, False)] = c('umbra1')
    for x0, x1 in ((0, 118), (W - 116, W)): rect(im, x0, 24, x1, 34, 'leather0'); rect(im, x0, 25, x1, 33, 'leather1'); rect(im, x0, 25, x1, 27, 'leather2'); [rect(im, a, 29, a + 9, 30, 'leather0') for a in range(x0 + 5, x1 - 9, 17)]
    for x in (0, 84, W - 90, W - 8): rect(im, x - 1, 33, x + 10, 129, 'leather0'); rect(im, x, 33, x + 9, 129, 'leather1'); rect(im, x, 33, x + 3, 129, 'leather2'); [rect(im, x + 5, y, x + 6, y + 9, 'leather0') for y in range(40, 120, 17)]; [line(im, x + (9 if x < 280 else 0), 46 + i, x + (22 if x < 280 else -12), 33 + i, 'leather1' if i < 4 else 'leather0') for i in range(5)] if 0 < x < W - 8 else None
    cocoon2d(im, 40, 30, 74, T3, 5); cocoon2d(im, 500, 30, 82, T3, 9); cocoon2d(im, 446, 28, 60, T3, 14); cocoon2d(im, 136, 6, 66, T3, 21)
    ground(im, m_base, m_path, 50, 128); im[126:128] = c('umbra3'); im[128:131] = c('umbra1'); im[131] = c('umbra0'); pit = (Y > 122 + 2*np.sin(X*.11)) & (Y < 127) & ~side; im[pit] = c('void0'); im[143] = c('umbra0'); im[160] = c('raven1'); im[161] = c('far1')
    dd = m_decor(); [put(im, dd[n], x, y) for x, n, y in ((120, 1, 176), (214, 4, 175), (300, 0, 176), (360, 3, 176), (456, 1, 175))]
    for _ in range(46): x, y = r.randrange(110, 450), r.randrange(16, 122); im[y, x] = c(r.choice(('umbra3', 'umbra4', 'bone1')))
    for x, y, k in ((206, 70, 0), (368, 60, 1), (292, 40, 0), (330, 96, 1), (252, 104, 0)): im[y, x-2:x+3] = c('bone2'); im[y-1-k, x-2] = im[y-1-k, x+2] = c('bone3'); im[y, x] = c('umber0')       # moths
    for x0, s in ((0, 1), (W - 1, -1)):
        for i in range(84): h = int(15*(1 - i/84) + 5*np.sin(i*.35) + 3*(i % 9 < 3)); rect(im, x0 + s*i, H - max(h, 0), x0 + s*i + 1, H, 'void0'); im[H - max(h, 1), x0 + s*i] = c('umbra1')
    return im

def h_scene():
    """One long room, worked out as a corridor seen from its middle."""
    cx, hz = 280, 103; dx = np.abs(X - cx) + .5; dy = hz - Y; A = 1.0; F, CE = .105, 1.62; wall = 1/dx; fl = np.where(dy < 0, F/np.maximum(-dy, .01), 1e9); ce = np.where(dy > 0, CE/np.maximum(dy, .01), 1e9); z = np.minimum(np.minimum(wall, fl), ce); end = 1/44; back = z > end; z = np.minimum(z, end)
    isw, isf, isc = (wall <= fl) & (wall <= ce) & ~back, (fl < wall) & (fl <= ce) & ~back, (ce < wall) & (ce < fl) & ~back; r_ = dy*z; k = (z - 1/300)/(end - 1/300); s = (z - .00318)/.00352; n = np.floor(s); u = s - n; im = new(H, W); im[:] = c(INK)
    # walls: dado, paper, frames
    sh = 3.5 - k*2.6; im[isw] = dith(sh*.62 + .1, 'raven0 shroud0 plum1 shroud1')[isw]; pat = (((s*9) % 1 > .5) ^ ((r_*14) % 1 > .5)); im[isw & pat & (k < .55)] = dith(sh*.55, 'raven0 shroud0 shroud1 shroud1')[isw & pat & (k < .55)]
    dado = isw & (r_ < .05); im[dado] = dith(sh*.9, 'raven0 leather0 leather0 leather1')[dado]; im[isw & (np.abs(r_ - .05) < .012 + .0006/z*.02)] = dith(sh*.9, 'leather0 leather1 leather1 leather2')[isw & (np.abs(r_ - .05) < .012 + .0006/z*.02)]; im[dado & (np.abs((s*6) % 1 - .5) < .1)] = c('leather0')
    um = np.abs(u - .5); ar = .80 - np.where(um < .30, .16*(um/.30)**2.4, 9); fr = isw & (um < .345) & (r_ > -.02) & (r_ < .85 - .16*np.clip(um/.345, 0, 1)**2.4); gl = isw & (um < .30) & (r_ > .015) & (r_ < ar); im[fr] = dith(sh*1.0 + .2, 'leather0 brass0 brass1 brass2')[fr]; e = fr & ~shift(fr, 1, 0, True); im[e] = dith(sh + .8, 'leather0 brass0 brass1 brass2 brass3')[e]; li = np.where(X < cx, u, 1 - u); im[fr & (k < .3)] = c('brass1'); im[fr & (k < .3) & (np.abs(um - .3225) < .012)] = c('brass0'); im[fr & (k < .3) & (li < .5) & (um > .333)] = c('brass3'); im[fr & (k < .3) & (um > .308) & (um < .3225) & (li > .5)] = c('brass2'); im[fr & (k < .3) & (r_ < .015) & (r_ > .003)] = c('brass2')
    im[gl] = dith(np.clip(sh*.75 + (r_ - .2)*1.3 - .4, 0, 3), 'raven0 umbra0 umbra1 umbra2')[gl]; q = (r_*1.0 + li*1.4) % .55; im[gl & (q < .06) & (k < .7)] = c('umbra2'); im[gl & (q > .10) & (q < .125) & (k < .5)] = c('umbra3'); ed = gl & ~shift(gl, 0, 1, True) | gl & ~shift(gl, 0, -1, True); im[ed] = c(INK)
    side = np.where(X < cx, -1, 1)
    def person(nn, sd, uu, tones, hgt=.40, wd=1., eyes=None):          # an echo in the glass
        p = gl & (n == nn) & (side == sd); a = (li - uu)*1.35/wd; v = r_/hgt; m = p & ((np.hypot(a/.050, (v - .86)/.125) < 1) | ((np.abs(a) < .045 + .06*np.clip(.76 - v, 0, .12)/.12 + .03*np.clip(.5 - v, 0, 1)) & (v < .77))); im[m] = c(tones[0]); im[m & (a < -.015)] = c(tones[1]); f = p & (np.hypot((a + .005)/.034, (v - .86)/.088) < 1); im[f] = c(tones[2])
        if eyes: im[f & (np.abs(v - .885) < .013) & (np.abs(np.abs(a) - .012) < .006)] = c(eyes)
    person(0, 1, .47, ('umbra2', 'umbra3', 'umbra4'), .44); person(1, 1, .42, ('umbra0', 'umbra1', 'bone2'), .46, 1.1, INK); person(1, -1, .52, ('umbra2', 'umbra3', 'umbra4'), .42); person(2, -1, .5, ('umbra2', 'umbra2', 'umbra3'), .42)
    cr = gl & (n == 0) & (side == -1); v0, u0 = .42, .50; an = np.arctan2(r_ - v0, (li - u0)*1.3); ra = np.hypot(r_ - v0, (li - u0)*1.3); im[cr & (np.abs((an*7/np.pi + 2.2*np.sin(an*3)) % 1 - .5) < .035 + .004/(ra + .02)*.2)] = c('umbra4'); im[cr & (np.abs(ra - .11 - .02*np.sin(an*5)) < .006)] = c('umbra4'); im[cr & (ra < .055 + .02*np.sin(an*4))] = c('leather0')       # one is broken
    pil = isw & (um > .43); im[pil] = dith(sh*.9, 'raven0 leather0 leather1 leather2')[pil]; im[pil & (um > .485)] = dith(sh*.9 + .6, 'raven0 leather0 leather1 leather2 leather3')[pil & (um > .485)]
    sc = isw & (k < .75) & (r_ > .30) & (r_ < .315) & (um > .40); im[sc] = c('brass2'); cd = isw & (k < .6) & (r_ > .315) & (r_ < .36) & (np.abs(np.abs(um - .455) - .02) < .009); im[cd] = c('linen2')
    # ceiling and floor
    bm = (z*900) % 1; im[isc] = dith(sh*.55, 'raven0 raven0 leather0 raven1')[isc]; im[isc & (bm < .30)] = dith(sh*.8, 'raven0 leather0 leather1 leather1')[isc & (bm < .30)]
    xf = (X - cx)*z; b = np.floor(xf*26); im[isf] = dith(sh*.95 + ((b*7) % 3 - 1)*.25, 'raven0 leather0 leather1 umber1 earth1')[isf]; im[isf & ((xf*26) % 1 < .10 + 1.4*z*0) & (k < .5)] = c('leather0'); im[isf & (((z*620 + b*.37) % 1) < .035) & (k < .4)] = c('leather0')
    cp = isf & (np.abs(xf) < .215); im[cp] = dith(sh*.85, 'coat0 coat1 coat1 coat2')[cp]; im[isf & (np.abs(np.abs(xf) - .20) < .011)] = dith(sh, 'brass0 brass1 brass2 brass2')[isf & (np.abs(np.abs(xf) - .20) < .011)]
    rf = isf & (dy > -26) & (np.abs(xf) > .3) & (um < .30); im[rf & (BAY < .30)] = c('umbra1')            # mirrors lie on the polish
    # the end wall: a tall window with a cold night in it
    w, y0 = 13, 40; im[back] = dith(np.clip((Y - 34)/50, 0, 1.6), 'raven0 shroud0 leather0')[back]; wn = back & (np.abs(X - cx) < w) & (Y > y0 - np.sqrt(np.clip(w*w - (X - cx)**2, 0, None))*.9) & (Y < 97); im[grow(grow(wn)) & ~wn & back] = c('leather1'); im[wn] = dith((Y - 28)/70*3.6 + .3, 'umbra1 umbra2 umbra3 umbra4 steel3')[wn]; im[wn & ((np.abs(X - cx) < .8) | (yw % 17 == 3))] = c('leather0')
    lt = isf & (np.abs(X - cx) < 9 + (-dy)*.75) & (dy < -5); im[lt & (BAY < .34 - (-dy)/110)] = c('umbra3')
    f = back & (np.hypot(X - cx - 3, Y - 82) < 2.4) | back & (np.abs(X - cx - 3) < 2.4 + (Y - 84)*.12) & (Y > 84) & (Y < 107); im[f] = c(INK)       # and someone before it
    # nearer floor, runner
    ground(im, h_base, h_path, 60, 134, 7); im[132] = c('leather0'); im[133] = c('leather2'); im[129:132][:, :] = im[129:132]; im[142] = c('leather1'); im[143] = c('leather0'); im[144] = c('brass2'); im[145] = c('brass1'); im[144, ::4] = c('brass3'); im[158] = c('brass1'); im[159] = c('brass2'); im[159, 2::4] = c('brass3'); im[160] = c('leather0'); im[161] = c('leather1')
    dd = h_decor(); [put(im, dd[q_], x, y) for x, q_, y in ((110, 0, 176), (190, 1, 176), (344, 2, 175), (410, 3, 176), (276, 0, 177))]
    for x0, s_ in ((0, 1), (W - 1, -1)):               # chairs under dust sheets, close by
        for i in range(74): h = int(19*np.exp(-((i - 20)/17)**2) + 27*np.exp(-((i - 4)/9)**2) + 9*np.exp(-((i - 52)/13)**2)); x = x0 + s_*i; rect(im, x, H - h, x + 1, H, 'raven0'); im[max(H - h, 0):H - h + 1, x] = c('raven2'); rect(im, x, H - h + 4 + i*7 % 5, x + 1, H, INK) if i % 6 < 2 else None
    return im

def c_scene():
    im = new(H, W); hz = 101; im[:] = dith(Y/hz*4.9, 'void0 void1 void1 void2 void2 dawn0'); stars(im, Y < 80, 130, 9, 76); r = random.Random(15); warm = np.exp(-((X - 300)/190)**2)
    sky = Y < hz; v = (Y - 80 + warm*13)/33*5.6; band = sky & (Y > 82 - warm*8); im[band] = dith(v - 1.2, 'void2 dawn0 dawn0 dawn1 dawn2 dawn3 dawn4')[band]; im[(Y >= hz - 2) & (Y < hz)] = dith(warm*2.6 + 2.6, 'dawn1 dawn1 dawn2 dawn3 dawn4 dawn4')[(Y >= hz - 2) & (Y < hz)]
    for x, y, s in ((70, 20, 1), (212, 12, 1), (356, 28, 1), (470, 14, 1), (498, 44, 0), (128, 46, 0)): im[y, x] = c('white4'); [im.__setitem__((y + a, x + b), c('void4')) for a, b in N4] if s else None
    for x, y, w in ((430, 80, 70), (150, 86, 90), (300, 74, 50), (30, 74, 50)): m = (np.abs(Y - y) < (2.2*(1 - ((X - x)/w)**2)).clip(0) + BAY - .5) & (np.abs(X - x) < w); im[m] = c('void3'); im[m & ~shift(m, -1, 0, False)] = c('dawn1')
    # cloud sea, bank before bank
    for j, (y, lo, hi, tones, seed) in enumerate(((103, 3, 6, ('dawn1', 'dawn0', 'void3', 'void3'), 3), (107, 4, 9, ('dawn1', 'dawn0', 'void3', 'void2'), 5), (113, 6, 12, ('dawn1', 'dawn0', 'void3', 'void2'), 7), (121, 8, 14, ('dawn0', 'void3', 'void2', 'void2'), 11))):
        q = random.Random(seed); m = np.zeros((H, W), bool); li = np.full((H, W), -9.); xs_ = -10
        while xs_ < W + 20:    # heads of cloud; the outer ones tower
            rad = q.uniform(lo, hi)*(1 + .9*(abs(xs_ - 285)/285)**3*(j < 2)); cy = y + rad*.30; nx, ny = (X - xs_)/rad, (Y - cy)*1.35/rad; e = nx*nx + ny*ny < 1; k = np.where(X < 300, nx, -nx)*.5 - ny*.9; li = np.where(e, np.maximum(li, k) if j % 2 else k, li); m |= e; xs_ += rad*q.uniform(.75, 1.25)
        fill = (Y > y + 3) & (Y < 134) & ~m; li[fill] = -.6; m |= fill; m &= Y < 134; im[m] = dith(2.3 - li*2.0 - warm*.8*(Y < 118) + (Y - y)/14, ' '.join(tones))[m]; t = m & ~shift(m, 1, 0, False); im[t] = c(tones[0]); im[t & (np.abs(X - 300) < 170)] = c('dawn2'); im[t & (np.abs(X - 300) < 100 - j*16)] = c('dawn3')
    # the dead lamp's own shadow stands on the cloud
    sp = (np.abs(X - 118) < 5 + (Y < 118)*0) & (Y > 100) & (Y < 134) | (np.hypot((X - 118)/11, (Y - 102)/9) < 1); im[sp & chk & (Y > 103)] = c('void2')
    # gallery rail
    K = 'umbra0'; rect(im, 0, 104, W, 108, K); rect(im, 0, 104, W, 105, 'umbra3'); rect(im, 0, 105, W, 106, 'umbra1'); im[104, 180:420] = c('dawn2'); rect(im, 0, 127, W, 130, K); rect(im, 0, 127, W, 128, 'umbra2')
    for x in range(0, W + 1, 14):
        big = x % 70 == 0; w = 3 if big else 1; rect(im, x - w, 101 if big else 108, x + w + (not big), 131, K); rect(im, x - w, 108, x - w + 1, 127, 'umbra2')
        if big: im[(np.hypot(X - x, Y - 98) < 4.2)] = c('brass1'); im[(np.hypot(X - x + 1, Y - 97) < 2.2)] = c('brass2'); im[97, max(x-2, 0):x] = c('brass3')
        else: im[(np.abs(np.hypot(X - x - .5, (Y - 118)) - 3.4) < .8)] = c(K)
    a = slice(300, 336); im[104:108, 304:330] = np.where(((X + Y)[104:108, 304:330, None] % 9 < 4), c('umbra1'), im[104:108, 304:330])       # a section has been bent outwards
    # iron pillars and the eave of the lamp house
    for x in (0, W):
        for u in range(-26, 27):
            if 0 <= x + u < W: s = 1 - abs(u + 6)/26; t = ('void0', 'umbra0', 'umbra1', 'umbra2')[min(3, int(max(s, 0)*3.9))]; im[0:131, x+u] = c(t); im[0:131, x+u] = c('umbra0') if abs(u) in (9, 17) else im[0:131, x+u]
        for y, h, g in ((22, 5, 29), (96, 6, 29), (122, 9, 31)): rect(im, x - g, y, x + g, y + h, 'brass0'); rect(im, x - g, y, x + g, y + h - 2, 'brass1'); rect(im, x - g, y, x + g, y + 1, 'brass2')
        for y in range(32, 96, 12): [rect(im, x + q, y, x + q + 2, y + 2, 'umbra3') for q in (-22, 20)]
    ev = np.round(13 - 8*np.sin(np.arange(W)*np.pi/W)).astype(int)
    for x in range(W): im[0:ev[x], x] = c('void0'); im[ev[x]-3:ev[x], x] = c('umbra1'); im[ev[x], x] = c('brass1' if x % 12 else 'brass3'); im[ev[x]+1, x] = c('void0')
    for x, n in ((64, 26), (112, 16), (420, 20), (486, 30), (176, 10)):            # small dead lanterns on chains
        for i in range(n): im[ev[x] + 1 + i, x + (i % 2)] = c('umbra3' if i % 2 else 'umbra2')
        y = ev[x] + n; rect(im, x - 3, y, x + 5, y + 2, 'brass1'); rect(im, x - 3, y + 2, x + 5, y + 9, 'void0'); rect(im, x - 1, y + 3, x + 1, y + 8, 'umbra2'); rect(im, x - 3, y + 9, x + 5, y + 11, 'brass1'); rect(im, x - 4, y + 2, x - 3, y + 9, 'brass0'); rect(im, x + 5, y + 2, x + 6, y + 9, 'brass0')
    ground(im, c_base, c_path, 70, 131, 7); im[130] = c(INK); im[131:134] = c('stone3'); im[131] = c('stone4'); im[134] = c('stone0'); im[142] = c('steel0'); im[143] = c('brass1'); im[143, ::6] = c('brass3'); im[144] = c('steel0'); im[159] = c('brass1'); im[159, 3::6] = c('brass3'); im[160] = c('steel0')
    dd = c_decor(); [put(im, dd[q], x, y) for x, q, y in ((96, 0, 176), (200, 1, 176), (330, 3, 177), (410, 2, 175), (470, 4, 176))]
    for x0, s in ((0, 1), (W - 1, -1)):
        for i in range(64): h = int(13*(1 - i/64) + 4*(i % 13 < 7) + 3*(i % 29 < 9)); rect(im, x0 + s*i, H - h, x0 + s*i + 1, H, 'void0'); im[H - h, x0 + s*i] = c('umbra2')
    return im
for _q, _f in ((VILLAGE, v_scene), (SHORE, s_scene), (ORCHARD, o_scene), (MINE, m_scene), (HALL, h_scene), (CROWN, c_scene)): _q['scene'] = _f


THEMES = {'village': VILLAGE, 'shore': SHORE, 'orchard': ORCHARD, 'mine': MINE, 'hall': HALL, 'crown': CROWN}

def sheet(q):
    cat = lambda f, n=16: np.concatenate([f(i) for i in range(n)], 1); det = new(T, T*16)
    for i, a in enumerate(q['decor']()): h, w = a.shape[:2]; det[(T-h)//2:(T-h)//2+h, i*T+(T-w)//2:i*T+(T-w)//2+w] = a
    return np.concatenate([cat(q['base']), cat(q['path']), cat(q['tall'])] + [cat(lambda m: q['water'](m, t)) for t in range(4)] + [cat(lambda v: q['path'](15, v))] + [cat(lambda v: q['water'](15, t, v)) for t in range(4)] + [det, cat(q['top']), cat(q['face'])], 0)
if __name__ == '__main__':
    dst = sys.argv[1]
    for k in sys.argv[2:] or THEMES:
        q = THEMES[k]; Image.fromarray(sheet(q)).save(f"{dst}/tiles{q['n']}.png", optimize=True)
        if 'scene' in q: Image.fromarray(q['scene']()).save(f"{dst}/battle_bg{q['n']}.png", optimize=True)
