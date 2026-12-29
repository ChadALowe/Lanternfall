"""Scenery for chapters 3 to 8: village, shore, orchard, mine, hall and crown. Picked up at the end of figures.py."""
import numpy as np, random
from math import sin, cos, pi, radians, degrees
from geo import *
from props import stones, cone_roof, gable, window, door
DN = rot('z', -90); I3 = np.eye(3)

def body():
    from figures import Body
    return Body()
def move(mesh, c=(0, 0, 0), R=I3): return np.asarray(mesh[0], float) @ np.asarray(R).T + V(*c), mesh[1]
def flat(mesh):                # every face keeps its own corners, so it shades as a facet
    v, f = np.asarray(mesh[0], float), mesh[1]; o, g = [], []
    for q in f: g.append(tuple(range(len(o), len(o) + len(q)))); o += [v[i] for i in q]
    return np.array(o), g
def join(B, S, c=(0, 0, 0), R=I3, tag=''):
    for p in S: B.append(p._replace(name=tag + p.name, verts=np.asarray(p.verts) @ np.asarray(R).T + V(*c)))
def warp(B, fn):               # bend a whole building
    for i, p in enumerate(B): v = np.array(p.verts, float); B[i] = p._replace(verts=fn(v))
def lean(k, z0=.6, twist=0.):
    def f(v): z = np.maximum(v[:, 2] - z0, 0); v[:, 0] += k*z + twist*np.sin(z*2.2); return v
    return f
def boulder(c, r, seed, nu=7, nv=5, jag=.16):
    g = np.random.default_rng(seed); v, f = ellipsoid(V(0, 0, 0), r, nu=nu, nv=nv); k = 1 + g.uniform(-jag, jag, len(v)); v = v*k[:, None]; v[:nu] = v[:nu].mean(0); v[-nu:] = v[-nu:].mean(0); return flat((v + V(*c), f))
def flame(B, c, h, r, off=False, wt=1.4):
    """Four nested tongues. Out, there is only a bent wick."""
    x, y, z = c
    if off: return
    for l, k in ((1, 1), (2, .78), (3, .56), (4, .32)): B.add(f'fire{l}', tube([V(x, y - .06*l*r/.1, z + .03*l*h), V(x, y - .06*l*r/.1, z + .03*l*h + h*.30*k), V(x + r*.15, y - .06*l*r/.1, z + .03*l*h + h*.68*k), V(x + r*.3, y - .06*l*r/.1, z + .03*l*h + h*k)], [r*.62*k, r*k, r*.52*k, .004], 10), 'flame', l, wt + .1*l)
def glass(B, name, mesh, lit, level, w=1.):   # lamp glass never casts a shadow and gets no outline, lit or not: both states line up
    B.add(name, mesh, 'flame' if lit else 'gloom', level if lit else {1: 0, 2: 0, 3: 1, 4: 1}[level], w)
def candle(B, c, h, r=.042, off=True, ramp='linen'):
    c = V(*c); B.add('cn', tube([c, c + V(0, 0, h)], [r*1.08, r], 8), ramp); B.add('drip', limb(c + V(-r*.6, -r*.8, h*.9), c + V(-r*.6, -r*.95, h*.45), r*.30, r*.36, 6), ramp, 4); B.add('wick', tube([c + V(0, 0, h), c + V(.008, 0, h + .05)], [.012]*2, 6), 'ink', 0, 1.5)
    if not off: flame(B, c + V(0, -.01, h + .02), .19, .055)
def bell(B, c, k, ramp='brass'):
    c = V(*c); at = lambda *pts: [(r*k, z*k) for r, z in pts]; B.add('bell', lathe(at((.10, 0), (.30, -.10), (.42, -.45), (.50, -.95), (.74, -1.40), (.80, -1.52), (.68, -1.52)), c, seg=24), ramp); B.add('band', lathe(at((.515, -.98), (.585, -1.12)), c, seg=24), ramp, 1); B.add('clap', ellipsoid(c + V(0, -.10*k, -1.60*k), (.14*k,)*3, nu=10, nv=8), 'steel', 1)
def shingles(L, W, H, rows, ramp, rng, across=False):
    S = body(); gable(S, V(0, 0, 0), L, W, H, rows, ramp, rng); O = body(); join(O, S, R=rot('z', 90) if across else I3); return O
def blind(B, c, w, h, R=DN):   # a window with nobody behind it
    B.add('frame', box(c, (.03, w + .035, h + .035), R), 'leather'); B.add('pane', box(c + R @ V(.02, 0, 0), (.025, w, h), R), 'cloth', 0, 1.4); B.add('sheen', box(c + R @ V(.035, w*.35, h*.35), (.02, w*.45, h*.45), R), 'cloth', 1, 1.4); B.add('muntin', box(c + R @ V(.06, 0, 0), (.01, .014, h), R), 'leather', 1, 1.8); B.add('muntin', box(c + R @ V(.06, 0, 0), (.01, w, .014), R), 'leather', 1, 1.8)
def timber(B, a, b, w=.045, ramp='leather', level=None, wt=1.2, name='tim'): B.add(name, tube([V(*a), V(*b)], [w]*2, 4, up=V(0, 0, 1) if abs(b[2] - a[2]) < 1e-6 else V(0, 1, 0)), ramp, level, wt)

# ---------------------------------------------------------------- village
def house(p, chibi=False):
    """Tall, front-gabled, every floor wider than the one under it."""
    B = body(); rng = random.Random(31); L, W = 1.02, .62; f = -W
    B.add('g', box(V(0, 0, .42), (L, W, .42)), 'stone', 0); 
    for j in range(4):
        n = 7 + j % 2
        for i in range(n): x = -L + (i + .5)*2*L/n; B.add(f's{j}{i%2}', box(V(x, f - .01, .105 + j*.205), (L/n*.90, .05 + rng.uniform(0, .025), .088), rot('z', rng.uniform(-3, 3))), 'turf' if rng.random() < .10 and j < 2 else 'stone')
    door(B, V(-.42, f - .06, .02), DN, .20, .37); B.add('step', box(V(-.42, f - .20, .05), (.30, .12, .05)), 'stone', 3); window(B, V(.40, f - .07, .46), DN, .24, .17)
    U, D_ = 1.24, .74; g = -D_; z0, z1 = .90, 1.60
    for i in range(7): B.add('joist', box(V(-1.08 + i*.36, g + .02, z0 - .05), (.05, .10, .05)), 'leather', 1)
    B.add('up', box(V(0, 0, (z0 + z1)/2), (U, D_, (z1 - z0)/2)), 'tallow'); B.add('gab', flat((np.array([(-U, g, z1), (U, g, z1), (0, g, z1 + .98), (-U, D_, z1), (U, D_, z1), (0, D_, z1 + .98)], float), [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1)])), 'tallow')
    for z in (z0 + .02, z1): timber(B, (-U - .02, g - .03, z), (U + .02, g - .03, z), .060)
    for x in (-U + .03, -.42, .42, U - .03): timber(B, (x, g - .03, z0), (x, g - .03, z1), .050)
    timber(B, (-U + .06, g - .03, z1 - .06), (-.86, g - .03, z0 + .05), .036); timber(B, (U - .06, g - .03, z1 - .06), (.86, g - .03, z0 + .05), .036); timber(B, (0, g - .03, z1), (0, g - .03, z1 + .26), .040); timber(B, (-.62, g - .03, z1 + .02), (-.34, g - .03, z1 + .56), .036); timber(B, (.62, g - .03, z1 + .02), (.34, g - .03, z1 + .56), .036)
    window(B, V(0, g - .05, 1.27), DN, .27, .19); window(B, V(0, g - .05, 1.93), DN, .12, .13); B.add('sill', box(V(0, g - .12, 1.03), (.34, .06, .03)), 'leather', 3)
    for i in range(5): B.add('pot', ellipsoid(V(-.24 + i*.12, g - .14, 1.09 + .02*(i % 2)), (.05,)*3, nu=8, nv=6), ('kelp', 'plum', 'kelp', 'coat', 'kelp')[i], 3, 1.3)
    join(B, shingles(D_ + .16, U + .20, 1.14, 7, 'roof', rng, True), (0, -.02, z1 - .10))
    for s in (-1, 1): timber(B, (s*(U + .16), g - .17, z1 - .10), (0, g - .17, z1 + 1.03), .055, level=3)
    for z in np.arange(1.9, 2.55, .17): [B.add(f'ch{int(z*100)%3}{i}', box(V(x, .30, z), (.092, .14, .072)), 'tile') for i, x in enumerate((.60, .79))]
    B.add('chtop', box(V(.695, .30, 2.61), (.23, .19, .045)), 'stone'); warp(B, lean(-.085, .7, .03)); return B, None

def house_dark(p, chibi=False):
    """Long, sagging and shut."""
    B = body(); rng = random.Random(47); L, W, H = 1.30, .66, 1.30; f = -W; B.add('core', box(V(0, 0, H/2), (L, W, H/2)), 'ash')
    for i in range(9): B.add(f'f{i%2}', box(V(-L + (i + .5)*2*L/9, f - .02, .12), (L/9*.92, .06, .12), rot('z', rng.uniform(-3, 3))), 'stone')
    for z in (.27, .80, H - .02): timber(B, (-L - .02, f - .03, z), (L + .02, f - .03, z), .050, level=1 if z == .80 else None)
    for x in (-L + .02, -.46, .30, L - .02): timber(B, (x, f - .03, .24), (x, f - .03, H), .050)
    for a, b, z, q in ((-1.22, -.52, .30, .76), (.38, 1.22, .76, .30)): timber(B, (a, f - .03, z), (b, f - .03, q), .034)
    B.add('jamb', box(V(-.08, f - .02, .44), (.27, .06, .46)), 'leather', 0)
    for i in range(3): B.add(f'pl{i%2}', box(V(-.08 + (i - 1)*.145, f - .08, .42), (.064, .03, .42)), 'umber')
    for z, a in ((.30, 9), (.60, -7)): B.add('bar', box(V(-.08, f - .13, z), (.30, .02, .045), rot('y', a)), 'leather', 2, 1.4)                 # boarded over
    def shutter(x, z, w, h, slip=0):
        B.add('fr', box(V(x, f - .03, z), (w + .05, .05, h + .05)), 'leather', 1)
        for s in (-1, 1):
            R = rot('y', slip if s > 0 else 0); q = V(x + s*w*.51, f - .09, z - (.03 if s > 0 and slip else 0)); B.add(f'sh{s}', box(q, (w*.47, .02, h), R), 'scarf')
            for k in range(3): B.add(f'sl{s}', box(q + R @ V(0, -.03, (k - 1)*h*.60), (w*.36, .008, .020), R), 'scarf', 0, 1.6)
    shutter(-.88, .54, .22, .19); shutter(.78, 1.03, .24, .16, 7); shutter(-.86, 1.04, .18, .15); RF = shingles(L + .16, W + .20, .98, 7, 'shroud', rng); RF[:] = [q for q in RF if q.name != 'ridge']; join(B, RF, (0, 0, H - .06)); B.add('ridge', tube([V(x, 0, H + .95) for x in np.linspace(-L - .22, L + .20, 15)], [.055]*15, 8), 'leather')
    D_ = body(); D_.add('dm', box(V(0, 0, .20), (.30, .34, .26)), 'ash'); D_.add('df', box(V(0, -.36, .20), (.26, .03, .20)), 'leather', 1); D_.add('ds', box(V(0, -.40, .20), (.20, .02, .16)), 'scarf'); [D_.add('dl', box(V(0, -.43, .12 + k*.09), (.17, .008, .016)), 'scarf', 0, 1.6) for k in range(3)]; join(D_, shingles(.46, .40, .36, 4, 'shroud', rng, True), (0, 0, .42)); join(B, D_, (.36, -.34, H + .16), tag='d')
    for z in np.arange(1.75, 2.55, .17): B.add(f'ch{int(z*100)%3}', box(V(-.86 + rng.uniform(-.015, .015), .10, z), (.17, .15, .072)), 'stone')
    B.add('soot', box(V(-.86, .10, 2.53), (.10, .08, .02)), 'ink', 0); B.add('sign', box(V(1.44, f - .10, 1.02), (.02, .17, .14), rot('z', 70)), 'umber', 2, 1.3); timber(B, (1.28, f - .06, 1.22), (1.62, f - .10, 1.22), .022, level=1); warp(B, lean(.075, .5, -.02))
    for i, q in enumerate(B):      # the ridge has given way in the middle
        v = q.verts; v[:, 2] -= .16*np.clip(v[:, 2] - 1.2, 0, 1)*np.cos(np.clip(v[:, 0]/1.4, -1, 1)*pi/2); B[i] = q._replace(verts=v)
    return B, None

