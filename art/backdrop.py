"""Battle backdrop at dusk plus small effect sheets."""
import numpy as np, random, sys
from PIL import Image
from pixelize import PAL, LUT, shift, N4
from terrain import grass, path, tree, details, R, col
W, H = 560, 176; Y, X = np.mgrid[0:H, 0:W].astype(float); rng = np.random.default_rng(12); rnd = random.Random(12)
B8 = np.array([[0,32,8,40,2,34,10,42],[48,16,56,24,50,18,58,26],[12,44,4,36,14,46,6,38],[60,28,52,20,62,30,54,22],[3,35,11,43,1,33,9,41],[51,19,59,27,49,17,57,25],[15,47,7,39,13,45,5,37],[63,31,55,23,61,29,53,21]])/64
BAY = np.tile(B8, (H//8 + 1, W//8 + 1))[:H, :W]
def ridge(base, amp, seed, waves):
    r = np.random.default_rng(seed); return base - amp*sum(a*np.sin(2*np.pi*f*np.arange(W)/W + r.uniform(0, 6.3)) for f, a in waves)
def scene(dst):
    im = np.zeros((H, W, 4), np.uint8); v = np.clip(Y/92*4.1 - .1, 0, 3.999); st = (v.astype(int) + ((v % 1) > .30 + BAY*.4)).clip(0, 4); im[:] = LUT[R['dusk'], st]
    for _ in range(46): x, y = rnd.randrange(W), rnd.randrange(34); im[y, x] = col('white', rnd.choice((0, 1, 3)))
    # long flat clouds, lit from beneath by the last light
    for cx, cy, w in ((90, 44, 70), (215, 30, 46), (330, 54, 88), (470, 38, 62), (30, 66, 44), (400, 72, 50), (250, 70, 40)):
        m = np.zeros((H, W), bool)
        for i in range(9): a = cx + (i - 4)*w/6 + rng.uniform(-3, 3); q = 1 - abs(i - 4)/5; m |= ((X - a)/(w*.20))**2 + ((Y - cy)/(2.5 + 5*q*rng.uniform(.6, 1)))**2 < 1
        m &= Y < cy + 3; deep = 0 if cy < 45 else 1 if cy < 60 else 2; im[m] = col('dusk', deep); im[m & ~shift(m, -1, 0, False)] = col('dusk', 4); im[m & shift(m, -1, 0, False) & ~shift(m, -3, 0, False)] = col('dusk', min(deep + 1, 4))
    h1 = ridge(88, 5, 3, ((2, 1), (5, .6), (11, .25))); h2 = ridge(97, 4, 9, ((3, 1), (7, .5), (17, .3)))
    im[Y > h1] = col('far', 3); im[(Y > h1) & (Y < h1 + 1.2)] = col('far', 4); im[Y > h2] = col('far', 2)
    # the great lantern, far off on the ridge
    tx, ty = 392, int(h1[392]); im[ty-24:ty+4, tx-4:tx+5] = col('far', 1); im[ty-27:ty-24, tx-6:tx+7] = col('far', 0); im[ty-33:ty-27, tx-3:tx+4] = col('flame', 3); im[ty-32:ty-28, tx-1:tx+2] = col('flame', 4)
    for i in range(5): im[ty-34-i, tx-5+i:tx+6-i] = col('far', 0)
    halo = (np.hypot(X - tx, Y - (ty - 30)) < 15 + BAY*9) & (im[..., 3] > 0); sky = Y < h1; im[halo & sky & ((np.hypot(X - tx, Y - (ty - 30)) > 7)) & (BAY > .45) & ~((abs(X - tx) < 7) & (Y > ty - 39))] = col('dusk', 4)
    # marsh water holding the sky
    wt = 104; bot = 128; s = (Y >= wt); im[s] = col('far', 1); v = np.clip(3.6 - (Y - wt)/(bot - wt)*3.4, 0, 3.99); q = (v.astype(int) + ((v % 1) > BAY)).clip(0, 4)
    im[s & (Y < bot)] = LUT[R['dusk'], q][s & (Y < bot)]
    for _ in range(120): y = rnd.randrange(wt + 1, bot); n = 3 + (y - wt)//2 + rnd.randrange(6); x = rnd.randrange(W - n); im[y, x:x+n] = col('dusk', rnd.choice((1, 2, 4)) if y < 114 else rnd.choice((0, 1, 3)))
    for y in range(wt + 1, bot): n = 2 + (y*7 % 5); im[y, tx - n:tx + n + 1] = col('flame', 3 if y % 2 else 2)
    # clumped treeline on the far bank
    tops = ridge(97, 3, 21, ((4, 1), (9, .8), (23, .7), (41, .5)))
    for x in range(W):
        a = int(tops[x]) if not 372 < x < 414 else 101; im[a:wt+1, x] = col('leaf', 0); im[a, x] = col('leaf', 1); 
        if (x*7) % 5 < 2: im[a+1:a+3, x] = col('leaf', 1)
    im[wt+1, :] = col('far', 0)
    # near ground
    g0 = np.round(ridge(127, 1.2, 5, ((6, 1), (15, .6)))).astype(int); T = 32
    G = np.concatenate([np.concatenate([grass(rnd.randrange(16)) for _ in range(W//T + 1)], 1) for _ in range(3)], 0)[:, :W]
    E = np.concatenate([path(15, rnd.randrange(16)) for _ in range(W//T + 1)], 1)[:, :W]
    for x in range(W):
        y0 = g0[x]; im[y0:, x] = G[(np.arange(y0, H) - 100) % 96, x]; im[y0, x] = col('turf', 4); k = (x*13) % 7
        if k < 3: im[y0 - 1 - k % 2:y0, x] = col('turf', 4 if k else 3)
    p0 = np.round(ridge(137, 1.5, 8, ((5, 1), (13, .8), (37, .5)))).astype(int); p1 = np.round(ridge(159, 1.7, 14, ((4, 1), (12, .8), (33, .5)))).astype(int)
    for x in range(W): im[p0[x]:p1[x], x] = E[np.arange(p0[x], p1[x]) % T, x]; im[p0[x], x] = col('earth', 1); im[p0[x]+1, x] = col('earth', 2); im[p1[x]-1, x] = col('earth', 2); im[p1[x], x] = col('turf', 4); im[p1[x]+1:p1[x]+3, x] = col('turf', 1)
    im = Image.fromarray(im); o = lambda s: Image.fromarray(s) if isinstance(s, np.ndarray) else s
    put = lambda s, x, y: im.alpha_composite(o(s).crop((max(-x, 0), 0, min(o(s).width, W - x), min(o(s).height, H - y))), (max(x, 0), y))
    put(tree(5, 'leaf'), 28, 66); put(tree(6, 'amber'), 66, 70); put(tree(9, 'leaf'), 470, 67); put(tree(12, 'amber'), 512, 69); put(tree(13, 'leaf'), -18, 72)
    ruin, post = Image.open(dst + '/ruin.png'), Image.open(dst + '/post.png'); put(ruin, 398, 56); put(post, 110, 74)
    d = details()
    for x, n in ((150, 'stones'), (238, 'flowers'), (330, 'stones'), (426, 'flowers'), (20, 'flowers')): put(d[n], x, 148)
    # tall reeds in front, out of focus in shadow
    a = np.array(im); r = random.Random(5)
    for x in list(range(0, W, 3)):
        c = abs(x - W/2)/(W/2); h = int(4 + 10*c*r.random() + 14*max(0, c - .55)*r.random()); b = r.choice((-1, 0, 1))
        for q in range(h):
            X_ = x + (b if q > h*.6 else 0)
            if 0 <= X_ < W: a[H-1-q, X_] = col('leaf', 0 if q < h - 2 else 1)
    Image.fromarray(a).save(dst + '/battle_bg.png', optimize=True)

DIG = ["01110 10001 10001 10001 10001 10001 01110", "00100 01100 00100 00100 00100 00100 01110", "01110 10001 00001 00110 01000 10000 11111", "11110 00001 00001 01110 00001 00001 11110", "00010 00110 01010 10010 11111 00010 00010",
       "11111 10000 11110 00001 00001 10001 01110", "01110 10000 10000 11110 10001 10001 01110", "11111 00001 00010 00010 00100 00100 00100", "01110 10001 10001 01110 10001 10001 01110", "01110 10001 10001 01111 00001 00001 01110"]
def digits(dst):
    out = []
    for d in DIG:
        m = np.zeros((18, 14), bool)
        for y, r in enumerate(d.split()):
            for x, c in enumerate(r): m[2+y*2:4+y*2, 2+x*2:4+x*2] = c == '1'
        im = np.zeros((18, 14, 4), np.uint8); o = np.zeros_like(m)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1): o |= shift(m, dy, dx, False)
        im[o] = col('ink', 0); yy = np.arange(18)[:, None]*np.ones((1, 14)); im[m] = LUT[R['flame'], np.where(yy < 6, 4, np.where(yy < 12, 3, 2)).astype(int)][m]; out.append(im)
    Image.fromarray(np.concatenate(out, 1)).save(dst + '/digits.png')
def spark(dst):
    n = 64; yy, xx = np.mgrid[0:n, 0:n] - n/2 + .5; a = np.arctan2(yy, xx); d = np.hypot(xx, yy); fr = []
    for i, (r1, r0, w) in enumerate(((16, 0, 1.0), (29, 0, .9), (31, 14, .7), (31, 23, .45))):
        im = np.zeros((n, n, 4), np.uint8); spike = np.abs(np.cos(a*4 + .5))**(3.2) * (.62 + .38*np.cos(a*3 + 1))
        for l, k in ((1, 1), (2, .84), (3, .66), (4, .46)): im[(d < (r1*spike*k + 4*k*(i < 2))) & (d > r0)] = col('flame', l)
        fr.append(im)
    Image.fromarray(np.concatenate(fr, 1)).save(dst + '/spark.png')
if __name__ == '__main__': scene(sys.argv[1]); digits(sys.argv[1]); spark(sys.argv[1])