def bellhouse(p, chibi=False):
    B = body(); rng = random.Random(13); L, W = 1.12, .74; stones(B, .01, .01, .01, 1, 1, rng)
    B.add('foot', box(V(0, 0, .14), (L + .01, W + .02, .14)), 'stone', 1)
    for i in range(9): B.add(f'f{i%2}', box(V(-L - .02 + (i + .5)*(2*L + .04)/9, -W - .06, .15), (L/9*.93, .08, .13), rot('z', rng.uniform(-3, 3))), 'turf' if i in (1, 7) else 'stone')
    def clad(x0, x1, z0, z1, k0, k1, w0, w1, n, ramp='umber'):       # tapering boarded walls
        B.add('in', flat((np.array([(s*q*.97, t*r*.97, z) for z, q, r in ((z0, k0, w0), (z1, k1, w1)) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))], float), [(0, 1, 5, 4), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7)])), 'leather', 0)
        for i in range(n):
            a, b = -1 + 2*i/n + .02, -1 + 2*(i + 1)/n - .02; e = rng.uniform(-.02, .02); v = [(a*k0, -w0, z0 + e), (b*k0, -w0, z0 + e), (b*k1, -w1, z1), (a*k1, -w1, z1)]; B.add(f'c{i%2}', flat((np.array(v + [(x, y - .05, z) for x, y, z in v], float), [(4, 5, 6, 7), (4, 7, 3, 0), (5, 1, 2, 6), (4, 0, 1, 5)])), ramp)
    clad(0, 0, .26, 1.42, L, .98, W, .66, 9); door(B, V(0, -W - .10, .10), DN, .26, .46); [timber(B, (s*1.10, -W - .03, .26), (s*.98, -.70, 1.42), .06) for s in (-1, 1)]
    for s in (-1, 1): blind(B, V(s*.68, -.80, .92), .10, .16)
    for s in (-1,): B.add('ev', flat((np.array([(-1.14, -.86, 1.34), (1.14, -.86, 1.34), (.66, -.44, 1.74), (-.66, -.44, 1.74), (1.14, .80, 1.34), (-1.14, .80, 1.34), (.66, .44, 1.74), (-.66, .44, 1.74)], float), [(0, 1, 2, 3), (1, 4, 6, 2), (5, 0, 3, 7), (3, 2, 6, 7), (4, 5, 7, 6)])), 'roof', 1)
    for j in range(3):
        for i in range(11 - j): z = 1.34 + j*.13; x = -1.10 + j*.15 + (i + .5)*(2.2 - j*.30)/(11 - j); B.add(f'r{j}{i%2}', box(V(x, -.86 + j*.14, z + .04), (.092, .095, .022), rot('x', 42)), 'roof')
    clad(0, 0, 1.70, 2.62, .62, .56, .46, .42, 5); [timber(B, (s*.62, -.49, 1.70), (s*.56, -.45, 2.62), .05) for s in (-1, 1)]; timber(B, (-.60, -.49, 1.78), (.55, -.47, 2.54), .036)
    for j in range(3):             # shingles on the two side slopes and the back
        t = (j + .5)/3
        for sx in (-1, 1): [B.add(f'sd{j}{i%2}', box(V(sx*(1.14 - .48*t), -.80 + .36*t + (i + .5)*(1.6 - .72*t)/6, 1.36 + .40*t), (.095, .115, .022), rot('y', sx*40)), 'roof', None if sx < 0 else 1) for i in range(6)]
        for i in range(10 - j): B.add(f'bd{j}{i%2}', box(V(-1.10 + .46*t + (i + .5)*(2.2 - .92*t)/(10 - j), .80 - .36*t, 1.36 + .40*t), (.10, .095, .022), rot('x', -42)), 'roof', 1)
    B.add('sil', box(V(0, 0, 2.66), (.68, .54, .05)), 'leather', 3)                            # belfry
    for s in (-1, 1): [timber(B, (s*.56, t*.42, 2.70), (s*.52, t*.38, 4.06), .060, name=f'bp{t}') for t in (1, -1)]; timber(B, (s*.54, -.42, 3.58), (s*.30, -.42, 3.84), .034); timber(B, (s*.54, -.42, 2.98), (0, -.42, 2.98), .030, level=3)
    B.add('dark', box(V(0, .40, 3.36), (.50, .02, .66)), 'ink', 0); B.add('floor', box(V(0, 0, 2.72), (.52, .42, .02)), 'ink', 2); B.add('head', box(V(0, 0, 4.04), (.60, .46, .05)), 'leather'); B.add('yoke', box(V(0, -.05, 3.74), (.40, .05, .05)), 'steel', 1); bell(B, (0, -.10, 3.70), .46); timber(B, (.16, -.24, 2.98), (.20, -.52, 1.90), .014, 'linen', 2, 1.4, 'rope')
    n = 4; B.add('sp', flat((np.array([(-.68, -.54, 4.08), (.68, -.54, 4.08), (.68, .54, 4.08), (-.68, .54, 4.08), (.10, 0, 5.56)], float), [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])), 'roof', 0)
    for j in range(8):
        t = j/8; q, w = .70*(1 - t), .56*(1 - t); m = max(1, 6 - (j*6)//8)
        for i in range(m): x = -q + (i + .5)*2*q/m + .10*t; B.add(f'p{j}{i%2}', box(V(x, -w - .01, 4.09 + 1.46*(t + .055)), (q/m*.94, .02, .118), rot('x', -21) @ rot('z', rng.uniform(-3, 3))), 'roof')
        for s in (-1, 1): B.add(f'q{j}{s}', box(V(s*q + .10*t, 0, 4.09 + 1.46*(t + .055)), (.02, w*.95, .118), rot('y', -s*25)), 'roof')
    B.add('fin', lathe([(.05, 5.48), (.09, 5.58), (.03, 5.68), (.001, 5.88)], V(.10, 0, 0), seg=10), 'brass', None, 1.4); B.add('vane', flat((np.array([(.12, -.02, 5.74), (.36, -.02, 5.80), (.12, -.02, 5.87)], float), [(0, 1, 2)])), 'brass', 2, 1.6); warp(B, lean(-.035, 1.4, .05)); return B, None

def well(p, chibi=False):
    B = body(); rng = random.Random(3); stones(B, .44, .40, .46, 3, 11, rng, moss=.22); B.add('lip', lathe([(.36, .46), (.47, .46), (.47, .53), (.34, .54)], seg=22), 'stone', 3); B.add('hole', lathe([(.001, .50), (.35, .50)], seg=22), 'ink', 0)
    for s in (-1, 1): timber(B, (s*.43, .02, .40), (s*.41, .02, 1.42), .045)
    timber(B, (-.50, .0, 1.12), (.50, .0, 1.12), .040, level=3); B.add('drum', tube([V(-.20, 0, 1.12), V(.20, 0, 1.12)], [.075]*2, 10), 'linen', 2); B.add('rope', tube([V(.06, -.07, 1.10), V(.06, -.07, .74)], [.016]*2, 6), 'linen', 2, 1.5)
    B.add('bucket', lathe([(.075, .54), (.10, .74), (.001, .72)], V(.06, -.07, 0), seg=12), 'leather'); B.add('hoop', lathe([(.092, .62), (.099, .66)], V(.06, -.07, 0), seg=12), 'steel', 2, 1.4); B.add('crank', tube([V(.50, 0, 1.12), V(.58, 0, 1.12), V(.58, -.03, .98)], [.022]*3, 6), 'steel', 2, 1.4)
    join(B, shingles(.47, .34, .34, 4, 'roof', rng), (0, 0, 1.38)); return B, None

def hearth(p, chibi=False):
    """The lamp the village is built round."""
    B = body(); lit = not p.get('off'); rng = random.Random(8); dn = -90
    for r, z0, z1, m in ((.56, 0, .12, 12), (.44, .12, .26, 10), (.30, .26, .42, 8)): B.add(f'c{r}', lathe([(r*.97, z0), (r*.95, z1), (.001, z1)], seg=m*2), 'stone', 1); [B.add(f'b{r}{i%2}', box(V(cos(a)*r*.96, sin(a)*r*.96, (z0 + z1)/2), (.05, pi*r/m*.86, (z1 - z0)/2*.88), rot('z', degrees(a))), 'turf' if rng.random() < .10 else 'stone') for i in range(m) for a in [2*pi*(i + .5)/m] if sin(a) < .35]
    B.add('col', lathe([(.17, .42), (.11, .50), (.080, .62), (.070, 1.10), (.10, 1.20), (.08, 1.24)], seg=14), 'umbra'); [B.add('ring', lathe([(q, z), (q + .035, z + .03), (q, z + .06)], seg=14), 'brass', None, 1.4) for q, z in ((.12, .50), (.085, .84), (.10, 1.16))]
    for s in (-1, 1): B.add('scroll', tube(curve([V(s*.06, -.02, .92), V(s*.22, -.02, .98), V(s*.30, -.02, 1.12), V(s*.20, -.02, 1.18), V(s*.17, -.02, 1.08)], 12), [.024]*12, 6), 'umbra', 1, 1.3)
    b, t = 1.26, 1.92; B.add('tray', lathe([(.10, b - .04), (.27, b), (.33, b + .05), (.30, b + .08), (.001, b + .08)], seg=16), 'brass')
    glass(B, 'glass', lathe([(.24, b + .07), (.29, (b + t)/2), (.25, t)], seg=16), lit, 2); glass(B, 'mid', ellipsoid(V(0, -.24, (b + t)/2), (.19, .07, .25), nu=12, nv=10), lit, 3, 1.2); glass(B, 'core', ellipsoid(V(0, -.31, (b + t)/2 - .04), (.10, .05, .16), nu=12, nv=10), lit, 4, 1.4)
    for a in (180, 216, 252, 288, 324, 360): q = radians(a); B.add(f'bar{a}', tube([V(cos(q)*.27, sin(q)*.27, b + .05), V(cos(q)*.325, sin(q)*.325, (b + t)/2), V(cos(q)*.27, sin(q)*.27, t + .02)], [.030 if a in (180, 360) else .021]*3, 6), 'brass', 1, 1.7)
    B.add('belt', lathe([(.325, (b + t)/2 + .13), (.332, (b + t)/2 + .165)], seg=16), 'brass', 2, 1.2)
    B.add('cap', lathe([(.36, t), (.37, t + .04), (.26, t + .14), (.12, t + .24), (.09, t + .32), (.001, t + .32)], seg=16), 'umbra'); B.add('eave', lathe([(.375, t - .02), (.385, t + .03)], seg=16), 'brass', 3, 1.3); [B.add('spike', tube([V(cos(q)*.34, sin(q)*.34, t + .03), V(cos(q)*.39, sin(q)*.39, t + .15)], [.024, .004], 6), 'brass', 3, 1.5) for q in np.linspace(pi, 2*pi, 7)]
    B.add('fin', lathe([(.05, t + .30), (.085, t + .37), (.03, t + .43), (.001, t + .54)], seg=10), 'brass', None, 1.4); return B, None

# ---------------------------------------------------------------- shore
def wreck(p, chibi=False):
    B = body(); rng = random.Random(22); R = rot('y', -5); yc = .10
    B.add('sand', lathe([(1.72, 0), (1.3, .06), (.001, .10)], V(0, yc, 0), seg=26), 'sand', 2); v, f = B[-1].verts, B[-1].faces; v[:, 1] = (v[:, 1] - yc)*.52 + yc; B[-1] = B[-1]._replace(verts=v)
    K = 'hair'; shape = lambda x: max(.02, .60*(1 - abs(x/1.60)**2.2)); top = lambda x: .60 + .72*abs(x/1.55)**2.4
    def hull(x, s, u): w = shape(x); return V(x, yc + s*w*(sin(u*pi/2)**.8), .02 + top(x)*u**1.35)
    B.add('keel', tube([V(-1.74, yc, 1.62), V(-1.66, yc, 1.0), V(-1.50, yc, .30), V(-1.2, yc, .04), V(1.2, yc, .04), V(1.48, yc, .30), V(1.62, yc, 1.0), V(1.60, yc, 1.44)], [.055, .075, .08, .07, .07, .08, .075, .05], 8), 'umber', 2, 1.3)
    for s in (1, -1):
        for j in range(6):
            u0, u1 = .16 + j*.14, .16 + (j + .86)*.14
            for i in range(9):
                x0, x1 = -1.50 + i*.335, -1.50 + (i + .97)*.335
                if s < 0 and ((i, j) in ((3, 5), (4, 5), (4, 4), (4, 3), (5, 4), (5, 5), (5, 3), (6, 5), (1, 5), (2, 2))): continue
                if s > 0 and (j == 5 and 2 < i < 7 or (i, j) in ((4, 4), (6, 3))): continue
                a, b, c_, d = hull(x0, s, u0), hull(x1, s, u0), hull(x1, s, u1), hull(x0, s, u1); B.add(f'{"n" if s < 0 else "m"}{j}{i%2}', flat((np.array([a, b, c_, d]), [(0, 1, 2, 3)] if s < 0 else [(3, 2, 1, 0)])), 'kelp' if s < 0 and j < 1 else 'hair' if j % 2 else 'umber', None if s < 0 else 1)
    for s in (-1, 1): B.add(f'gun{s}', tube([hull(x, s, 1.02) for x in (np.linspace(-1.56, -.45, 10) if s < 0 else np.linspace(-1.56, -.7, 8))], [.040]*(10 if s < 0 else 8), 6), 'umber', 3, 1.3); B.add(f'guo{s}', tube([hull(x, s, 1.02) for x in np.linspace(.95, 1.56, 7)], [.040]*7, 6), 'umber', 3, 1.3)
    for i in range(8):         # ribs outlive the planks
        x = -1.12 + i*.32; h = (1.25, 1.55, 1.05, 1.85, 1.70, 1.30, 1.55, 1.2)[i]
        for s in (1, -1): q = h*(1 if s > 0 else (.95, .8, .62, .45, .55, .60, .9, .95)[i]); w = shape(x); B.add(f'rib{s}', tube([V(x, yc + s*w*.25, .08), V(x, yc + s*(w + .02), .36), V(x + .02*i*.3, yc + s*(w + .10), q*.72), V(x, yc + s*(w - .02), q + .1)], [.050, .046, .040, .022], 6), K if s < 0 else 'umber', None if s < 0 else 1, 1.3)
    m0, m1 = V(-.10, yc, .20), V(.42, yc, 5.15); at = lambda t: m0 + (m1 - m0)*t; B.add('mast', tube([m0, at(.5), at(.97), m1], [.105, .090, .070, .02], 10), 'umber', None, 1.2); [B.add('iron', lathe([(.108 - t*.03, -.03), (.112 - t*.03, .05)], at(t), rot('y', 6), 12), 'rust', None, 1.4) for t in (.22, .46, .80)]
    y0, y1 = at(.80) + V(-1.18, -.10, .26), at(.80) + V(1.02, -.10, -.30); B.add('yard', tube([y0, y1], [.042, .055], 8), 'umber', None, 1.3); beam = lambda t: y0 + (y1 - y0)*t
    for t0, t1, h, sd in ((.03, .20, 1.35, 1), (.27, .43, .80, 2), (.90, .99, .5, 3)):          # what is left of the sail
        a, b = beam(t0), beam(t1); B.add(f'sail{sd}', sheet(lambda u, v: a + (b - a)*(u*(1 - .35*v) + .10*v*sin(v*5 + sd)) + V(0, -.05 - .10*sin(v*pi), -h*v*(1 - .30*abs(sin(u*7 + sd)))), 8, 10), 'tallow')
    hb = beam(.72); B.add('chain', tube([hb, hb + V(0, -.02, -.34)], [.026]*2, 6), 'rust', 1, 1.5); bell(B, hb + V(0, -.06, -.32), .50); 
    for a, b in ((at(.93), V(-1.45, yc - .2, 1.0)), (at(.93), V(1.62, yc, 1.1)), (y0, V(-1.0, yc - .4, .9))): B.add('stay', tube([a + (b - a)*t + V(0, 0, -.18*sin(pi*t)) for t in np.linspace(0, 1, 9)], [.013]*9, 5), 'linen', 1, 1.5)
    for i in range(9): x = rng.uniform(-1.3, 1.3); B.add('weed', tube([V(x, yc - shape(x) - .06, .52 + rng.uniform(-.1, .1)), V(x + .02, yc - shape(x) - .12, .28), V(x - .02, yc - shape(x) - .14, .12)], [.03, .036, .012], 6), 'kelp', None, 1.2)
    for x, y, r in ((-1.25, -.55, .11), (.95, -.62, .14), (1.34, -.40, .09)): B.add('st', boulder((x, y, r*.6), (r, r*.8, r*.8), int(x*50) + 90), 'umbra')
    R = rot('z', 10); B[:] = [q if q.name in ('sand',) else q._replace(verts=q.verts @ R.T) for q in B]; return B, None

def boat(p, chibi=False):
    """Pulled up, turned over, and not wanted again."""
    B = body(); rng = random.Random(4); L = .98; R = rot('z', 9) @ rot('x', -4); C_ = V(0, .02, .03); w = lambda x: (.40*(1 - (x/L)**1.9) if x > 0 else .40*(1 - .42*abs(x/L)**2.4)) + .012; h = lambda x: .50 - .10*abs(x/L)**2 - .06*x
    for j in range(5):
        a0, a1 = pi*(.0 + j/10), pi*((j + .92)/10)
        for s in (-1, 1):
            f = lambda u, v, s=s: C_ + R @ V(-L + 2*L*u, s*cos(a0 + (a1 - a0)*v)*w(-L + 2*L*u)*(1.02 - .008*j), sin(a0 + (a1 - a0)*v)*h(-L + 2*L*u) + .02); m = sheet(f, 16, 3); B.add(f'pl{j}{s}', m, 'scarf' if j == 0 else 'brine' if j < 4 else 'brine')
    for j in range(1, 5): a = pi*j/10; B.add('seam', tube([C_ + R @ V(x, -cos(a)*w(x)*1.03, sin(a)*h(x)*1.02 + .02) for x in np.linspace(-L, L*.98, 16)], [.012]*16, 5), 'brine', 1, 1.7)
    B.add('stern', flat(sheet(lambda u, v: C_ + R @ V(-L, cos(pi*u)*w(-L)*v, sin(pi*u)*h(-L)*v + .02), 12, 1)), 'brine', 1)
    B.add('keel', tube([C_ + R @ V(x, 0, h(x) + .035) for x in np.linspace(-L*.96, L*.96, 14)], [.034]*14, 6), 'leather', 3, 1.4); B.add('gun', tube([C_ + R @ V(x, -w(x) - .015, .035) for x in np.linspace(-L, L, 18)], [.030]*18, 6), 'leather', None, 1.3)
    B.add('hole', sheet(lambda u, v: C_ + R @ V(.22 + .30*u, -(cos(pi*(.17 + .15*v)))*w(.36)*1.05, sin(pi*(.17 + .15*v))*h(.36)*1.05 + .02), 4, 3), 'ink', 0, 1.6); [B.add('ribs', tube([C_ + R @ V(x, -w(x)*.80, .14), C_ + R @ V(x + .01, -w(x)*.55, h(x)*.80)], [.018]*2, 5), 'leather', 1, 1.8) for x in (.29, .43)]
    a, b = V(-1.02, -.56, .05), V(.40, -.40, .12); B.add('oar', tube([a, b], [.022, .026], 6), 'umber', 3, 1.4); B.add('blade', ellipsoid(a + V(-.10, -.01, 0), (.18, .055, .022), rot('z', 7), nu=10, nv=6), 'umber', None, 1.3)
    for x, y in ((-.62, -.46), (.72, -.44), (.92, .10)): B.add('gr', boulder((x, y, .03), (.09, .07, .06), int(x*30) + 77), 'umbra')
    B.add('weed', tube([C_ + R @ V(-.50, -.30, .34), C_ + R @ V(-.52, -.40, .16), C_ + R @ V(-.47, -.45, .02)], [.026, .034, .014], 6), 'kelp', None, 1.3); return B, None

def netpole(p, chibi=False):
    B = body(); rng = random.Random(9); a, b = V(-.46, .06, 1.62), V(.46, .02, 1.48)
    for q, k in ((a, -1), (b, 1)): B.add('pole', tube([V(q[0] + k*.03, q[1], 0), q + V(0, 0, .14)], [.050, .036], 8), 'umber', None, 1.2); B.add('kb', ellipsoid(q + V(0, 0, .16), (.05, .05, .035), nu=8, nv=6), 'umber', 3, 1.3); B.add('st', boulder((q[0] + k*.02, -.03, .04), (.12, .10, .08), 5 + k), 'umbra')
    B.add('line', tube([a + (b - a)*t + V(0, -.02, -.10*sin(pi*t)) for t in np.linspace(0, 1, 11)], [.022]*11, 6), 'linen', 2, 1.4); n, m = 8, 8; P = {}
    for i in range(n + 1):
        for j in range(m + 1): u, v = i/n, j/m; d = (1.02 + .22*sin(u*7))*(1 if u < .82 else .72); P[i, j] = a + (b - a)*(u + .05*sin(v*4 + u*3)*v) + V(0, -.06 - .10*sin(v*pi)*(.6 + .4*sin(u*9)), -.10*sin(pi*u) - d*v)
    B.add('back', (np.array([P[i, j] + V(0, .05, 0) for j in range(m + 1) for i in range(n + 1)]), [(j*(n+1)+i, j*(n+1)+i+1, (j+1)*(n+1)+i+1, (j+1)*(n+1)+i) for j in range(m) for i in range(n)]), 'kelp', 0, .7)
    for i in range(n + 1):
        for j in range(m):
            for e in (-1, 1):
                if 0 <= i + e <= n and (i + j) % 2 == 0: B.add('net', tube([P[i, j], P[i + e, j + 1]], [.0135]*2, 4), 'moss', 3, 1.5)
    for i in (0, 2, 4, 6, 8): B.add('fl', ellipsoid(P[i, m] + V(0, -.03, -.02), (.062, .055, .062), nu=10, nv=8), ('coat', 'scarf', 'coat', 'linen', 'scarf')[i//2], None, 1.4)
    c_ = V(-.20, -.30, .10); B.add('coil', tube([c_ + V(cos(t)*(.15 - t*.002), sin(t)*.13, t*.006 - .04) for t in np.linspace(0, 6*pi, 40)], [.024]*40, 6), 'linen', None, 1.2); return B, None

def rock(p, chibi=False):
    B = body(); g = random.Random(2)
    for i, (x, y, z, a, b, h) in enumerate(((0, .06, .40, .42, .36, .66), (-.24, -.12, .22, .30, .28, .36), (.30, -.10, .16, .24, .26, .30), (.10, .02, .74, .26, .24, .40))): B.add(f'r{i}', boulder((x, y, z), (a, b, h), 40 + i, 8, 6, .13), 'umbra')
    for i in range(13): x = -.50 + i*.085; z = .16 + .10*sin(i*2.1); B.add(f'w{i%2}', tube([V(x, -.40 + .10*abs(x), z + .10), V(x + .02, -.46 + .10*abs(x), z*.6), V(x - .01, -.48 + .10*abs(x), -.02)], [.036, .042, .016], 6), 'kelp', None, 1.1)
    for i in range(9): x, z = g.uniform(-.36, .10), g.uniform(.24, .42); B.add('bn', ellipsoid(V(x, -.40 + .2*z, z), (.026, .02, .026), nu=6, nv=5), 'bone', 3 if i % 3 else 2, 1.3)
    B.add('pool', lathe([(.001, .0), (.55, .0)], V(0, -.12, .004), seg=24), 'brine', 1, .8); return B, None

# ---------------------------------------------------------------- orchard
def drips(B, c, r, n, lo, hi, rng, ramp='bone', q=.030):
    for i in range(n): a = pi + pi*(i + .5)/n + rng.uniform(-.12, .12); s = c + V(cos(a)*r[0]*.93, sin(a)*r[1]*.93, -r[2]*.30); L = rng.uniform(lo, hi); B.add(f'dr{i%2}', tube([s, s + V(0, -.03, -L*.55), s + V(0, -.03, -L*.88), s + V(0, -.03, -L)], [q*1.5, q*.8, q*1.05, q*.3], 6), ramp, None, 1.15)
def waxtree(p, chibi=False):
    B = body(); rng = random.Random(6); B.add('trunk', tube(curve([V(.02, 0, 0), V(-.04, 0, .45), V(.05, 0, .85), V(0, 0, 1.35)], 10), [.150, .115, .098, .092, .088, .084, .080, .074, .068, .06], 10), 'ash')
    for k in (-1, 1): B.add('fork', tube([V(.02, 0, .82), V(k*.18, -.02, 1.08), V(k*.34, 0, 1.34)], [.06, .046, .03], 8), 'ash'); B.add('root', tube([V(k*.06, -.05, .16), V(k*.20, -.12, .05), V(k*.32, -.14, -.02)], [.06, .05, .02], 8), 'ash')
    B.add('puddle', lathe([(.001, .02), (.30, .015), (.40, 0)], V(.02, -.05, 0), seg=18), 'bone', 2, .9)
    for i, (x, y, z, r) in enumerate(((-.36, .06, 1.24, .22), (.37, .04, 1.22, .21), (.0, .16, 1.40, .32), (-.13, -.14, 1.30, .22), (.17, -.12, 1.26, .20), (-.30, -.02, 1.56, .24), (.30, .0, 1.52, .24), (.03, -.10, 1.64, .26), (-.14, .02, 1.90, .23), (.15, .02, 1.96, .21))): c = V(x, y, z); w = (r, r*.9, r*.80); B.add(f'lobe{i}', ellipsoid(c, w, nu=20, nv=14), 'bone'); drips(B, c, w, 5, .10, .36, rng, q=.026)
    return B, None
def waxtree2(p, chibi=False):
    """Mostly wax now."""
    B = body(); rng = random.Random(15); tr = curve([V(-.10, 0, 0), V(-.02, 0, .5), V(-.12, 0, .95), V(.06, 0, 1.40), V(.02, 0, 1.75)], 12); B.add('trunk', tube(tr, list(np.linspace(.17, .06, 12)), 10), 'ash')
    br = [(tr[7], V(.34, -.05, 1.62), V(.52, -.05, 1.50)), (tr[8], V(-.32, -.05, 1.70), V(-.50, -.06, 1.62)), (tr[6], V(-.30, .02, 1.28), V(-.46, 0, 1.16)), (tr[10], V(.20, 0, 1.98), V(.34, 0, 2.06)), (tr[10], V(-.12, 0, 2.02), V(-.22, 0, 2.16)), (tr[5], V(.26, -.06, 1.18), V(.44, -.08, 1.10))]
    for i, (a, b, c) in enumerate(br):
        P = curve([a, b, c], 9); B.add('br', tube(P, list(np.linspace(.055, .022, 9)), 8), 'ash', None, 1.2); B.add(f'w{i%2}', tube([q + V(0, -.01, .035) for q in P[1:]], list(np.linspace(.050, .062, 8)), 8), 'bone')
        for k, q in enumerate(P[2:]): L = rng.uniform(.12, .56); B.add(f'd{(i+k)%2}', tube([q, q + V(0, -.05, -L*.5), q + V(0, -.05, -L*.88), q + V(0, -.05, -L)], [.050, .024, .034, .008], 6), 'bone', None, 1.2)
    for i, (x, y, z, r) in enumerate(((.02, -.02, 1.86, .23), (.30, -.04, 1.70, .16), (-.28, -.05, 1.76, .17))): c = V(x, y, z); B.add(f'lb{i}', ellipsoid(c, (r, r*.9, r*.8), nu=18, nv=12), 'bone'); drips(B, c, (r, r*.9, r*.8), 6, .18, .62, rng)
    for i in range(7): a = pi*1.05 + i*.42; r = rng.uniform(.10, .30); B.add('m', ellipsoid(V(-.08 + cos(a)*.26, sin(a)*.18, .02), (r*.55, r*.40, .05 + r*.22), nu=12, nv=8), 'bone', None, .95)
    for i in range(4): B.add('run', tube([tr[i*2 + 1] + V(-.05 + .035*i, -.14 + i*.012, .16), tr[i*2] + V(-.05 + .035*i, -.17 + i*.012, 0)], [.018, .034], 6), 'bone', None, 1.2)
    return B, None

def press(p, chibi=False):
    B = body(); rng = random.Random(18); L = 1.42
    B.add('floor', box(V(0, .10, .04), (L, .66, .04)), 'stone', 1); [B.add(f'fl{i%2}{j}', box(V(-L + (i + .5)*2*L/7 + (j % 2)*.12, -.42 + j*.24, .06), (L/7*.94, .112, .035)), 'stone') for j in range(4) for i in range(7)]
    B.add('back', box(V(0, .66, .80), (L - .04, .03, .76)), 'umber', 0); [B.add(f'bk{i%2}', box(V(-L + .06 + (i + .5)*2*(L - .06)/14, .62, .80), (.090, .02, .74)), 'umber', 1) for i in range(14)]
    for x in (-L + .04, L - .04): timber(B, (x, -.50, .06), (x, -.50, 1.36), .062, name='pst'); timber(B, (x, .60, .06), (x, .60, 1.7), .055, name='psb')
    [timber(B, (s*(L - .06), -.50, 1.06), (s*(L - .34), -.50, 1.34), .040) for s in (-1, 1)]; timber(B, (-L - .05, -.50, 1.36), (L + .05, -.50, 1.36), .060)
    for j in range(6):         # one long roof, falling towards us, wax along its edge
        for i in range(14): x = -L - .14 + (i + .5*(j % 2) + .25)*(2*L + .28)/14.5; t = j/6; B.add(f'r{j}{i%2}', box(V(x, -.70 + t*1.42, 1.34 + t*.62 - rng.uniform(0, .02)), (.098, .165, .022), rot('x', 23) @ rot('z', rng.uniform(-3, 3))), 'ash')
    for i in range(15): x = -1.46 + i*.21 + rng.uniform(-.04, .04); h = rng.uniform(.10, .34); B.add(f'dr{i%2}', tube([V(x, -.80, 1.34), V(x, -.86, 1.30), V(x, -.86, 1.30 - h*.8), V(x, -.86, 1.30 - h)], [.050, .044, .034, .008], 6), 'bone', None, 1.2)
    c = V(.02, -.10, 0); B.add('bed', lathe([(.44, .08), (.46, .22), (.40, .24), (.001, .24)], c, seg=20), 'leather'); B.add('juice', lathe([(.001, .25), (.39, .25)], c, seg=20), 'amber', 3)          # the press
    for i in range(15): a = 2*pi*i/15; B.add(f'st{i%2}', box(c + V(cos(a)*.31, sin(a)*.31, .48), (.018, .052, .23), rot('z', degrees(a))), 'umber') if sin(a) < .5 else None
    for z in (.36, .62): B.add('hoop', lathe([(.335, z - .025), (.342, z + .025)], c, seg=20), 'steel', 2, 1.5)
    B.add('pulp', lathe([(.001, .74), (.29, .70)], c, seg=18), 'rust', 2); B.add('plate', lathe([(.27, .74), (.27, .82), (.001, .84)], c, seg=18), 'leather', 3); B.add('screw', tube([c + V(0, 0, .8), c + V(0, 0, 1.42)], [.060]*2, 10), 'steel'); [B.add('thr', lathe([(.060, z), (.082, z + .02), (.060, z + .04)], c, seg=12), 'steel', 1, 1.3) for z in np.arange(.88, 1.3, .085)]
    B.add('bar', tube([c + V(-.54, -.16, 1.12), c + V(.50, .06, 1.14)], [.036]*2, 8), 'umber', 3, 1.4); [timber(B, (c[0] + s*.56, c[1], .08), (c[0] + s*.56, c[1], 1.36), .055, 'umber') for s in (-1, 1)]
    for x, y, k in ((-1.02, -.24, 1.), (1.06, -.30, .92), (.94, .22, 1.)): b = V(x, y, .08); B.add('brl', lathe([(.17*k, 0), (.225*k, .24*k), (.17*k, .48*k), (.001, .48*k)], b, seg=16), 'leather'); [B.add('bh', lathe([(.21*k, z*k - .02), (.217*k, z*k + .02)], b, seg=16), 'steel', 1, 1.4) for z in (.12, .36)]
    for i in range(10): B.add(f'ap{i%3}', ellipsoid(V(-.66 + (i % 5)*.085 + (i//5)*.04, -.48 + (i//5)*.10, .13 + (i//5)*.04), (.055,)*3, nu=8, nv=6), 'coat' if i % 3 else 'kelp', None, 1.3)
    B.add('tub', lathe([(.001, .06), (.12, .06), (.15, .22), (.12, .20)], V(.44, -.56, 0), seg=14), 'leather', None, 1.2); B.add('cid', lathe([(.001, .19), (.125, .19)], V(.44, -.56, 0), seg=14), 'amber', 4, 1.3); return B, None

def hive(p, chibi=False):
    B = body(); rng = random.Random(7)
    for x, y in ((-.36, -.24), (.36, -.24), (-.34, .22), (.34, .22)): timber(B, (x*1.12, y*1.12, 0), (x, y, .50), .040)
    B.add('board', box(V(0, 0, .53), (.50, .40, .035)), 'leather', 3); B.add('edge', box(V(0, -.40, .53), (.50, .02, .035)), 'leather', 2); prof = [(.36, .57), (.42, .68), (.43, .82), (.40, .96), (.34, 1.10), (.25, 1.22), (.14, 1.31), (.05, 1.36)]
    for i in range(9): t = i/8; k = min(int(t*7), 6); u = t*7 - k; r = prof[k][0]*(1 - u) + prof[k+1][0]*u; z = prof[k][1]*(1 - u) + prof[k+1][1]*u; B.add(f'coil{i%2}', tube([V(cos(a)*(r - .03), sin(a)*(r - .03), z) for a in np.linspace(0, 2*pi, 26)], [.062]*26, 8), 'straw')
    B.add('knob', ellipsoid(V(0, 0, 1.42), (.06, .06, .06), nu=10, nv=8), 'straw', None, 1.2); B.add('door', ellipsoid(V(0, -.40, .66), (.10, .05, .075), nu=12, nv=8), 'ink', 0, 1.8)
    for i, (x, L) in enumerate(((-.30, .34), (-.19, .16), (-.06, .22), (.10, .48), (.21, .24), (.33, .36))): B.add(f'w{i%2}', tube([V(x, -.36, .60), V(x, -.43, .55), V(x, -.45, .53 - L*.8), V(x, -.45, .53 - L)], [.06, .046, .036, .008], 6), 'bone', None, 1.2)
    B.add('spill', tube(curve([V(.16, -.28, 1.12), V(.22, -.38, .92), V(.18, -.44, .74), V(.20, -.42, .62)], 9), [.05, .046, .042, .04, .04, .044, .048, .05, .05], 8), 'bone', None, 1.15); B.add('pud', ellipsoid(V(.08, -.48, .01), (.24, .12, .03), nu=14, nv=6), 'bone')
    for x, y, z in ((-.40, -.44, 1.18), (.46, -.44, .98), (-.12, -.50, .92)): B.add('bee', ellipsoid(V(x, y, z), (.036, .03, .026), nu=6, nv=5), 'amber', 4, 2)
    return B, None

# ---------------------------------------------------------------- mine
def cocoon(p, chibi=False):
    """Hung up, wrapped up. Whoever is inside has their arms crossed."""
    B = body(); rng = random.Random(12); prof = [(.012, 2.30), (.05, 2.12), (.16, 1.96), (.27, 1.72), (.325, 1.42), (.32, 1.10), (.26, .78), (.16, .50), (.05, .32), (.004, .22)]; B.add('silk', lathe(prof, seg=22), 'bone')
    rad = lambda z: np.interp(-z, [-q[1] for q in prof], [q[0] for q in prof]); on = lambda x, z, k=1.03: V(x, -(max(rad(z)**2 - x*x, 0)**.5)*k, z)
    def skin(name, fn, level): B.add(name, sheet(fn, 8, 8), 'tallow', level, 1.25)
    skin('head', lambda u, v: on(.125*(2*u - 1)*sin(pi*(.06 + .88*v))**.55, 1.86 - .34*v), 1); skin('brow', lambda u, v: on(.075*(2*u - 1)*sin(pi*(.1 + .8*v)), 1.76 - .16*v, 1.05), 2)
    skin('bust', lambda u, v: on((.06 + .155*min(v*5, 1)**.6*(1 - .42*max(v - .3, 0)))*(2*u - 1), 1.54 - .74*v), 1); [B.add('arm', tube([on(s_*.19, 1.36, 1.06), on(s_*.05, 1.10, 1.06), on(-s_*.12, 1.24, 1.06)], [.030, .028, .022], 6), 'tallow', 2, 1.5) for s_ in (-1, 1)]
    skin('knee', lambda u, v: on(.13*(2*u - 1)*(1 - .55*v), .82 - .36*v), 1)
    for i, (z, k) in enumerate(((1.62, -.30), (1.02, .34), (.84, -.30), (.52, .3))): B.add(f'wr{i%2}', tube([on(x, z + k*x, 1.05) for x in np.linspace(-rad(z)*.96, rad(z)*.96, 11)], [.014]*11, 5), 'ash', 4, 1.35)
    B.add('rope', tube([V(0, 0, 2.2), V(0, 0, 2.72)], [.030, .026], 6), 'ash', 3, 1.5)
    for x, y, z, x1 in ((-.10, -.06, 1.98, -.30), (.10, -.06, 1.98, .26)): B.add('guy', tube([V(x, y, z), V(x1, y, 2.74)], [.011]*2, 5), 'ash', 2, 1.6)
    for x, z, x1, y1 in ((-.16, .62, -.52, -.12), (.16, .62, .50, -.16), (.02, .40, .14, -.42), (-.06, .40, -.22, -.38)): B.add('peg', tube([V(x, -.06, z), V(x1, y1, .02)], [.012]*2, 5), 'ash', 3, 1.5)
    B.add('spun', ellipsoid(V(0, -.08, .0), (.46, .34, .055), nu=18, nv=6), 'ash'); [B.add(f'l{i%2}', boulder((x, y, .05), (r, r*.8, r*.7), 60 + i), 'ash' if i % 2 else 'umbra') for i, (x, y, r) in enumerate(((-.40, -.16, .11), (.38, -.22, .12), (.16, -.38, .08), (-.18, -.36, .09)))]; return B, None

def stalagmite(p, chibi=False):
    B = body()
    for i, (x, y, r, h) in enumerate(((.02, .10, .30, 1.90), (-.28, -.06, .21, 1.16), (.30, -.04, .20, .86), (.08, -.28, .16, .56), (-.44, .06, .11, .48))):
        n = max(5, int(h*7)); prof = []
        for j in range(n + 1): t = j/n; q = r*(1 - t)**.72*(1 + .02*i) + .012; prof += [(q*(1.10 if j % 2 else .96), h*t)] if j < n else [(.004, h)]
        v, f = lathe(prof, V(x, y, 0), rot('y', (3, -5, 6, 2, -8)[i]) @ rot('x', 2), 11); B.add(f's{i}', (v, f), 'umbra'); B.add(f't{i}', ellipsoid(V(x, y, 0) + rot('y', (3, -5, 6, 2, -8)[i]) @ V(0, -.01, h - .03), (.035, .035, .05), nu=8, nv=6), 'bone', 3, 1.4)
        B.add(f'g{i}', tube([V(x - r*.35, y - r*.92, h*.10 + .06), V(x - r*.26, y - r*.72, h*.40), V(x - r*.12, y - r*.42, h*.72)], [.03, .024, .012], 6), 'umbra', 4, 1.1)
    B.add('pool', lathe([(.001, 0), (.56, 0)], V(0, -.12, .004), seg=20), 'umbra', 1, .8); [B.add('peb', boulder((x, y, .03), (.07, .06, .05), 30 + int(x*20)), 'umbra') for x, y in ((-.46, -.34), (.44, -.36), (-.10, -.46))]; return B, None

def winch(p, chibi=False):
    B = body(); rng = random.Random(29); L = 1.40; [B.add(f'd{i%2}', box(V(-L + (i + .5)*2*L/12, .0, .07 + rng.uniform(-.01, .01)), (L/12*.92, .66, .04), rot('z', rng.uniform(-1.5, 1.5))), 'umber') for i in range(12)]; [timber(B, (-L, y, .02), (L, y, .02), .055, level=1, name='sk') for y in (-.62, .6)]
    for y, k in ((.42, 'b'), (-.40, 'f')):     # two trestles
        for x in (-.86, .74): timber(B, (x - .30, y, .08), (x, y, 1.50), .060, name='t' + k); timber(B, (x + .30, y, .08), (x, y, 1.50), .060, name='u' + k); timber(B, (x - .19, y, .62), (x + .19, y, .62), .040, name='v' + k)
    B.add('axle', tube([V(-1.20, .0, 1.42), V(1.24, .0, 1.42)], [.050]*2, 10), 'steel', None, 1.3); B.add('drum', tube([V(-.62, 0, 1.42), V(.46, 0, 1.42)], [.26]*2, 18), 'leather')
    for i in range(12): x = -.52 + i*.080; B.add(f'rp{i%2}', tube([V(x + .02*cos(a), cos(a)*.285, 1.42 + sin(a)*.285) for a in np.linspace(0, 2*pi, 22)], [.044]*22, 6), 'linen' if i < 9 else 'leather', None if i < 9 else 1)
    for x in (-.66, .50): B.add('disc', tube([V(x - .02, 0, 1.42), V(x + .02, 0, 1.42)], [.40]*2, 20), 'umber')
    w = V(.78, -.56, .98); ring_ = [w + V(cos(a)*.40, 0, sin(a)*.40) for a in np.linspace(0, 2*pi, 30)]; B.add('rim', tube(ring_, [.045]*30, 6), 'rust', None, 1.3); [B.add('spk', tube([w, w + V(cos(a)*.38, 0, sin(a)*.38)], [.028]*2, 6), 'rust', None, 1.2) for a in np.linspace(.3, 2*pi + .3, 7)[:-1]]; [B.add('cog', box(w + V(cos(a)*.46, 0, sin(a)*.46), (.035, .035, .035), rot('y', -degrees(a))), 'rust', 3, 1.2) for a in np.linspace(0, 2*pi, 17)[:-1]]; B.add('hub', ellipsoid(w + V(0, -.04, 0), (.07, .05, .07), nu=10, nv=8), 'brass', None, 1.4)
    q = V(.62, -.50, 1.52); B.add('pin', tube([q + V(cos(a)*.15, 0, sin(a)*.15) for a in np.linspace(0, 2*pi, 18)], [.05]*18, 6), 'rust', None, 1.3); B.add('pih', ellipsoid(q + V(0, -.04, 0), (.06, .04, .06), nu=10, nv=8), 'brass', None, 1.4)
    c = V(-1.20, 0, 1.42); B.add('crk', tube([c, c + V(-.06, -.30, -.26), c + V(-.26, -.30, -.26)], [.034]*3, 6), 'steel', None, 1.4)
    B.add('fall', tube([V(-.30, -.28, 1.40), V(-.30, -.46, .98), V(-.30, -.50, .62)], [.026]*3, 6), 'linen', 3, 1.5); b = V(-.30, -.54, .12); B.add('kib', lathe([(.17, 0), (.235, .22), (.20, .42), (.17, .40)], b, seg=16), 'rust'); [B.add('kh', lathe([(q, z - .02), (q + .01, z + .02)], b, seg=16), 'steel', 1, 1.4) for q, z in ((.215, .12), (.222, .32))]; B.add('bail', tube([b + V(-.19, 0, .38), b + V(-.12, .02, .52), b + V(0, .03, .56), b + V(.12, .02, .52), b + V(.19, 0, .38)], [.018]*5, 6), 'steel', 2, 1.5)
    [B.add(f'ore{i%2}', boulder(b + V((i - 1)*.09, -.03 + .04*(i % 2), .41), (.09, .08, .07), i + 70), 'umbra') for i in range(3)]; [B.add(f'or{i%2}', boulder((x, y, z), (r, r*.8, r*.75), i + 80), 'umbra') for i, (x, y, z, r) in enumerate(((.16, -.46, .16, .13), (.36, -.40, .18, .15), (.28, -.58, .14, .09), (1.24, -.50, .16, .12)))]
    timber(B, (-1.04, -.50, .08), (-1.22, -.10, 1.10), .024, 'umber', 3, 1.4, 'pick'); B.add('ph', tube(curve([V(-1.42, -.14, 1.00), V(-1.22, -.10, 1.12), V(-1.00, -.10, 1.04)], 7), [.012, .03, .036, .04, .036, .03, .012], 6), 'steel', 2, 1.5)
    for i, (x, z, x1, z1) in enumerate(((-.86, 1.50, -.60, 1.0), (.74, 1.50, .50, 1.1), (.74, 1.40, 1.0, .70), (-.80, 1.10, -1.06, .55))): B.add('silk', tube([V(x, -.46, z), V((x + x1)/2, -.48, (z + z1)/2 - .08), V(x1, -.46, z1)], [.010]*3, 5), 'ash', 3, 1.6)
    return B, None

# ---------------------------------------------------------------- hall
def mirror(p, chibi=False):
    B = body(); w, z0, z1 = .40, .34, 1.72; edge = lambda t: (V(-w, 0, z0 + (z1 - z0)*t*2.5) if t < .4 else V(-w*cos((t - .4)/.2*pi), 0, z1 + w*1.05*sin((t - .4)/.2*pi)) if t < .6 else V(w, 0, z1 - (z1 - z0)*(t - .6)*2.5)); y = -.02; inside = lambda x, z, k=1.: V(x, y - .02*k, z); hw = lambda z: (w - .035)*(1 if z < z1 else max(0, 1 - ((z - z1)/(w*1.02))**2)**.5)
    B.add('back', sheet(lambda u, v: V((2*u - 1)*hw(z0 + v*(z1 + w - z0)), y, z0 + v*(z1 + w - z0)), 10, 26), 'umbra', 1)
    band = lambda n, x0, k, lv, a, b: B.add(n, sheet(lambda u, v: inside(np.clip(x0 + (a + (b - a)*v - 1.1)*k + u*.09*(1 if n == 's1' else .5), -hw(a + (b - a)*v), hw(a + (b - a)*v)), a + (b - a)*v), 1, 24), 'umbra', lv, 1.1)
    band('s1', -.16, .42, 2, z0, z1 + .30); band('s2', .02, .42, 2, z0, z1 + .30); band('s3', -.24, .42, 3, z0 + .4, z1 + .28)
    B.add('gh', sheet(lambda u, v: inside(.06 + (2*u - 1)*(.055 + .085*sin(min(v*1.15, 1)*pi*.55)), 1.34 - v*.96, 2), 6, 12), 'umbra', 3, 1.2); B.add('gf', ellipsoid(V(.055, y - .045, 1.47), (.082, .012, .115), nu=12, nv=10), 'umbra', 4, 1.4); [B.add('ge', ellipsoid(V(.055 + s*.030, y - .062, 1.48), (.016, .008, .022), nu=6, nv=5), 'ink', 0, 3) for s in (-1, 1)]       # it is not facing the way you are
    B.add('frame', tube([edge(t) for t in np.linspace(0, 1, 44)], [.060]*44, 8), 'brass', None, 1.2); B.add('sill', tube([V(-w, 0, z0), V(w, 0, z0)], [.060]*2, 8), 'brass', None, 1.2); B.add('bead', tube([edge(t)*V(.90, 1, 1) + V(0, -.05, .02 if t < .4 or t > .6 else -.04) for t in np.linspace(.02, .98, 44)], [.016]*44, 6), 'brass', 1, 1.3)
    for s in (-1, 1): B.add('foot', tube(curve([V(s*.40, 0, .50), V(s*.44, -.10, .22), V(s*.40, -.30, .06), V(s*.50, -.38, .05)], 9), [.050]*9, 8), 'leather', None, 1.2); B.add('leg', tube([V(s*.44, .04, 1.05), V(s*.46, .16, .05)], [.040]*2, 6), 'leather', 1); B.add('piv', ellipsoid(V(s*.455, -.02, 1.10), (.055,)*3, nu=10, nv=8), 'brass', 3, 1.4)
    B.add('crest', ellipsoid(V(0, -.02, z1 + w*1.05 + .07), (.10, .05, .085), nu=12, nv=8), 'brass', None, 1.4); [B.add('curl', tube(curve([V(s*.05, -.02, z1 + w + .05), V(s*.18, -.02, z1 + w + .06), V(s*.25, -.02, z1 + w - .03)], 7), [.032, .03, .028, .026, .024, .022, .02], 6), 'brass', None, 1.3) for s in (-1, 1)]; return B, None

def shelf(p, chibi=False):
    B = body(); rng = random.Random(41); L, H, D_ = 1.46, 2.12, .20; B.add('back', box(V(0, .14, H/2), (L, .03, H/2)), 'leather', 0); f = -D_
    for x in (-L, -.49, .49, L): B.add('up', box(V(x, 0, H/2), (.055, D_, H/2)), 'leather')
    zs = (.16, .66, 1.12, 1.56); [B.add(f'sh{i}', box(V(0, 0, z), (L, D_ - .02, .028)), 'leather', 3 if i else None) for i, z in enumerate(zs)]; B.add('plinth', box(V(0, -.02, .07), (L + .05, D_ + .02, .08)), 'leather'); B.add('corn', box(V(0, -.02, H + .02), (L + .08, D_ + .05, .055)), 'leather', None, 1.1); B.add('cor2', box(V(0, -.05, H - .06), (L + .04, D_ + .02, .03)), 'brass', 1, 1.2)
    col = ('coat', 'scarf', 'umber', 'moss', 'plum', 'robe', 'rust', 'cloth')
    for j, z in enumerate(zs):
        top = (zs + (H - .06,))[j + 1] - z - .06
        for b in range(3):
            x = -L + .08 + b*.975; e = x + .82; gapat = x + rng.uniform(.25, .65)
            if (j, b) in ((1, 1),): e = x + .30
            while x < e - .03:
                if rng.random() < .10: x += rng.uniform(.05, .13); continue
                w, h = rng.uniform(.028, .050), top*rng.uniform(.68, .97); r = rng.choice(col); tilt = 0 if rng.random() < .85 else rng.uniform(6, 14); R = rot('y', tilt); B.add(f'bk{int(x*40)%3}', box(V(x + w + tilt*.006, f + .07, z + .03 + h/2), (w, .08, h/2), R), r, None, 1.1)
                if rng.random() < .55: B.add('gilt', box(V(x + w + tilt*.006, f - .018, z + .03 + h*.72), (w*.9, .006, .016), R), 'brass', 2, 1.6)
                x += w*2 + .008
    c = V(-.02, -.04, zs[1] + .03); B.add('skb', ellipsoid(c + V(.10, 0, .10), (.085, .08, .085), nu=14, nv=10), 'bone', None, 1.2); B.add('skj', box(c + V(.10, -.04, .03), (.05, .04, .03)), 'bone', None, 1.2); [B.add('ske', ellipsoid(c + V(.10 + s*.034, -.078, .095), (.022, .012, .024), nu=6, nv=5), 'ink', 0, 2.4) for s in (-1, 1)]; candle(B, c + V(.28, -.02, 0), .20, .04)
    for i in range(3): B.add(f'top{i}', box(V(.72 + i*.02, -.02, H + .10 + i*.065), (.20 - i*.02, .13, .030), rot('z', (8, -12, 20)[i])), ('coat', 'moss', 'plum')[i], None, 1.1)
    B.add('fl1', box(V(.70, -.40, .035), (.15, .11, .032), rot('z', 24)), 'scarf'); B.add('fl2', box(V(.48, -.46, .03), (.13, .09, .028), rot('z', -18)), 'coat'); B.add('pg', box(V(-.60, -.42, .012), (.12, .08, .008), rot('z', 12)), 'linen', 4); return B, None

def table(p, chibi=False):
    """Laid for a dinner that has been waiting a long time."""
    B = body(); rng = random.Random(23); L, W, H = 1.46, .36, .74
    for x in (-1.0, 0., 1.0):  # chairs on the far side; one stands empty by being gone
        if x == 0.: continue
        B.add('cb', box(V(x, .54, .74), (.20, .03, .56)), 'leather'); B.add('cp', box(V(x, .50, .92), (.13, .02, .26)), 'coat', None, 1.1); [B.add('cf', ellipsoid(V(x + s*.19, .54, 1.33), (.045, .045, .06), nu=8, nv=6), 'brass', None, 1.3) for s in (-1, 1)]
    [timber(B, (s*(L - .16), t*.26, 0), (s*(L - .16), t*.26, H), .060, name=f'lg{t}') for s in (-1, 1) for t in (-1, 1)]; B.add('top', box(V(0, 0, H), (L, W, .04)), 'leather', 3)
    def cloth(u, v): x = -L*.985 + 2*L*.985*u; return V(x, -W - .02 - .035*sin(x*9.)*v - .02*v, H + .045 - v*(.40 + .07*sin(x*3.1 + 1) + .03*sin(x*11)))
    B.add('drape', sheet(cloth, 60, 8), 'linen'); B.add('cloth', box(V(0, 0, H + .045), (L*.985, W, .012)), 'linen', 3); B.add('run', box(V(0, .02, H + .062), (L*.985, .12, .008)), 'coat', 2, 1.1); [B.add('rune', box(V(0, .02 + s*.12, H + .066), (L*.985, .012, .008)), 'brass', 2, 1.3) for s in (-1, 1)]
    for x, y, r in ((-.72, -.12, .17), (.30, -.22, .12)): B.add('stain', lathe([(.001, 0), (r, 0)], V(x, y, H + .062), seg=14), 'linen', 2, 1.05)
    for i, x in enumerate((-1.14, -.70, .22, .68, 1.16)): c = V(x, -.20, H + .07); B.add('plate', lathe([(.001, .01), (.085, .01), (.125, .025), (.115, .035)], c, seg=16), 'steel', None, 1.1); B.add('fk', tube([c + V(-.16, -.07, 0), c + V(-.16, .07, 0)], [.011]*2, 5), 'steel', 3, 1.5); B.add('gob', lathe([(.05, 0), (.015, .03), (.015, .10), (.05, .14), (.055, .21), (.045, .21)], c + V(.16, .08, 0), seg=10), 'brass', None, 1.3)
    c = V(-.24, -.10, H + .06); B.add('dish', lathe([(.001, 0), (.24, 0), (.25, .03)], c, seg=18), 'steel', 2); B.add('dome', ellipsoid(c + V(0, 0, .02), (.19, .17, .20), nu=18, nv=10, cut=(0, 1)), 'steel'); B.add('dk', ellipsoid(c + V(0, 0, .25), (.032,)*3, nu=8, nv=6), 'brass', 3, 1.5)
    for x in (-.94, .46, .92): b = V(x, .06, H + .06); B.add('cs', lathe([(.08, 0), (.02, .04), (.02, .14), (.055, .17)], b, seg=10), 'brass', None, 1.3); candle(B, b + V(0, 0, .16), .22 + .05*(x > 0), .034)
    for x, y in ((.02, .22), (.12, .16), (-.02, .13)): B.add('ap', ellipsoid(V(x, y, H + .10), (.055,)*3, nu=8, nv=6), 'rust', None, 1.2)
    B.add('web', tube([V(-.94, .04, 1.10), V(-.58, .02, .98), V(-.24, -.08, 1.03)], [.008]*3, 5), 'ash', 2, 1.5); return B, None

def candelabra(p, chibi=False):
    B = body(); off = bool(p.get('off')); B.add('base', lathe([(.27, 0), (.26, .05), (.15, .09), (.08, .16)], seg=18), 'brass'); [B.add('claw', tube(curve([V(cos(a)*.10, sin(a)*.10, .14), V(cos(a)*.26, sin(a)*.24, .12), V(cos(a)*.36, sin(a)*.32, .0)], 7), [.03]*7, 6), 'brass', None, 1.2) for a in (radians(200), radians(270), radians(340))]
    B.add('stem', lathe([(.05, .14), (.035, .4), (.065, .52), (.03, .60), (.030, .98), (.06, 1.06), (.03, 1.12), (.03, 1.34)], seg=12), 'brass'); tips = [(0, -.02, 1.52), (-.27, -.03, 1.36), (.27, -.03, 1.36), (-.50, -.02, 1.24), (.50, -.02, 1.24)]
    for x, y, z in tips[1:]: B.add('arm', tube(curve([V(0, 0, 1.02 if abs(x) < .4 else .90), V(x*.55, y, z - .36), V(x*.98, y, z - .22), V(x, y, z - .05)], 10), [.026]*10, 6), 'brass', None, 1.2)
    B.add('top', tube([V(0, 0, 1.30), V(0, 0, 1.50)], [.03]*2, 6), 'brass')
    for i, (x, y, z) in enumerate(tips): B.add('cup', lathe([(.02, -.06), (.075, -.01), (.088, .03), (.001, .02)], V(x, y, z), seg=12), 'brass', 3, 1.2); candle(B, (x, y, z + .02), (.34, .26, .30, .20, .16)[i], .046, off); B.add('run', limb(V(x + .03, y - .06, z + .02), V(x + .03, y - .07, z - .12 - .05*(i % 3)), .024, .020, 6), 'linen', None, 1.4)
    return B, None

# ---------------------------------------------------------------- crown
def greatlamp(p, chibi=False):
    """The Hollow Lamp, asleep. The legs are folded and the eye is shut."""
    B = body(); yc = .10; C_ = V(0, yc, 0); hexa = lambda r, z, k=0.: [V(cos(a)*r, yc + sin(a)*r*.82, z) for a in np.linspace(pi, 2*pi, 7)]
    B.add('dais', lathe([(1.62, 0), (1.62, .10), (1.5, .12), (.001, .12)], C_, seg=26), 'stone', 1); [B.add(f'd{i%2}', box(C_ + V(cos(a)*1.58, sin(a)*1.58, .055), (.08, .19, .055), rot('z', degrees(a))), 'stone') for i in range(12) for a in [pi + pi*(i + .5)/12]]; v = B[0].verts
    sq = lambda q: q._replace(verts=np.array(q.verts)*V(1, .60, 1) + V(0, yc*.4, 0)); B[:] = body().__class__([sq(q) for q in B]); E = body()
    E.add('pan', lathe([(.62, .30), (1.02, .46), (1.12, .62), (1.12, .76), (.96, .84), (.001, .84)], seg=26), 'umbra'); E.add('rimb', lathe([(1.13, .60), (1.17, .69), (1.13, .78)], seg=26), 'brass', None, 1.2); E.add('neck', lathe([(.96, .84), (.86, .94), (.86, 1.02)], seg=26), 'brass')
    E.add('dark', lathe([(.80, .98), (.92, 1.8), (.92, 2.4), (.78, 3.12)], seg=26), 'void', 0, .9); E.add('haze', ellipsoid(V(0, -.80, 2.02), (.56, .14, .74), nu=20, nv=14), 'void', 1); E.add('haz2', ellipsoid(V(0, -.88, 2.02), (.40, .12, .52), nu=20, nv=14), 'void', 2)
    lid = lambda k, y: [V(x, y, 2.02 - .13*(1 - (x/.44)**2)*k) for x in np.linspace(-.44, .44, 15)]; E.add('lid', tube(lid(1, -1.02), [.010] + [.036]*13 + [.010], 6), 'blackfire', 2, 1.8); E.add('lid2', tube(lid(1.25, -1.05), [.006] + [.014]*13 + [.006], 6), 'blackfire', 3, 2.2); [E.add('lash', tube([V(x, -1.02, 2.02 - .13*(1 - (x/.44)**2)), V(x*1.16, -1.04, 1.80 - .05*(1 - abs(x)*2))], [.018, .004], 5), 'blackfire', 1, 1.6) for x in (-.36, -.22, -.08, .08, .22, .36)]
    for a, (z0, z1), lean_ in ((214, (1.02, 1.72), .0), (244, (2.46, 3.12), .0), (262, (1.02, 1.36), 0.), (281, (2.66, 3.12), .0), (300, (1.02, 1.58), .0), (322, (2.40, 3.12), 0), (330, (1.02, 1.34), 0)):       # glass left in the frame, in points
        t = radians(a); w = .17; up = z0 < 2; r0 = .90; q = [V(cos(t + s*w)*r0, sin(t + s*w)*r0, z0 if up else z1) for s in (-1, 1)] + [V(cos(t + .05)*(r0 + .06), sin(t + .05)*(r0 + .06), z1 if up else z0)]; E.add(f'gl{a}', flat((np.array(q), [(0, 1, 2)])), 'umbra', 2, 1.2); E.add('ge', tube([q[0], q[2]], [.016]*2, 4), 'umbra', 4, 1.6)
    for a in (180, 216, 252, 288, 324, 360): t = radians(a); E.add(f'bar{a}', tube([V(cos(t)*.90, sin(t)*.90, .96), V(cos(t)*1.03, sin(t)*1.03, 1.8), V(cos(t)*1.03, sin(t)*1.03, 2.4), V(cos(t)*.88, sin(t)*.88, 3.16)], [.056]*4, 8), 'rust', None, 1.5)
    for z, r in ((1.44, .985), (2.72, .985)): E.add('belt', lathe([(r + .02, z), (r + .045, z + .04), (r + .02, z + .08)], seg=26), 'umbra', None, 1.2)
    E.add('collar', lathe([(.90, 3.10), (1.12, 3.18), (1.18, 3.28), (1.12, 3.34)], seg=26), 'brass'); E.add('cap', lathe([(1.14, 3.32), (.98, 3.56), (.66, 3.80), (.46, 3.98), (.42, 4.18), (.50, 4.24), (.46, 4.30), (.24, 4.44), (.001, 4.50)], seg=26), 'umbra'); [E.add('seam', tube([V(cos(t)*1.13, sin(t)*1.13, 3.34), V(cos(t)*.99, sin(t)*.99, 3.57), V(cos(t)*.68, sin(t)*.68, 3.81), V(cos(t)*.47, sin(t)*.47, 3.99)], [.030]*4, 6), 'umbra', 3, 1.3) for t in np.linspace(pi*1.08, pi*1.92, 6)]
    for i in range(9): t = pi + pi*(i + .5)/9; E.add('vent', box(V(cos(t)*.45, sin(t)*.45, 4.09), (.02, .05, .06), rot('z', degrees(t))), 'ink', 0, 1.8); E.add('spk', tube([V(cos(t)*1.15, sin(t)*1.15, 3.30), V(cos(t)*1.28, sin(t)*1.28, 3.52)], [.045, .006], 6), 'brass', None, 1.4)
    E.add('ring', tube([V(cos(t)*.24, -.04, 4.72 + sin(t)*.25) for t in np.linspace(0, 2*pi, 25)], [.045]*25, 8), 'brass', None, 1.3)
    for s in (-1, 1):          # legs drawn up like a sleeping spider's
        for y, k in ((-.62, 1.), (.10, .9)): E.add(f'leg{s}{y}', tube(curve([V(s*.80, y, .52), V(s*1.26, y - .10, 1.02*k), V(s*1.50, y - .16, .70*k), V(s*1.40, y - .24, .16), V(s*1.22, y - .30, .12)], 14), [.085, .085, .08, .08, .085, .09, .08, .072, .068, .064, .06, .056, .05, .02], 8), 'umbra', None if y < 0 else 2, 1.2); E.add('kne', ellipsoid(V(s*1.33, y - .115, 1.00*k), (.10, .10, .10), nu=10, nv=8), 'brass', None, 1.3)
    for x, y, z, n, lamp in ((-1.12, -.42, 3.20, 7, 1), (1.10, -.46, 3.20, 11, 1), (.56, -1.06, 3.16, 3, 0), (-.62, -1.02, 3.16, 4, 0)):       # smaller lamps it has collected
        for i in range(n): E.add('chn', ellipsoid(V(x, y, z - .10 - i*.105), (.034, .026, .058) if i % 2 else (.018, .026, .058), nu=8, nv=6), 'steel', 2 if i % 2 else 1, 1.4)
        q = V(x, y, z - .10 - n*.105)
        if lamp: E.add('lc', lathe([(.02, .02), (.13, -.06), (.13, -.09)], q, seg=10), 'brass', None, 1.4); E.add('lg', lathe([(.095, -.08), (.11, -.18), (.095, -.28)], q, seg=10), 'void', 1, 1.2); [E.add('lb', tube([q + V(cos(t)*.115, sin(t)*.115, -.08), q + V(cos(t)*.115, sin(t)*.115, -.30)], [.014]*2, 5), 'brass', 1, 1.6) for t in (pi, 1.35*pi, 1.65*pi, 2*pi)]; E.add('lf', lathe([(.12, -.28), (.13, -.33), (.001, -.35)], q, seg=10), 'brass', None, 1.4)
    join(B, E, (0, .06, .10)); return B, None

def beacon(p, chibi=False):
    """A lens on a stone post. Lit, it throws; out, it waits."""
    B = body(); lit = not p.get('off'); B.add('b0', box(V(0, 0, .07), (.44, .40, .07)), 'stone'); B.add('b1', box(V(0, 0, .19), (.35, .32, .06)), 'stone', None); B.add('sh', lathe([(.25, .25), (.20, .34), (.18, .74), (.23, .84), (.30, .88)], seg=8), 'stone'); B.add('bz', lathe([(.21, .46), (.225, .50), (.21, .54)], seg=16), 'brass', None, 1.4)
    zc, r = 1.34, .36; B.add('dish', lathe([(.12, .88), (.32, .94), (.36, 1.0), (.30, 1.02), (.001, 1.02)], seg=18), 'brass')
    for s in (-1, 1): B.add('yoke', tube(curve([V(s*.20, 0, .98), V(s*.42, 0, 1.08), V(s*.47, 0, zc), V(s*.42, 0, zc + .20)], 9), [.040]*9, 6), 'brass', 1, 1.2); B.add('pv', ellipsoid(V(s*.47, -.02, zc), (.055,)*3, nu=10, nv=8), 'brass', 3, 1.4)
    disc = lambda n, q, lv, y: glass(B, n, lathe([(.001, 0), (q, 0)], V(0, y, zc), rot('x', 90), 26), lit, lv, 1.); disc('g1', r, 1, -.06); disc('g2', r*.82, 2, -.09); disc('g3', r*.60, 3, -.12); disc('g4', r*.34, 4, -.15)
    ring = lambda q, w, lv, y, wt: B.add('rg', tube([V(cos(t)*q, y, zc + sin(t)*q) for t in np.linspace(0, 2*pi, 33)], [w]*33, 6), 'brass', lv, wt); ring(r + .02, .042, None, -.06, 1.4); ring(r*.71, .012, 1, -.14, 1.5)
    B.add('hood', lathe([(.20, 0), (.24, .05), (.12, .16), (.03, .20), (.001, .20)], V(0, 0, zc + r + .03), seg=14), 'brass'); B.add('sp', lathe([(.03, .18), (.055, .24), (.02, .29), (.001, .40)], V(0, 0, zc + r + .03), seg=8), 'brass', 3, 1.4); return B, None

def statue(p, chibi=False):
    """A stone keeper on one knee, holding up a lamp that has nothing in it."""
    B = body(); S = 'stone'; B.add('p0', box(V(0, 0, .08), (.54, .48, .08)), S, 1); B.add('p0t', box(V(0, 0, .165), (.54, .48, .008)), S, 2); B.add('p1', box(V(0, 0, .20), (.48, .42, .05)), S, 1); z = .24
    n0 = len(B)
    B.add('skirt', lathe([(.40, z), (.38, z + .12), (.29, z + .38), (.20, z + .60)], V(-.02, .06, 0), seg=18), S); [B.add(f'fold{i%2}', tube([V(-.02 + cos(a)*.39, .06 + sin(a)*.38, z), V(-.02 + cos(a)*.30, .06 + sin(a)*.29, z + .36), V(-.02 + cos(a)*.20, .06 + sin(a)*.2, z + .58)], [.036, .03, .016], 6), S, None, 1.1) for i, a in enumerate(np.linspace(pi*1.05, pi*1.95, 7))]
    B.add('knee', limb(V(.14, -.10, z + .40), V(.18, -.34, z + .36), .11, .10, 10), S, None, 1.1); B.add('shin', limb(V(.18, -.35, z + .34), V(.18, -.32, z + .06), .085, .075, 10), S); B.add('boot', ellipsoid(V(.18, -.40, z + .05), (.08, .13, .06), nu=10, nv=8), S)
    B.add('torso', ellipsoid(V(0, .02, z + .76), (.20, .16, .27), rot('x', 10), nu=16, nv=12), S); B.add('cape', ellipsoid(V(0, .05, z + .92), (.29, .20, .15), nu=16, nv=10), S, None, 1.1); B.add('scarf', lathe([(.13, 0), (.16, .04), (.12, .09)], V(0, -.02, z + 1.02), rot('x', 14), 14), S, 3, 1.2)
    h = V(.0, -.08, z + 1.20); B.add('head', ellipsoid(h, (.135, .135, .155), nu=16, nv=12), S); B.add('brim', lathe([(.001, .02), (.24, -.02), (.25, .01), (.14, .05)], h + V(0, -.02, .05), rot('x', 16), 18), S, None, 1.3); B.add('hat', ellipsoid(h + V(0, .01, .11), (.145, .145, .12), nu=14, nv=10), S); B.add('shade', ellipsoid(h + V(0, -.12, -.02), (.085, .03, .05), nu=10, nv=6), S, 0, 1.5); B.add('chin', ellipsoid(h + V(0, -.11, -.085), (.07, .04, .05), nu=10, nv=6), S, 3, 1.2)
    B.add('armR', limb(V(-.22, 0, z + .92), V(-.36, -.14, z + .70), .070, .062, 10), S, None, 1.2); B.add('foreR', limb(V(-.36, -.14, z + .70), V(-.34, -.22, z + 1.02), .060, .05, 10), S, None, 1.2); B.add('handR', ellipsoid(V(-.34, -.23, z + 1.07), (.055,)*3, nu=8, nv=6), S, 3, 1.3)
    B.add('armL', limb(V(.22, 0, z + .92), V(.30, -.14, z + .66), .070, .062, 10), S, None, 1.2); B.add('foreL', limb(V(.30, -.14, z + .66), V(.17, -.34, z + .56), .06, .05, 10), S, None, 1.2)
    q = V(-.34, -.24, z + 1.05); B.add('lr', tube([q + V(cos(t)*.06, 0, .10 + sin(t)*.06) for t in np.linspace(0, 2*pi, 13)], [.015]*13, 5), S, 1, 1.4); q = V(-.34, -.26, z + 1.06); B.add('hang', tube([q, q + V(0, -.05, -.12)], [.016]*2, 5), S, 1, 1.5); k = q + V(0, -.07, -.12)
    B.add('cap', lathe([(.02, .04), (.13, -.05), (.13, -.08)], k, seg=12), S, None, 1.4); B.add('in', lathe([(.085, -.07), (.10, -.18), (.085, -.29)], k, seg=12), 'ink', 0, 1.2); [B.add('br', tube([k + V(cos(t)*.105, sin(t)*.105, -.07), k + V(cos(t)*.105, sin(t)*.105, -.30)], [.016]*2, 5), S, 3, 1.6) for t in (pi, 1.35*pi, 1.65*pi, 2*pi)]; B.add('bs', lathe([(.11, -.29), (.13, -.31), (.13, -.35), (.001, -.36)], k, seg=12), S, None, 1.4)
    k_ = V(1.22, 1.15, 1.22); B[n0:] = [q._replace(verts=(q.verts - V(0, 0, z))*k_ + V(0, 0, z)) for q in B[n0:]]
    for x, y, zz, r in ((-.40, -.36, .16, .08), (.40, -.32, .16, .06), (.30, .02, z + 1.16, .07), (-.10, -.12, z + 1.66, .05)): B.add('ms', ellipsoid(V(x, y - .02, zz), (r, r*.6, r*.6), nu=8, nv=6), 'moss', None, 1.1)
    return B, None

def mesh_over(B, rad, z0, z1, n, rows, c=(0, 0), level=3, name='net'):
    """Diamond netting pulled over the front of a round shape: rad(z) is how far out it lies."""
    P = lambda i, j: (lambda a, z: V(c[0] + cos(a)*rad(z), c[1] + sin(a)*rad(z)*.86, z))(pi*(1 + i/n), z0 + (z1 - z0)*j/rows)
    for i in range(n + 1):
        for j in range(rows):
            for e in (-1, 1):
                if 0 <= i + e <= n and (i + j) % 2 == 0: B.add(name, tube([P(i, j), P(i + e, j + 1)], [.0135]*2, 4), 'moss', level, 1.5)

def captive(p, chibi=False):
    """One of the ferry folk, sat down against a stake under somebody else's net."""
    B = body(); B.add('sand', ellipsoid(V(0, -.06, 0), (.54, .40, .05), nu=18, nv=6), 'sand'); B.add('stake', tube([V(.20, .20, 0), V(.23, .20, 1.72)], [.060, .046], 8), 'umber', None, 1.2); B.add('top', ellipsoid(V(.23, .20, 1.73), (.055, .055, .035), nu=8, nv=6), 'umber', 3, 1.3)
    B.add('skirt', lathe([(.40, .03), (.385, .16), (.30, .42), (.215, .66)], V(0, 0, 0), seg=20), 'amber', None, 1.1); [B.add(f'fold{i%2}', tube([V(cos(a)*.39, sin(a)*.38, .04), V(cos(a)*.30, sin(a)*.29, .40), V(cos(a)*.21, sin(a)*.2, .64)], [.034, .028, .014], 6), 'amber', 1, 1.1) for i, a in enumerate(np.linspace(pi*1.12, pi*1.88, 5))]
    for s in (-1, 1): B.add('knee', limb(V(s*.10, -.12, .40), V(s*.16, -.38, .34), .10, .092, 10), 'amber', None, 1.1); B.add('shin', limb(V(s*.16, -.39, .32), V(s*.15, -.40, .08), .070, .062, 10), 'cloth', None, 1.1); B.add('boot', ellipsoid(V(s*.15, -.46, .05), (.072, .115, .055), nu=10, nv=8), 'leather', None, 1.2)
    B.add('torso', ellipsoid(V(0, .0, .76), (.225, .18, .25), rot('x', 8), nu=16, nv=12), 'amber', None, 1.1); B.add('scarf', lathe([(.14, 0), (.175, .045), (.12, .10)], V(0, -.03, .94), rot('x', 14), 14), 'scarf', 3, 1.3)
    for s in (-1, 1): B.add('arm', limb(V(s*.21, .0, .86), V(s*.24, -.18, .62), .072, .064, 10), 'amber', None, 1.2); B.add('fore', limb(V(s*.24, -.18, .62), V(s*.05, -.32, .60), .062, .05, 10), 'amber', 3, 1.2); B.add('hand', ellipsoid(V(s*.045, -.345, .60), (.055,)*3, nu=8, nv=6), 'skin', None, 1.4)
    [B.add('bind', lathe([(.066, -.02), (.076, 0), (.066, .02)], V(s*.10, -.31, .60), rot('y', 90), 8), 'linen', 4, 1.5) for s in (-1, 1)]
    h = V(0, -.10, 1.20); B.add('head', ellipsoid(h, (.225, .20, .205), nu=18, nv=14), 'skin', None, 1.2); B.add('hair', ellipsoid(h + V(0, .07, .03), (.245, .17, .21), nu=14, nv=10), 'hair', None, 1.0)
    for s in (-1, 1): B.add('eye', ellipsoid(h + V(s*.088, -.186, .035), (.030, .016, .050), nu=8, nv=6), 'ink', 0, 2.4); B.add('lock', ellipsoid(h + V(s*.185, -.10, .05), (.055, .07, .13), nu=8, nv=6), 'hair', None, 1.2)
    B.add('mouth', ellipsoid(h + V(0, -.196, -.075), (.034, .012, .020), nu=8, nv=6), 'skin', 0, 2); Q = rot('x', -26); B.add('brim', lathe([(.001, .05), (.28, .0), (.315, .03), (.20, .10)], h + V(0, .10, .15), Q, 18), 'amber', None, 1.3); B.add('hat', ellipsoid(h + V(0, .13, .22), (.205, .185, .14), Q, nu=14, nv=10), 'amber', None, 1.2); B.add('band', lathe([(.208, 0), (.216, .025), (.204, .05)], h + V(0, .115, .185), Q, 16), 'leather', 2, 1.4)
    B[3:] = [q._replace(verts=q.verts*V(1.10, .92, 1.0) + V(0, .10, 0)) for q in B[3:]]
    r = lambda z: float(np.interp(z, [0, .25, .5, .8, 1.0, 1.2, 1.42], [.60, .54, .48, .37, .27, .24, .14])); mesh_over(B, r, .03, .94, 6, 4, (0, -.02), 4)
    for a, k in ((pi*1.0, .0), (pi*1.13, .02), (pi*1.87, .02), (pi*2.0, .0)): B.add('net', tube([V(cos(a)*r(.94), -.02 + sin(a)*r(.94)*.86, .94), V(cos(a)*.36, -.06 + sin(a)*.16, 1.20), V(cos(a)*.26, .06, 1.42), V(.02, .10, 1.52)], [.0135]*4, 4), 'moss', 4, 1.5)
    for i, a in enumerate(np.linspace(pi*1.06, pi*1.94, 6)): B.add('fl', ellipsoid(V(cos(a)*.62, -.02 + sin(a)*.54, .05), (.058, .052, .056), nu=10, nv=8), ('coat', 'linen', 'scarf')[i % 3], None, 1.4)
    B.add('haul', tube(curve([V(.0, .08, 1.50), V(.10, .12, 1.60), V(.22, .16, 1.52)], 8), [.024]*8, 6), 'linen', 3, 1.4); [B.add('turn', lathe([(.062, -.02), (.074, 0), (.062, .02)], V(.226, .20, z), seg=10), 'linen', 3, 1.4) for z in (1.44, 1.50, 1.56)]
    for x, y in ((-.40, -.34), (.42, -.28)): B.add('weed', tube([V(x, y, .30), V(x + .03, y - .06, .14), V(x - .02, y - .08, .0)], [.022, .032, .012], 6), 'kelp', None, 1.2)
    return B, None

def captive_off(p, chibi=False):
    """The same net with nobody in it."""
    B = body(); rng = random.Random(21); B.add('sand', ellipsoid(V(0, -.06, 0), (.54, .40, .05), nu=18, nv=6), 'sand'); B.add('stake', tube([V(.20, .20, 0), V(.23, .20, 1.72)], [.060, .046], 8), 'umber', None, 1.2); B.add('top', ellipsoid(V(.23, .20, 1.73), (.055, .055, .035), nu=8, nv=6), 'umber', 3, 1.3)
    r = lambda z: float(np.interp(z, [0, .12, .22, .30], [.52, .46, .32, .10])); B.add('heap', lathe([(.48, .02), (.42, .10), (.28, .18), (.08, .23), (.001, .24)], V(-.04, -.10, 0), seg=20), 'kelp', 1, .8)
    for i in range(13): a = -.52 + i*.08; [B.add('net', tube([V(-.04 + a + e*.05*j - .1*e, -.10 - .40*(1 - (a/.56)**2)**.5*(1 - j/4)*.95, .05 + .23*(1 - (a/.56)**2)*j/4 + .015*rng.random()) for j in range(5)], [.0135]*5, 4), 'moss', 4, 1.5) for e in (-1, 1)]
    for i, (x, y, z) in enumerate(((-.46, -.30, .06), (-.20, -.50, .06), (.14, -.52, .06), (.42, -.30, .06), (-.10, -.24, .28))): B.add('fl', ellipsoid(V(x, y, z), (.058, .052, .056), nu=10, nv=8), ('coat', 'linen', 'scarf')[i % 3], None, 1.4)
    B.add('cut', tube(curve([V(.226, .14, 1.52), V(.12, .02, 1.44), V(.10, -.02, 1.16)], 9), [.024]*8 + [.034], 6), 'linen', 3, 1.4); [B.add('turn', lathe([(.062, -.02), (.074, 0), (.062, .02)], V(.226, .20, z), seg=10), 'linen', 3, 1.4) for z in (1.44, 1.50, 1.56)]; return B, None

def ladder(p, chibi=False):
    """Rope and rungs, down from somewhere with a moon in it."""
    B = body(); x = lambda s, z: s*.25 + .03*sin(z*2.6)
    for s in (-1, 1): B.add(f'rope{s}', tube([V(x(s, z), .10, z) for z in np.linspace(.06, 2.70, 18)], [.030]*18, 6), 'linen', None, 1.4)
    for i, z in enumerate(np.arange(.22, 2.6, .30)): B.add(f'rung{i%2}', tube([V(x(-1, z) - .07, .06, z + .012*(i % 2)), V(x(1, z) + .07, .06, z - .012*(i % 3))], [.036]*2, 7), 'umber', None, 1.3); [B.add('knot', ellipsoid(V(x(s, z), .05, z), (.042, .036, .045), nu=8, nv=6), 'linen', 4, 1.5) for s in (-1, 1)]
    c_ = V(.06, -.14, .04); B.add('coil', tube([c_ + V(cos(t)*(.20 - t*.003), sin(t)*.15, t*.005 - .03) for t in np.linspace(0, 5*pi, 36)], [.026]*36, 6), 'linen', None, 1.2); [B.add('peb', boulder((a, b, .03), (.07, .06, .05), 50 + int(a*20)), 'umbra') for a, b in ((-.42, -.10), (.44, -.16))]; return B, None

FIGURES = {f.__name__: f for f in (captive, captive_off, ladder, house, house_dark, bellhouse, well, hearth, wreck, boat, netpole, rock, waxtree, waxtree2, press, hive, cocoon, stalagmite, winch, mirror, shelf, table, candelabra, greatlamp, beacon, statue)}
