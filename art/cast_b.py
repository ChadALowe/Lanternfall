"""Set B: the monsters of chapters 5 to 8. Same conventions as figures.py: figures face +X, camera at -Y,
one builder per figure, FIGURES at the bottom. Pose attributes that are not in person() are listed per builder."""
import random
import numpy as np
from math import sin, cos, pi, radians, degrees, atan2, hypot
from geo import *
from figures import Body, Part, person, LOOKS, HEAD, lantern, locks

lerp = lambda a, b, t: a + (b - a)*t
def prof(P, t):
    """Value of a (key, value) table at t, smoothed between keys."""
    if t <= P[0][0]: return P[0][1]
    for (a, x), (b, y) in zip(P, P[1:]):
        if t <= b: f = (t - a)/(b - a); return x + (y - x)*f*f*(3 - 2*f)
    return P[-1][1]
def paint(B, name, fn, nu, nv, cls, weight=1.0, wrap=False):
    """Surface fn(u,v) whose cells are sorted into (ramp, level) by cls(u,v). None leaves a hole."""
    vs, fs = sheet(fn, nu, nv, wrap=wrap); groups = {}
    for n, f in enumerate(fs):
        c = cls((n % nu + .5)/nu, (n//nu + .5)/nv)
        if c: groups.setdefault(c, []).append(f)
    for (ramp, lvl), f in groups.items(): B.add(name, (vs, f), ramp, lvl, weight)
def bough(B, name, pts, r0, r1, ramp='umber', n=9, weight=1.2, lvl=None):
    c = curve(pts, n); B.add(name, tube(c, [lerp(r0, r1, i/(n-1)) for i in range(n)], 8), ramp, lvl, weight); return c
def ring(c, r, w, R=np.eye(3), n=17, seg=6):
    return tube([c + R @ V(cos(t)*r, sin(t)*r, 0) for t in np.linspace(0, 2*pi, n)], [w]*n, seg)
def crescent(B, c, a0, a1, r0, r1, ramp='gloom', y=-.1, sq=1.0):
    """Swing trail like figures.smear, but any size and squash; a1 is the leading edge."""
    for i, (lvl, inner, back) in enumerate([(0, 0, 0), (1, .22, .12), (2, .42, .26), (3, .6, .42), (4, .76, .6)]):
        s = a0 + (a1 - a0)*back
        def f(u, v):
            a = radians(s + (a1 - s)*u); w = sin(pi*min(u*.5 + .02, 1))**.7; lo = r1 - (r1 - r0)*(1 - inner)*w
            r = lo + (r1*(1 - .02*i) - lo)*v; return c + V(cos(a)*r, y - .02*i, sin(a)*r*sq)
        B.add('fx', sheet(f, 26, 3), ramp, lvl)
def getter(p): return lambda k, d=0.0: p.get(k, d)

# ---------------------------------------------------------------- the orchard
def seal(B, c, r):
    """A lump of grafting wax, with one run."""
    B.add('seal', ellipsoid(c, (r, r, r*.82), nu=12, nv=8), 'linen', None, 1.3)
    B.add('seal', tube([c + V(.2*r, -r*.8, 0), c + V(.2*r, -r*.95, -r), c + V(.2*r, -r*.8, -r*2.0)], [r*.34, r*.40, r*.26], 8), 'linen', None, 1.3)
def hook(B, h, a, k, turn=1, y=-.10):
    """Pruning hook: a steel crescent that turns back on itself. a = the way it leaves the hand."""
    q, d, P = np.array(h, float), a, []; n = 15
    for i in range(n): P.append(q); q = q + V(cos(radians(d)), y, sin(radians(d)))*.056*k; d -= turn*(1 + i*1.75)
    wd = [.020, .024, .040, .058, .066, .068, .066, .062, .056, .049, .041, .032, .022, .012, .002]
    B.add('tang', tube([h - (P[1] - h)*1.6, P[2]], [.030*k]*2, 8), 'leather', 2, 1.5)
    B.add('hook', tube(P[1:], [(w*k, .010*k) for w in wd[1:]], 8), 'steel', 2, 1.6)
    ins = [unit(np.cross(unit(P[min(i+1, n-1)] - P[i-1]), V(0, 1, 0)))*turn for i in range(1, n)]
    B.add('hookedge', tube([p_ + s*w*.62*k for p_, s, w in list(zip(P[1:], ins, wd[1:]))[2:]], [(w*.36*k, .015*k) for w in wd[3:]], 6), 'steel', 4, 1.7)

def wood(B, name, pts, r0, r1, n=12, seed=0, weight=1.2, tw=2.2):
    """A knotted branch: kinked, lumpy, with pale bark peeling off it. Returns its centre line."""
    c = curve(pts, n)
    def f(u, v):
        x = v*(n - 1); i = min(int(x), n - 2); d = unit(c[min(i+2, n-1)] - c[max(i-1, 0)]); s = unit(np.cross(d, V(0, 1, 0)) + V(1e-4, 0, 0)); o = np.cross(d, s)
        a = 2*pi*u; r = lerp(r0, r1, v)*(1 + .16*sin(v*17 + seed) + .10*sin(a*3 + v*6 + seed)); return lerp(c[i], c[i+1], x - i) + (s*cos(a) + o*sin(a))*r
    def bark(u, v): a = 2*pi*u + v*tw; return ('ash', None) if sin(a*2 + 1.5*sin(v*8 + seed)) + .7*sin(v*15 + a + seed*2) > .95 else ('umber', None)
    paint(B, name, f, 18, n*3, bark, weight, wrap=True); return c
def twig(B, name, a, d1, d2, k, r=.024):
    B.add(name, tube(curve([a, a + V(*d1)*k, a + V(*d2)*k], 6), [r*k*x for x in (1, .9, .75, .6, .42, .15)], 7), 'umber', None, 1.35)

def grafter(p, chibi=False):
    """A scarecrow that took root. hr/hl = hands from the chest, wr/wl = hook angles, open = smile."""
    if chibi and p.get('yaw', 0) > 1: m = lambda v: (v[0], -v[1], v[2]); p = {**p, 'hr': m(p['hl']), 'hl': m(p['hr']), 'wr': p['wl'], 'wl': p['wr']}      # facing left on the map, swap arms so the hooks stay apart
    B = Body(); g = getter(p); k = .70 if chibi else 1.02; hk = 1.42 if chibi else 1.12; ph, sw = g('phase'), g('sway')
    hip = V(g('x'), 0, (.84 + g('z'))*k); C = rot('z', g('yaw', -34)) @ rot('y', g('lean', 10)); at = lambda x, y, z: hip + C @ (V(x, y, z)*k)
    spine = curve([V(0, 0, -.12), V(-.09, .03, .20), V(-.06, -.03, .52), V(.03, 0, .84)], 12)
    R = [(0, .120), (.20, .088), (.42, .100), (.70, .165), (.88, .170), (1, .10)]
    def trunk(u, v):
        a = 2*pi*u; i = min(int(v*11), 10); c = lerp(spine[i], spine[i+1], v*11 - i); r = prof(R, v)
        r *= 1 + .13*sin(a*4 + v*6) + .06*sin(a*9 - v*7); return at(c[0] + cos(a)*r*.9, c[1] + sin(a)*r*1.12, c[2])
    def bark(u, v): a = 2*pi*u + v*2.2; n = sin(a*3 + 1.3*sin(v*9)) + .55*sin(v*13 + a*2); return ('ash', None) if n > .72 else ('umber', None)
    paint(B, 'trunk', trunk, 48, 34, bark, wrap=True)
    hc_ = at(.015, -.050, .30); N = C @ rot('z', -38)      # the hollow, weeping wax
    B.add('knot', ellipsoid(hc_, (.045*k, .068*k, .095*k), N, nu=12, nv=10), 'umber', 3, 1.2); B.add('hollow_', ellipsoid(hc_ + N @ V(.022, 0, 0)*k, (.040*k, .044*k, .066*k), N, nu=12, nv=10), 'ink', 0, 1.8)
    B.add('weep', tube([hc_ + N @ (V(.055, y, z)*k) for y, z in ((.01, -.035), (.012, -.13), (.016, -.25))], [.018*k, .024*k, .016*k], 8), 'linen', 3, 1.5)
    # roots for legs
    for s, n in ((-1, 'fr'), (1, 'fl')):
        f = p.get(n, (-.24, 0, 0) if s < 0 else (.28, 0, 0)); h = at(-.01, s*.05, -.06); an = V(g('x') + f[0]*k, s*.15*k, (.10 + f[2])*k)
        c = wood(B, n, [h, lerp(h, an, .33) + V(.11 if s > 0 else .02, s*.05, .05)*k, lerp(h, an, .62) + V(-.07, s*.02, .02)*k, an], .058*k, .034*k, 12, s); seal(B, c[6], .052*k)
        for dx, dy, l in ((.27, -.05, 1), (.15, -.15, .9), (-.21, -.08, .9), (-.08, -.15, 1), (.12, .13, .8)): B.add(n, tube(curve([an + V(0, 0, .05)*k, an + V(dx*.40, dy*.5, .0)*k, an + V(dx*.75, dy*.8, -.055)*k, an + V(dx, dy, -.085)*k], 7), [x*k for x in (.036, .034, .030, .026, .020, .013, .003)], 7), 'umber', None, 1.2)
        twig(B, n, c[4], (-.09, 0, .03), (-.15, 0, .12), k)
    # the stake it was nailed to, pulled up with it, and what is left of its coat
    st = at(-.03, 0, -.02); B.add('stake', tube([st, st + V(-.05 - sw*.1, 0, -.34)*k, st + V(-.06 - sw*.12, 0, -.50)*k], [.034*k, .034*k, .006*k], 8), 'leather', 3, 1.3)
    B.add('stake', tube([at(-.17, -.44, .84), at(-.17, .44, .72)], [.026*k]*2, 8), 'leather', 2, 1.3)
    def rag(u, v):
        a = 2*pi*u; t = .5 + .5*abs(sin(a*3.5 + .6)); w = .06 + .20*v**.6; return at(.01 + cos(a)*w*.92 - sw*.10*v, sin(a)*w*1.10, .86 - .06*v - .36*v*v*t)
    B.add('rag', sheet(rag, 56, 8, wrap=True), 'moss')
    for x, y, d1, d2 in ((-.10, -.10, (-.06, 0, .16), (-.02, 0, .32)), (-.12, .06, (-.10, 0, .12), (-.20, 0, .30)), (-.16, -.02, (-.12, 0, .04), (-.28, 0, .10))): twig(B, 'crown', at(x, y, .78), d1, d2, k, .032)
    twig(B, 'crown', at(-.22, .06, .88), (-.02, 0, .08), (.05, 0, .16), k, .020)
    for i in range(9):      # straw at the collar
        a = -2.6 + i*.50; B.add('straw', tube([at(.06 + cos(a)*.05, sin(a)*.05, .86), at(.06 + cos(a)*.17, sin(a)*.17, .89 + .03*(i % 2)), at(.06 + cos(a)*.24, sin(a)*.24, .78 + .06*(i % 3))], [.014*k, .018*k, .004*k], 6), 'straw', None, 1.2)
    # arms: grafted branches with the elbows carried high
    ch = at(.0, 0, .60)
    for s, n, d in ((-1, 'hr', (.56, -.26, -.34)), (1, 'hl', (.66, .10, -.04))):
        sh = at(-.05, s*.20, .74); h = ch + V(*p.get(n, d))*k; el, hd = ik(sh, h, .52*k, .60*k, V(-.75, -.5, .80) if s < 0 else V(-.25, .95, .35)); m = 'arm' + n
        w = unit(np.cross(hd - el, V(0, 1, 0)))*k; a = wood(B, m, [sh, lerp(sh, el, .4) + V(-.05, 0, .035)*k, lerp(sh, el, .75) + V(.03, 0, -.02)*k, el], .052*k, .038*k, 9, 2 + s)
        b = wood(B, m, [el, lerp(el, hd, .35) + w*.055, lerp(el, hd, .7) - w*.035, hd], .038*k, .028*k, 9, 4 + s)
        twig(B, m, el, (-.06, 0, .10), (-.02, 0, .24), k, .026); twig(B, m, el, (-.10, 0, .02), (-.19, 0, .08), k, .022); twig(B, m, a[4], (-.09, 0, .05), (-.17, 0, .13), k, .020)
        q_ = b[5]; B.add(m, tube(curve([q_, q_ - w*.09 + (hd - el)*.05, q_ - w*.11 + (hd - el)*.25], 5), [.020*k, .017*k, .014*k, .010*k, .003*k], 6), 'umber', None, 1.3)
        seal(B, sh, .066*k); seal(B, el, .058*k); seal(B, hd, .048*k); hook(B, hd, g('wr' if s < 0 else 'wl', 14 if s < 0 else 40), k*(1.08 if chibi else 1.06), g('tr' if s < 0 else 'tl', 1), y=0)
    # sack head
    H = rot('z', g('hyaw', -62)) @ rot('y', g('hp', -2)) @ rot('x', g('tilt', -15)); hd = at(*p.get('head', (.24, 0, .98))) + V(0, 0, .03*hk)*k; h = k*hk; q = lambda x, y, z: hd + H @ (V(x, y, z)*h)
    wood(B, 'neck', [at(.02, 0, .76), at(.10, 0, .88), hd], .050*k, .040*k, 7)
    SK = [(0, .050), (.10, .070), (.20, .115), (.42, .176), (.62, .184), (.80, .152), (.93, .085), (1, .035)]
    def sk(a, v, o=0): r = prof(SK, v)*(1 + .035*sin(a*5 + 2)*(1 - v)) + o; return q(cos(a)*r, sin(a)*r*.96, -.23 + .44*v)
    B.add('sack', sheet(lambda u, v: sk(2*pi*u, v), 28, 18, wrap=True), 'sand')
    B.add('tuft', tube(curve([q(-.01, 0, .18), q(-.03, -.045, .27), q(-.07, -.14, .285), q(-.09, -.225, .18)], 7), [.040*h, .050*h, .052*h, .046*h, .036*h, .022*h, .006*h], 8), 'sand')
    B.add('rope', ring(q(0, 0, -.185), .080*h, .020*h, H), 'leather', 3, 1.4)
    B.add('seam', tube([sk(-1.25, v, .003) for v in np.linspace(.12, .98, 9)], [.007*h]*9, 6), 'sand', 1, 1.1)
    o = g('open'); w0 = 1.12; sm = lambda t, dz=0: sk(t, .32 + .20*(t/w0)**2*(1 - .3*o) + dz, .010)      # the smile
    B.add('smile', tube([sm(t) for t in np.linspace(-w0, w0, 19)], [((.013 + .034*o*cos(t*1.3))*h, .012*h) for t in np.linspace(-w0, w0, 19)], 8, up=H @ V(1, 0, 0)), 'ink', 0, 2.4)
    for t in (np.linspace(-.92, .92, 5) if not chibi else (-.80, -.27, .27, .80)): B.add('stitch', tube([sm(t - .03, .080), sm(t + .03, -.075)], [.0105*h]*2, 6), 'ink', 0, 2.4)
    B.add('eyehole', ellipsoid(sk(.36, .63), (.026*h, .040*h, .046*h), H, nu=10, nv=8), 'ink', 0, 2.2); B.add('spark', ellipsoid(sk(.36, .62, .024), (.012*h, .017*h, .017*h), H, nu=8, nv=6), 'gloom', 4 if g('hurt') else 3, 3)
    bl = sk(-.74, .72, .02); F = H @ rot('z', -40) @ rot('y', -14)      # one white blossom where the other eye should be
    for i in range(5): t = 2*pi*i/5 + .3; B.add('petal', ellipsoid(bl + F @ (V(.012, cos(t)*.056, sin(t)*.056)*h), (.014*h, .031*h, .031*h), F, nu=10, nv=8), 'white', 3 if i % 2 else 2, 2.0)
    B.add('pistil', ellipsoid(bl + F @ V(.03, 0, 0)*h, (.016*h, .020*h, .020*h), F, nu=8, nv=6), 'amber', 3, 2.6)
    if 'snip' in p:
        a, r0, r1 = p['snip']; crescent(B, ch + V(.10, 0, .02), 96, a, r0, r1); crescent(B, ch + V(.10, 0, -.02), -84, -a, r0, r1)
    return B, None

def twin(p, chibi=False, aye=True):
    """Aye nods and smiles, Nay leans away and frowns. bend = how far the spine curls, wr = where the bell mouth points, two = both hands on the handle."""
    B = Body(); g = getter(p); k = .655 if chibi else 1.0; hk = 1.36 if chibi else 1.0; ph, sw = g('phase'), g('sway'); S = 1 if aye else -1
    cloth, metal = ('bone', 'brass') if aye else ('plum', 'steel'); cap, msk = ('brass', 'bone') if aye else ('plum', 'steel'); Rz = rot('z', g('yaw', -36)); X0 = V(g('x'), 0, 0); top = 1.72 + g('z'); flat = .45 if chibi and abs(g('yaw', -36)) < 1 else 1; bend, lean = g('bend', 1)*S*1.3*flat, radians(g('lean'))
    def axis(n): return Rz @ V((bend*(-.13*sin(pi*n) + .20*n**3) + sin(lean)*n*n*1.3 - sw*.24*(1 - n)**2)*k, 0, 0) + X0 + V(0, 0, top*n*k)
    RB = [(0, .275), (.10, .215), (.35, .140), (.62, .112), (.80, .135), (.92, .140), (1, .055)]
    def robe(u, v):
        a = 2*pi*u; n = 1 - v; r = prof(RB, n)*(1 + .10*(1 - n)*sin(a*8 + ph*.5)); z = .05*(1 - n)**6*abs(sin(a*4)); return axis(n) + Rz @ V(cos(a)*r*k, sin(a)*r*1.12*k, z*k)
    def cut(u, v):
        a = min(u, 1 - u)
        if v > .965: return (metal, None)
        if v > .945: return (cloth, 0)
        if a < .040: return (cloth, 1)
        return (cloth, None)
    paint(B, 'robe', robe, 72, 60, cut, wrap=True)
    for i in range(9 if not chibi else 6):      # bells for buttons, all the way down
        n = .84 - i*(.088 if not chibi else .125); B.add('button', ellipsoid(axis(n) + Rz @ V((prof(RB, n) + .012)*k, 0, 0), (.024*k, .024*k, .027*k), nu=8, nv=6), metal, 3, 1.7)
    # neck: too long, and only just holding
    t0 = axis(.97); hd = t0 + Rz @ (V(*p.get('head', (.40*flat, 0, .27) if aye else (-.22*flat, 0, .40 if flat == 1 else .34)))*k); H = rot('z', g('hyaw', -46)) @ rot('y', g('hp', 26 if aye else -20)) @ rot('x', g('tilt')); h = k*hk; q = lambda x, y, z: hd + H @ (V(x, y, z)*h)
    B.add('neck', tube(curve([t0 - V(0, 0, .04)*k, lerp(t0, hd, .4) + V(0, 0, .05*S)*k, hd], 8), [.040*k]*8, 10), 'umbra', None, 1.2)
    B.add('collar', ring(axis(.975), .075*k, .022*k), metal, None, 1.3)
    # bell-shaped hood
    BL = [(-.29, .285), (-.265, .300), (-.21, .262), (-.10, .226), (.04, .204), (.16, .184), (.25, .145), (.31, .085), (.335, .0)]
    def hood(u, v): a = 2*pi*u; z = lerp(-.29, .335, v); r = prof(BL, z); return q(cos(a)*r, sin(a)*r, z)
    def bands(u, v): t = metal if not aye else 'bone'; return (t, None) if v < .085 or .73 < v < .79 else (cap, 1) if .085 <= v < .11 or .79 <= v < .81 else (cap, None)
    paint(B, 'hood', hood, 40, 48, bands, wrap=True); B.add('inhood', lathe([(.28*h, -.285*h), (.20*h, -.12*h), (.001, -.05*h)], hd, H, 24), 'ink', 0)
    B.add('crownring', tube([q(0, cos(t)*.042, .372 + sin(t)*.046) for t in np.linspace(0, 2*pi, 11)], [.015*h]*11, 6), metal, None, 1.5)
    # the mask: a flat metal face with the expression sawn out of it
    MW, z0, z1 = .98, -.30, .165
    def face(u, v): a = (u - .5)*2*MW; z = lerp(z0, z1, v); r = prof(BL, max(z, -.21))*.93 + .050; return q(cos(a)*r, sin(a)*r, z)
    def expr(u, v):
        x, y = (u - .5)*2, (v - .5)*2; e = 1 if aye else -1; X = abs(x)
        if X**2.4 + abs(y)**2.8 > .92 or X > .62 + .38*(y + 1)/1.1: return None
        w = .80 if aye else .66; m = -.42 + (.62 if aye else -.46)*((x/w)**2 - .40)      # from ear to ear
        if X < w and abs(y - m) < (.15 + g('open')*.16)*(1 - (x/w)**4)**.5 + .02: return ('ink', 0)
        dx = (X - .38)/.24; b = .30 + e*.22*(1 - dx*dx) - e*.10 + (0 if aye else -.12*dx)
        if abs(dx) < 1 and abs(y - b) < .14*(1 - dx*dx)**.5 + .02: return ('gloom', 3) if g('hurt') and abs(dx) < .4 else ('ink', 0)
        if X < .10 and -.12 < y < .30: return (msk, 2 if x > .02 else 4)
        return (msk, 2 if X > .80 - .1*y or y > .86 else 3)
    paint(B, 'mask', face, 56, 56, expr, 1.5)
    # arms and the hand bell
    ch = axis(.70); a = radians(g('wr', 14 if aye else 100)); W = unit(V(cos(a), g('wy', -.10), sin(a))); gr = ch + V(*p.get('hr', (.44, -.16, .00) if aye else (.36, -.20, -.18)))*k
    off = gr - W*.20*k + V(0, .05, 0)*k if g('two', 0 if aye else 1) else ch + V(*p.get('hl', (.30, .12, -.30)))*k
    for s, hh, n in ((-1, gr, 'armR'), (1, off, 'armL')):
        sh = axis(.86) + Rz @ V(0, s*.12, 0)*k; el, hn = ik(sh, hh, .40*k, .42*k, V(-.5, s*.7, -.6)); d = unit(hn - el)
        B.add(n, limb(sh, el, .056*k, .044*k), cloth); B.add(n + 's', tube([el - d*.02*k, el + d*.12*k, lerp(el, hn, .84)], [.044*k, .056*k, .100*k], 12), cloth); B.add(n + 't', tube([lerp(el, hn, .80), lerp(el, hn, .87)], [.098*k, .106*k], 12), metal, None, 1.2)
        B.add(n + 'h', limb(lerp(el, hn, .8), hn, .024*k, .030*k), 'ash', 2, 1.4)
        for j in range(3): B.add(n + 'f', tube(curve([hn, hn + d*.06*k + V(0, -.02 + .02*j, .03 - .03*j)*k, hn + d*(.13 if s > 0 else .07)*k + V(0, -.03 + .03*j, .02 - .05*j)*k], 5), [.014*k]*5, 6), 'ash', 3, 1.5)
    U = unit(np.cross(V(0, 1, 0), W)); Rb = np.stack([U, np.cross(W, U), W], 1); hl = .12 if aye else .30; bk = k*(1.14 if chibi else 1.0)
    B.add('handle', tube([gr - W*(.10 if aye else .30)*bk, gr + W*hl*bk], [.026*bk, .024*bk], 8), 'leather', 2, 1.6); B.add('knob', ellipsoid(gr - W*(.11 if aye else .31)*bk, (.036*bk,)*3, nu=10, nv=8), metal, 3, 1.5)
    m = gr + W*hl*bk; B.add('bell', lathe([(.02*bk, -.01*bk), (.075*bk, .01*bk), (.105*bk, .06*bk), (.120*bk, .16*bk), (.142*bk, .27*bk), (.188*bk, .355*bk), (.200*bk, .385*bk), (.180*bk, .390*bk)], m, Rb, 22), metal, None, 1.1)
    B.add('bellband', lathe([(.124*bk, .165*bk), (.136*bk, .185*bk), (.130*bk, .205*bk)], m, Rb, 22), metal, 1, 1.3); B.add('bellin', lathe([(.180*bk, .384*bk), (.05*bk, .20*bk)], m, Rb, 22), 'ink', 0); B.add('clap', ellipsoid(m + W*.385*bk + V(0, 0, -.03 - .03*sw)*bk, (.045*bk,)*3, nu=10, nv=8), metal, 1, 1.6)
    for i in range(int(g('ringing'))):      # what a toll looks like
        r = (.26 + .13*i)*bk; c = m + W*(.42 + .10*i)*bk; B.add('fx', tube([c + U*sin(t)*r + W*(cos(t) - 1)*r*.55 + V(0, -.12, 0) for t in np.linspace(-1.25, 1.25, 13)], [(.004 + .022*cos(t*1.2))*bk for t in np.linspace(-1.25, 1.25, 13)], 8), 'gloom', 3 - i % 3, 1.5)
    if 'smear' in p: a0, a1, r0, r1 = p['smear']; crescent(B, ch, a0, a1, r0, r1)
    return B, None

# ---------------------------------------------------------------- the mine
WING = [(-90, .40), (-74, .62), (-56, .82), (-38, .86), (-22, .80), (-9, .70), (4, .80), (18, .98), (30, 1.12), (42, 1.16), (54, 1.00), (66, .78), (78, .58), (90, .44)]
def wingface(mouth, hurt=False):
    """Moth dust that adds up to a face: a = distance from the body, b = height. Both wings share it."""
    def cls(a, b):
        r, th = hypot(a, b), degrees(atan2(b, max(a, 1e-6))); e = prof(WING, th)*(1 + .022*sin(radians(th)*21))
        if r > e: return None
        if r > e*.955: return ('umbra', 1)
        f = (a/.62)**2 + ((b + .04)/(.70 if b > 0 else .74))**2      # the face
        if f > 1.0:
            if r > e*.86 and sin(radians(th)*15) > .15: return ('bone', 2)
            if f < 1.13: return ('umbra', 1)
            return ('umbra', 3 if sin(r*30 + a*5) > .55 else 2)
        x = (a - .295)/.150; y = (b - .135 + .05*x)/.105      # hollow eyes
        if x*x + y*y < 1: return ('ink', 0)
        if x*x*.50 + (y - .10)**2*.42 < 1: return ('bone', 1)
        if abs(b - (.345 - .16*(a - .28)**2*4)) < .020 and .10 < a < .50: return ('bone', 1)      # brow
        mw, mh = .175 + .02*mouth, .030 + .150*mouth; my = -.440 - .06*mouth
        if (a/mw)**2 + ((b - my)/mh)**2 < 1: return ('ink', 0)
        if (a/(mw + .05))**2 + ((b - my + .035)/(mh + .045))**2 < 1: return ('bone', 1 if b < my else 2)
        if a < .075 and -.23 < b < -.16: return ('bone', 0 if .02 < a < .055 else 1)      # nostrils
        if .045 < a < .085 and -.20 < b < .20: return ('bone', 2)
        if f > .80 or (a > .34 and b < -.10 and a*.9 - b > .62 + .10*sin(b*9)): return ('bone', 2)      # cheeks
        return ('bone', 4 if (b > .36 and a < .26) or (abs(a - .30) < .10 and -.16 < b < -.05) else 3)
    return cls

def gloamoth(p, chibi=False):
    """flap = degrees the wings are folded back (0 spread flat), veil = 1 brings them round in front of the body, mouth = 0..1, dust = 0..1."""
    B = Body(); g = getter(p); k = .68 if chibi else .94; hk = 1.18 if chibi else 1.0; ph, sw = g('phase'), g('sway'); Rz = rot('z', g('yaw', -40)); C = Rz @ rot('y', g('lean', 10)*(.1 if chibi and abs(g('yaw', -40)) < 1 else 1))
    c = V(g('x'), 0, (1.12 + g('z'))*k); at = lambda x, y, z: c + C @ (V(x, y, z)*k); veil = g('veil')
    cls = wingface(g('mouth'), g('hurt')); A0, A1, B0, B1 = 0, 1.20, -.95, 1.00
    for s in (-1, 1):
        f0 = radians(g('flap', 34)*.72 + 24 if chibi and abs(g('yaw', -40)) > 1 else g('flap', 34))
        def fn(u, v):
            a, b = lerp(A0, A1, u), lerp(B0, B1, v); f = f0*(1 + .25*a) ; r = a
            return at(lerp(-.09, .24, veil) - r*sin(f) + .05*sin(a*3.2)*(1 - veil) - .05*b*b, s*(r*cos(f) + .004), b + .06*a*sin(f)*1.2)
        paint(B, 'wing', fn, 62, 88, lambda u, v: cls(lerp(A0, A1, u), lerp(B0, B1, v)), 1.0)
    # the person underneath: ruff, narrow chest, a long banded tail
    tail = curve([V(0, 0, .10), V(-.02, 0, -.16), V(.03, 0, -.42), V(.14 + sw*.1, 0, -.62)], 14); tr = [.105, .112, .110, .102, .096, .094, .092, .088, .082, .074, .062, .048, .030, .004]
    def belly(u, v): x = v*13; i = min(int(x), 12); q = lerp(tail[i], tail[i+1], x - i); r = lerp(tr[i], tr[i+1], x - i)*(1 + .10*abs(sin(v*pi*7))); a = 2*pi*u; return at(q[0] + cos(a)*r, q[1] + sin(a)*r, q[2] + .12*r*cos(a))
    paint(B, 'tail', belly, 24, 56, lambda u, v: ('bone', 2) if (v*7 + .18) % 1 < .30 else ('umbra', None), wrap=True)
    B.add('chest', ellipsoid(at(.01, 0, .20), (.125*k, .125*k, .170*k), C), 'umbra')
    rn = random.Random(5)
    for i in range(18): a = 2*pi*i/18; l = .15 + .05*rn.random(); B.add('ruff', tube([at(.03 + cos(a)*.06, sin(a)*.07, .39), at(.03 + cos(a)*l, sin(a)*l*1.05, .37 + .02*(i % 2)), at(.03 + cos(a)*l*1.35, sin(a)*l*1.4, .27 - .03*(i % 2))], [.040*k, .050*k, .006*k], 6), 'bone', None, 1.1)
    H = rot('z', g('hyaw', -48)) @ rot('y', g('hp', 6)); hd = at(.07, 0, .50 if not chibi else .60) + V(0, 0, .03*hk)*k; h = k*hk; q = lambda x, y, z: hd + H @ (V(x, y, z)*h)
    B.add('head', ellipsoid(hd, (.110*h, .115*h, .120*h), H), 'umbra'); B.add('crest', ellipsoid(q(-.015, 0, .075), (.085*h, .080*h, .070*h), H), 'bone')
    for s in (-1, 1):
        B.add('eye', ellipsoid(q(.060, s*.075, .0), (.060*h, .056*h, .072*h), H, nu=14, nv=10), 'ink', 0, 1.8); B.add('glint', ellipsoid(q(.108, s*.080, .030), (.016*h, .018*h, .018*h), H, nu=8, nv=6), 'gloom', 4 if g('hurt') else 3, 3)
        ant = curve([q(.03, s*.035, .10), q(.02, s*.10, .24), q(-.06, s*.21, .36), q(-.19, s*.27, .38), q(-.28 - .10*sw, s*.28, .31)], 14); w = [.010, .016, .026, .038, .048, .056, .060, .062, .060, .054, .046, .034, .020, .006]
        B.add('antenna', tube(ant, [(x*h, .012*h) for x in w], 8, up=C @ V(.3, 1, 0)), 'bone', 2, 1.4); B.add('rib', tube([x + V(0, -.02, 0) for x in ant], [.011*h]*14, 6), 'umbra', 1, 1.5)
        for j in range(2, 13, 2): d = unit(ant[j+1] - ant[j-1]); n = unit(np.cross(d, V(0, 1, 0))); B.add('rib', tube([ant[j] - n*w[j]*h*1.25 + V(0, -.02, 0), ant[j] + V(0, -.02, 0), ant[j] + n*w[j]*h*1.25 + V(0, -.02, 0)], [.006*h, .008*h, .006*h], 6), 'umbra', 1, 1.2)
    B.add('snout', tube(curve([q(.10, 0, -.05), q(.145, 0, -.10), q(.13, 0, -.16), q(.09, 0, -.15)], 6), [.014*h]*6, 6), 'umbra', 1, 1.4)
    # six thin legs with nothing to stand on
    for s in (-1, 1):
        if veil > .5: break
        for j, (z0, kx, kz, fx, fz) in enumerate(((.26, .20, .12, *p.get('claw', (.34, .30))), (.12, .20, -.10, .19 + sw*.05, -.52), (.02, .10, -.24, -.02 - sw*.08, -.86))):
            if chibi and j == 0: continue
            y = s*(.09 + (.05 if not chibi else .11)*j); a = at(.05, s*.08, z0); kn = at(kx, y*1.7, kz); ft = at(fx + .02*sin(ph + j*2 + s), y*1.3, fz); m = lerp(kn, ft, .62) + C @ V(.03, 0, 0)*k
            B.add(f'leg{j}', tube(curve([a, kn, m, ft], 9), [x*k for x in (.024, .023, .024, .022, .019, .017, .015, .012, .005)], 7), 'umbra', 1 if s > 0 else 2, 1.5)
    du = g('dust')
    if du:
        for i in range(int(26*du)): a = rn.uniform(-1.2, 1.2); r = (.35 + .95*rn.random())*(.55 + .6*g('spread', .5)); o = c + V(.12 + cos(a)*r, -.35 + rn.uniform(-.1, .1), sin(a)*r*.80); z_ = rn.choice((.014, .018, .024)); B.add('dust', ellipsoid(o, (z_,)*3, nu=6, nv=4), 'dawn' if i % 5 == 0 else 'mist' if i % 3 else 'gloom', 4 if i % 2 else 3, 1.6)
    return B, None

def patient(p, chibi=False):
    """out = how far the tongue has unrolled (0..1), tl = its length, ta = the angle it leaves the mask at."""
    B = Body(); g = getter(p); k = .69 if chibi else 1.0; hk = 1.44 if chibi else 1.28; ph, sw = g('phase'), g('sway'); Rz = rot('z', g('yaw', -34)); lean = radians(g('lean', 4)); X0 = V(g('x'), 0, 0)
    def at(x, y, z): n = z/1.8; return X0 + Rz @ (V(x + sin(lean)*n*n*1.8 - sw*.10*(1 - n), y, 0)*k) + V(0, 0, (z + g('z')*min(1, n*2))*k)
    # cocoon: hangs clear of the ground
    CO = [(0, .006), (.06, .045), (.16, .105), (.32, .185), (.50, .235), (.66, .225), (.80, .175), (.90, .130), (1, .070)]
    def silk(u, v): a = 2*pi*u; r = prof(CO, v)*(1 + .035*sin(v*46 + a*2) + .03*sin(a*5 + v*9)); return at(cos(a)*r + .05*sin(v*3), sin(a)*r*1.08, lerp(.30, 1.82, v))
    def wrap_(u, v): t = (v*11 + u*2*(1 if v > .5 else -1) + .25*sin(u*12.6)) % 1; return ('bone', 1) if t < .13 else ('bone', None)
    paint(B, 'silk', silk, 44, 90, wrap_, wrap=True)
    for i, (a, z, l) in enumerate(((-1.0, .55, .30), (-1.9, .48, .22), (-.3, .62, .24), (-2.5, .8, .26))): r = .20; B.add('thread', tube(curve([at(cos(a)*r, sin(a)*r, z), at(cos(a)*r*1.15 - sw*.1, sin(a)*r*1.2, z - l*.5), at(cos(a)*r*.9 - sw*.2, sin(a)*r*1.1, z - l)], 6), [.010*k, .010*k, .009*k, .008*k, .007*k, .003*k], 6), 'bone', 3, 1.3)
    # folded wings: a cloak that ends in four points, and it is standing on them
    st = g('stilt')
    T = [(-.40, .20, .56, .30, 0), (-.40, -.24, .60, .32, 0), (.20, .36, .46, .34, 1), (.10, -.38, .50, .36, 1)]
    for i, (tx, ty, bow, wd, fore) in enumerate(T):
        s = 1 if ty > 0 else -1; o_ = p.get(f't{i+1}', (0, 0)); tx += st*(.12 if tx > 0 else -.12) + o_[0]; root = V(-.08 if fore else -.12, s*.12, 1.74 if fore else 1.66); tip = V(tx, ty, o_[1])
        side = V(.55, s*.80, 0) if fore else V(-.35, s*.94, 0); outw = V(-.15 if not fore else .10, s*.30, 0)
        def wing(u, v, off=0.0):
            c = lerp(root, tip, v) + outw*sin(pi*min(v*1.05, 1))**1.2*bow; w = wd*(sin(pi*min(v*.92 + .10, 1))**.75)*(1 - v**3*.75)*(1 - .25*v) + .012
            q = c + side*(u - .5)*w + V(.02*sin(u*9 + v*6), 0, 0); return at(q[0], q[1], max(q[2], 0) + .0)
        def scale(u, v):
            x = (u - .5)*2; e = hypot(x/.55, (v - .36)/.085)
            if abs(x) > .86 or v > .985: return ('umbra', 1)
            if e < .42: return ('ink', 0)
            if e < .75: return ('bone', 3)
            if e < 1: return ('umbra', 0)
            if .56 < v < .60 + .02*sin(u*20) or .68 < v < .70 + .02*sin(u*20): return ('bone', 2)
            return ('umbra', 1) if abs((x*2.2) % 1 - .5) > .43 else ('umbra', None)
        paint(B, f'wing{i}', wing, 26, 74, scale, 1.05)
    B.add('mantle', ring(at(-.01, 0, 1.70), .155*k, .062*k, Rz, 21, 8), 'bone')
    for i in range(14): a = 2*pi*i/14; B.add('mantle', tube([at(cos(a)*.12, sin(a)*.13, 1.74), at(cos(a)*.22, sin(a)*.23, 1.69), at(cos(a)*.27, sin(a)*.28, 1.56 - .03*(i % 2))], [.05*k, .055*k, .006*k], 6), 'bone', None, 1.05)
    # porcelain hands folded over the silk, one pair above the other
    N = Rz @ rot('z', 0 if chibi else -34)
    for j, (z0, r) in enumerate(((1.36, .235), (1.10, .265))):
        c0 = at(0, 0, z0) + N @ V(r + g('reach')*.10, 0, 0)*k
        for s in (-1, 1):
            w = c0 + N @ V(-.035, s*.125, -.075)*k; B.add('slit', ellipsoid(w + N @ V(-.014, s*.022, -.01)*k, (.030*k, .046*k, .050*k), N, nu=10, nv=8), 'umbra', 1, 1.5); up_ = 1 if j == 0 else -.25
            B.add(f'hand{j}{s}', tube([w, c0 + N @ V(.0, s*.060, -.040)*k, c0 + N @ V(.022, s*.032, .035*up_ - .01*j)*k, c0 + N @ V(.022, (.016 if j == 0 else -.03)*s, (.145 if j == 0 else -.030))*k], [x*k for x in (.022, .026, .030, .012)], 8), 'white', 3 if s < 0 else 1, 2.0)
    # porcelain mask in a hood of silk
    H = rot('z', g('hyaw', -46)) @ rot('y', g('hp', 6)); hd = at(.05, 0, 1.92) + V(0, 0, .05*(hk - 1))*k; h = k*hk; q = lambda x, y, z: hd + H @ (V(x, y, z)*h)
    B.add('cowl', ellipsoid(q(-.03, 0, .02), (.165*h, .165*h, .215*h), H), 'bone', None)
    B.add('nape', tube([at(-.01, 0, 1.70), hd], [.11*k, .12*h], 14), 'bone', 1)
    def mask(u, v): x, y = (u - .5)*2, (v - .5)*2; return q(.085 + .125*(max(0, 1 - x*x*.80 - y*y*.42))**.5, x*.150, y*.215 - .012)
    def calm(u, v):
        x, y = (u - .5)*2, (v - .5)*2; X = abs(x); wd = 1 - max(0, -y)**2.2*.45
        if (x/wd)**2 + y*y > .97: return None
        dx = (X - .43)/.29 if not chibi else (X - .50)/.27
        if abs(dx) < 1 and abs(y - (.02 + .10*dx*dx)) < (.085 if chibi else .055): return ('ink', 0)      # closed lids
        if abs(dx) < .9 and .02 < y - .10*dx*dx < .19: return ('white', 2)
        if abs(dx) < 1.05 and abs(y - (.36 - .07*dx*dx)) < .028: return ('white', 1)
        if hypot(x, (y - .62)*1.0) < .13: return ('plum', 3)      # the mark on the brow
        if x > .02 and x < .13 and -.30 < y < .05: return ('white', 1)
        if (x/.20)**2 + ((y + .52)/.085)**2 < 1: return ('ink', 0)
        if X > .62 and y < 0: return ('white', 1)
        return ('white', 2 if (x/.92)**2 + y*y > .80 else 3)
    paint(B, 'mask', mask, 52, 60, calm, 1.6); B.add('maskrim', tube([q(.078, cos(t)*.150*(1 - max(0, -sin(t))**2.2*.40), sin(t)*.217 - .012) for t in np.linspace(0, 2*pi, 25)], [.018*h]*25, 6), 'bone', 1, 1.1)
    for s in (-1, 1):      # feelers, combed back like a crown
        ant = curve([q(.05, s*.05, .16), q(.02, s*.15, .27), q(-.11, s*.26, .34), q(-.26 - .06*sw, s*.32, .27)], 11); w = [.012, .022, .036, .048, .056, .058, .056, .048, .036, .022, .005]
        B.add('antenna', tube(ant, [(x*h, .012*h) for x in w], 8, up=Rz @ V(.3, 1, 0)), 'umbra', 2, 1.3); B.add('rib', tube([x + V(0, -.02, 0) for x in ant], [.012*h]*11, 6), 'bone', 3, 1.5)
        for j in range(2, 10, 2): d = unit(ant[j+1] - ant[j-1]); n = unit(np.cross(d, V(0, 1, 0))); B.add('rib', tube([ant[j] - n*w[j]*h*1.3 + V(0, -.02, 0), ant[j] + n*w[j]*h*1.3 + V(0, -.02, 0)], [.007*h]*2, 6), 'bone', 3, 1.2)
    # the tongue. It unrolls from the mask outwards, like a party blower
    L = g('tl', 2.35)*k; out = g('out'); d = (.098 if not chibi else .160)*k; base = .26*k; s0 = base + out*(L - base); n = 130; P = [q(.185, 0, -.120)]; a = radians(g('ta', -62)); ds = L/n; sag = radians(g('sag', 0)); R = []
    for i in range(n):
        s = i*ds
        if s < s0: a += (sag + radians(38)*cos(s/k*4.2 + ph)*g('whip'))*ds/k
        else: rem = max(L - s, 0); a += ds/max((rem*d/pi)**.5, .026*k)
        P.append(P[-1] + V(cos(a), -.03 if s < base else 0, sin(a))*ds)
    if chibi and not g('yaw'): m0 = P[0]; Rt = rot('z', -62); P = [m0 + Rt @ (x - m0) for x in P]      # turn the coil so it reads from the front
    r_ = [lerp(.036, .017, (i/n)**.8)*k*(1.15 if chibi else 1) for i in range(n + 1)]
    B.add('tongue', tube([x + V(0, -.12*min(1, i/8), 0)*k for i, x in enumerate(P)], r_, 8), 'plum', None, 1.7); B.add('tonguelit', tube([x + V(0, -.12*min(1, i/8) - r_[i]/k*.9, r_[i]/k*.45)*k for i, x in enumerate(P)], [x*.42 for x in r_], 6), 'plum', 4, 1.25 if not chibi else .6)
    if out > .6: B.add('barb', ellipsoid(P[-1] + V(0, -.13, 0)*k, (.034*k,)*3, nu=8, nv=6), 'gloom', 4, 2)
    return B, None

# ---------------------------------------------------------------- the house of keepers
def head_knell(B, q, H, hs, chibi, g, K):
    """Vesk: a cracked bell for a helm, with one slit cut in it."""
    s_ = 1.14 if not chibi else .98; m_ = 'rust'; P = [(-.215, .192), (-.195, .204), (-.150, .176), (-.05, .160), (.06, .150), (.13, .132), (.185, .090), (.215, .040), (.225, 0)]
    def bell(u, v): a = 2*pi*u; z = lerp(-.215, .225, v); r = prof(P, z); return q(cos(a)*r*s_, sin(a)*r*s_, z*s_ + .01)
    def cls(u, v):
        a = (2*pi*u + pi) % (2*pi) - pi; z = lerp(-.215, .225, v); t = (z + .215)/.30; c = -.40 + .20*(abs((t*2.3) % 1 - .5)*4 - 1) - .10*t
        if t < 1.02 and abs(a - c) < .150*(1 - t*.62): return ('gloom', 2) if abs(a - c) < .060*(1 - t) else ('ink', 0)
        if abs(a - .04) < .66 and abs(z - .012) < (.026 if not chibi else .034): return ('gloom', (4 if abs(a + .02) < .16 else 3) if not g('hurt') else 4) if abs(a - .04) < .56 and abs(z - .012) < (.013 if not chibi else .022) else ('ink', 0)
        if z < -.150 or .098 < z < .128: return ('brass', None)
        if -.150 < z < -.138 or .086 < z < .098: return (m_, 1)
        return (m_, None)
    paint(B, 'helm', bell, 64, 48, cls, 1.5, wrap=True); B.add('inhelm', lathe([(.17*hs*s_, -.205*hs*s_), (.10*hs, -.10*hs)], q(0, 0, .01), H, 22), 'ink', 0)
    B.add('canon', tube([q(0, cos(t)*.034, (.245 + sin(t)*.036)*s_) for t in np.linspace(0, 2*pi, 11)], [.014*hs]*11, 6), 'brass', None, 1.5)
HEAD['knell'] = head_knell
VESK = dict(wide=1.44, tall=1.15, skin='tan', legs='steel', body='steel', skirt='shroud', hem='brass', drop=.64, sleeve='steel', cuff='steel', glove='leather', pauldron='steel', head='knell', two=1, cloak='shroud', cloakhem='brass')
def spot(B, name): return next(q.verts.mean(0) for q in B if q.name == name)
def vesk(p, chibi=False):
    """Person rig; the sword hangs off the right hand along wr."""
    p = dict(p); p.setdefault('hyaw', -60); g = getter(p); B, glow = person(p, VESK, chibi); k = .74 if chibi else 1.0; h = spot(B, 'armRhand'); a = radians(g('wr', 60)); W = unit(V(cos(a), g('wy', -.15), sin(a))); E = unit(V(-sin(a), 0, cos(a)))
    Rz = rot('z', g('yaw', -38)); hip = V(g('x'), 0, .87*(.60 if chibi else 1)*1.15 + g('z')*(.6 if chibi else 1)); C = rot('z', g('yaw', -38) + g('twist')) @ rot('y', g('lean', 6)); ts, gi = (.72*1.15, 1.12*1.44) if chibi else (1.15, 1.44); at = lambda x, y, z: hip + C @ V(x*gi, y*gi, z*ts)
    B.add('gorget', tube([at(0, 0, .44), at(0, 0, .52), at(.01, 0, .58)], [.150*gi, .118*gi, .125*gi], 18), 'steel', None, 1.1); B.add('gorgetrim', ring(at(.01, 0, .585), .126*gi, .014*k, C), 'brass', None, 1.2)
    B.add('keel', tube([at(.142, 0, .08), at(.150, 0, .24), at(.140, 0, .40)], [.016*k]*3, 6), 'steel', 4, 1.2)
    for i in range(3): B.add('medal', ellipsoid(at(.126, -.075 - .030*i, .32), (.017*k, .017*k, .022*k), nu=8, nv=6), 'brass', 4, 1.6); B.add('ribbon', ellipsoid(at(.130, -.075 - .030*i, .355), (.012*k, .014*k, .014*k), nu=8, nv=6), 'coat', 3, 1.6)
    for s in (-1, 1):      # two more plates under each pauldron
        sh = at(0, s*.165, .42) + V(0, 0, .035)
        for j in (1, 2): B.add(f'lame{j}', ellipsoid(sh + C @ V(0, s*.030*j, -.050*j)*k, ((.112 - .010*j)*gi, (.098 - .006*j)*gi, .062*gi), C, cut=(-.3, .7)), 'steel')
    m = h + W*.30*k; L = 1.06*k      # the greatsword
    B.add('grip', tube([h - W*.07*k, m], [.024*k]*2, 8), 'leather', 3, 1.6); B.add('pommel', ellipsoid(h - W*.10*k, (.045*k,)*3, nu=10, nv=8), 'brass', None, 1.6)
    B.add('guard', tube([m - E*.21*k + W*.045*k, m - E*.10*k, m, m + E*.10*k, m + E*.21*k + W*.045*k], [(.020*k, .02*k), (.026*k, .02*k), (.034*k, .024*k), (.026*k, .02*k), (.020*k, .02*k)], 8), 'brass', None, 1.7)
    ts_ = np.linspace(0, 1, 12); w = [.070*k*min(1, (1.015 - t)*6)*(1 - .22*t) for t in ts_]; pt = lambda t: m + W*(.03*k + L*t)
    B.add('blade', tube([pt(t) for t in ts_], [(x, .010) for x in w], 8), 'steel', 3, 1.6); B.add('shade', tube([pt(t) - E*x*.52 + V(0, -.012, 0) for t, x in zip(ts_, w)], [(x*.44, .004) for x in w], 6), 'steel', 2, 1.35); B.add('fuller', tube([pt(t) + V(0, -.018, 0) for t in np.linspace(0, .72, 6)], [(.010*k, .004)]*6, 6), 'steel', 1, 1.2)
    if g('glint'): c = pt(g('glint')); B.add('fx', tube([c - E*.13*k + V(0, -.05, 0), c + V(0, -.05, 0), c + E*.13*k + V(0, -.05, 0)], [.002, .020*k, .002], 6), 'gust', 4, 2); B.add('fx', tube([c - W*.13*k + V(0, -.05, 0), c + V(0, -.05, 0), c + W*.13*k + V(0, -.05, 0)], [.002, .020*k, .002], 6), 'gust', 4, 2)
    if 'cut' in p: a0, a1, r0, r1 = p['cut']; crescent(B, at(.05, 0, .34), a0, a1, r0, r1, sq=.80)
    return B, None

# ---------------------------------------------------------------- the last keeper
def head_marl(B, q, H, hs, chibi, g, K):
    """Marl: grey hair tied back, heavy lids, lines from three winters without sleep."""
    lock = locks(B, H, q, hs, g('sway'), 'ash')
    B.add('hair', ellipsoid(q(-.022, 0, .038), (.138*hs, .127*hs, .138*hs), H @ rot('y', -36), cut=(-.10, 1)), 'ash'); B.add('hair', ellipsoid(q(-.055, 0, .0), (.098*hs, .113*hs, .112*hs), H), 'ash')
    for y in (-.085, -.045, .005, .05, .09): lock((.088, y, .112), (.02, y*1.12, .176 - (1.6 if chibi else .4)*y*y*4), (-.11, y*.8, .10), .029 if not chibi else .034)
    lock((.055, -.07, .130), (.078, -.120, .050), (.040, -.128, -.075), .022); lock((.075, .05, .135), (.128, .088, .07), (.098, .116, -.035), .017)      # strands that got away
    B.add('tie', ellipsoid(q(-.150, 0, .015), (.028*hs, .032*hs, .032*hs), H, nu=8, nv=6), 'coat', 3)
    lock((-.14, 0, .015), (-.200, 0, -.04), (-.205, 0, -.22), .042); lock((-.14, .02, .015), (-.185, .035, -.06), (-.165, .04, -.27), .032)
    for s in (-1, 1):
        B.add('lid', ellipsoid(q(.115, s*.052, .024), (.018*hs, .026*hs, .013*hs), H, nu=8, nv=6), 'skin', 2, 2.0)
HEAD['marl'] = head_marl
MARL = dict(tall=1.06, wide=1.0, legs='cloth', body='robe', skirt='robe', hem='coat', drop=.74, cape='ash', trim='shroud', sleeve='robe', cuff='coat', scarf='scarf', head='marl', brow='ash', weapon='sabre', off='lantern')
def marl(p, chibi=False):
    """Wren's own rig and poses in an older coat. Everything that burns, burns black."""
    p = dict(p); p.setdefault('hyaw', -56)
    B, glow = person(p, MARL, chibi); out = Body()
    hi, lo = (f(z for q in B if q.name in ('skirt', 'hemline') for z in q.verts[:, 2]) for f in (max, min))
    dark = {'lantern_glass': 3, 'lantern_mid': 1, 'lantern_core': 0}
    for q in B:
        if q.name in dark: q = q._replace(ramp='blackfire', level=dark[q.name])
        elif q.name == 'lining': q = q._replace(ramp='coat', level=1)
        elif q.name == 'fx': q = q._replace(ramp='blackfire', level={4: 0, 3: 1, 2: 4, 1: 3, 0: 2}[q.level] if p.get('lit') else q.level)
        if q.name in ('skirt', 'lining', 'hemline') and lo < .03: v = q.verts.copy(); v[:, 2] = .03 + (v[:, 2] - lo)*(hi - .03)/(hi - lo); q = q._replace(verts=v)      # a long coat gathers on the floor, it does not sink
        out.append(q)
    return out, None

# ---------------------------------------------------------------- the Hollow Lamp
def links(B, a, b, k, r=.020):
    """A chain, link by link."""
    n = max(2, int(np.linalg.norm(b - a)/(.062*k))); d = (b - a)/n
    for i in range(n): B.add(f'link{i%2}', ellipsoid(a + d*(i + .5), ((.026 if i % 2 else .014)*k, .02*k, .036*k), nu=8, nv=6), 'steel', 2 if i % 2 else 1, 1.4)
def hollow(p, chibi=False):
    """open = how far the roof lifts like an upper jaw, lid = eye 0 shut .. 1 staring, look = pupil (x,y), breath = black light, f1-f4 = feet (front far, front near, back far, back near)."""
    B = Body(); g = getter(p); k = .715 if chibi else 1.0; ph, sw = g('phase'), g('sway'); yaw = g('yaw', -34); C = rot('z', yaw) @ rot('y', g('lean', 6) - (17 if chibi else 0)); c = V(g('x', -.10), 0, (1.36 + g('z'))*k); at = lambda x, y, z: c + C @ (V(x, y, z)*k)
    op = g('open'); hinge = V(-.52, 0, .42); Rj = rot('y', -30*op); up = lambda x, y, z: at(*(hinge + Rj @ (V(x, y, z) - hinge)))
    def iron(ribs, seed, trims=()):
        def cls(u, v):
            a = 2*pi*u; n = sin(a*3 + seed + 2*sin(v*7 + seed)) + .6*sin(a*7 - v*11 + seed*2)
            for lo, hi, r in trims:
                if lo <= v < hi: return r
            if ribs and (u*ribs) % 1 < .085: return ('umbra', 1)
            return ('rust', None) if n > .95 else ('umbra', None)
        return cls
    def turned(P, f, seg=56, nv=40): L = np.linspace(0, len(P) - 1, nv + 1); return lambda u, v: (lambda x, i: f(*(lambda r, z: (cos(2*pi*u)*r, sin(2*pi*u)*r, z))(lerp(P[i][0], P[i+1][0], x - i), lerp(P[i][1], P[i+1][1], x - i))))(v*(len(P) - 1), min(int(v*(len(P) - 1)), len(P) - 2))
    base = [(.001, -.92), (.05, -.86), (.075, -.78), (.05, -.72), (.24, -.66), (.46, -.58), (.60, -.54), (.62, -.47), (.55, -.43), (.46, -.42)]
    paint(B, 'base', turned(base, at), 64, 46, iron(0, 1.0, ((0, .36, ('brass', 1)), (.67, .79, ('brass', None)))), 1.0, wrap=True)
    roof = [(.50, .41), (.70, .355), (.735, .385), (.70, .43), (.54, .52), (.40, .62), (.31, .74), (.255, .79), (.27, .83), (.165, .835), (.165, .905), (.27, .915), (.235, .97), (.10, 1.03), (.001, 1.045)]
    paint(B, 'roof', turned(roof, up), 80, 70, iron(8, 2.2, ((.09, .23, ('brass', None)), (.50, .60, ('brass', None)), (.77, .82, ('brass', 1)))), 1.0, wrap=True)
    B.add('under', lathe([(.66*k, .372*k), (.30*k, .40*k), (.001, .42*k)], at(*(hinge - Rj @ hinge)), C @ Rj, 30), 'ink', 0)
    for t in np.linspace(0, 2*pi, 9)[:-1]: B.add('vent', ellipsoid(up(cos(t)*.165, sin(t)*.165, .87), (.022*k, .030*k, .026*k), C @ Rj @ rot('z', degrees(t)), nu=8, nv=6), 'blackfire', 2, 1.5)
    B.add('handle', tube([up(0, cos(t)*.10, 1.115 + sin(t)*.095) for t in np.linspace(0, 2*pi, 15)], [.024*k]*15, 8), 'umbra', None, 1.4)
    # the dark inside, deeper than the lamp is wide, with something like stars in it
    rn = random.Random(8); stars = [(rn.random(), rn.random()*.9 + .05, rn.choice((2, 3, 4))) for _ in range(38)]
    def dark(u, v): a = 2*pi*u; return at(cos(a)*(.47 + .03*sin(pi*v)), sin(a)*(.47 + .03*sin(pi*v)), lerp(-.44, .42, v))
    paint(B, 'dark', dark, 90, 40, lambda u, v: next((('void', l) for a, b, l in stars if abs(u - a) < .006 and abs(v - b) < .016), ('ink', 0)), wrap=True)
    if op > .02: B.add('dark', tube([at(0, 0, .38), up(0, 0, .42)], [.45*k, .46*k], 24), 'ink', 0)
    # the eye
    H = rot('z', g('hyaw', -50)) @ rot('y', g('hp', -16 if chibi else 2)); ek = 1.25 if chibi else 1.0; lid = g('lid', .55); lx, ly = p.get('look', (0, 0)); ec = c + V(0, 0, g('ez', .0))*k; EW, EH = .40, .34
    def ball(u, v): x, y = (u - .5)*2*EW*ek, (v - .5)*2*EH*ek; return ec + H @ (V(max(.02, .60**2 - x*x*1.1 - y*y*.5)**.5 - .03, x, y)*k)
    def eye(u, v):
        x, y = (u - .5)*2*EW, (v - .5)*2*EH; f = max(0, 1 - (x/.36)**2); T_, B_ = (.03 + .25*lid)*f**.75, -(.10 + .13*lid)*f**.75
        if abs(x) > .36: return None
        if y > T_ or y < B_:
            if 0 < y - T_ < .040 or 0 < B_ - y < .030: return ('blackfire', 2)
            if .075 < y - T_ < .105 and abs(x) < .27: return ('blackfire', 1)      # the crease of a heavy lid
            return None
        dx, dy = x - lx*.12, y + .005 - ly*.08; d = hypot(dx, dy)
        if hypot(dx + .055, dy - .055 + (.04 if lid < .6 else 0)) < .024: return ('gust', 4)
        if d < g('pupil', .072): return ('blackfire', 0)
        if d < .165: return ('blackfire', 1) if d > .142 else ('blackfire', 3 if (atan2(dy, dx)*3.2) % 1 < .5 or d > .11 else 2)
        return ('blackfire', 3) if T_ - y < .035 or abs(x) > .29 else ('blackfire', 4)
    paint(B, 'eye', ball, 84, 72, eye, 1.7)
    # cage: bars still standing at the back, snapped and splayed at the front
    B.add('sill', ring(at(0, 0, -.42), .54*k, .030*k, C, 31), 'brass', None, 1.1); B.add('lintel', tube([up(cos(t)*.56, sin(t)*.56, .385) for t in np.linspace(0, 2*pi, 31)], [.028*k]*31, 6), 'brass', 1, 1.1)
    for d in (96, 138, 180, -138, -96): t = radians(d); f = lambda r, z: at(cos(t)*r, sin(t)*r, z); B.add('bar', tube(curve([f(.53, -.42), f(.60, -.15), f(.62, .12), f(.55, .40)], 9), [.030*k]*9, 8), 'umbra', None, 1.3)
    for d, r, z in ((60, .82, -.02), (24, .78, -.24), (-26, .80, -.22), (-62, .84, -.06)): t = radians(d); f = lambda r, z: at(cos(t)*r, sin(t)*r, z); B.add('bar', tube(curve([f(.53, -.42), f(.60, -.36), f(.70, (z - .36)/2 - .02), f(r, z)], 8), [x*k for x in (.030, .030, .030, .029, .027, .024, .018, .006)], 8), 'umbra', None, 1.3)
    for d, r, z in ((66, .84, .10), (-68, .86, .12)): t = radians(d); f = lambda r, z: up(cos(t)*r, sin(t)*r, z); B.add('bar', tube(curve([f(.55, .40), f(.62, .32), f(.72, .22), f(r, z)], 8), [x*k for x in (.030, .030, .030, .029, .027, .024, .018, .006)], 8), 'umbra', None, 1.3)
    # glass, broken outwards: an upper and a lower row of teeth
    def tooth(f, d, z0, h, w, out, lean_):
        t = radians(d); n = V(cos(t), sin(t), 0); s = V(-sin(t), cos(t), 0); o = n*.545 + V(0, 0, z0); tip = o + n*out + s*lean_ + V(0, 0, h); kn = o + n*out*.35 + V(0, 0, h*.45) + s*w*.85
        vs = [o - s*w, o + s*w, kn, tip, o + n*out*.40 + V(0, 0, h*.55) - s*w*.55]; i = n*-.022
        B.add('tooth', (np.array([f(*v) for v in vs] + [f(*(v + i)) for v in vs]), [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5), (0, 5, 6, 1), (1, 6, 7, 2), (2, 7, 8, 3), (3, 8, 9, 4), (4, 9, 5, 0)]), 'mist', 3, 1.5)
        e_ = n*.014; B.add('shine', (np.array([f(*(v + e_)) for v in (vs[0]*.7 + vs[1]*.3, vs[4], vs[3])] + [f(*(v + e_)) for v in (vs[0]*.35 + vs[1]*.65,)]), [(0, 3, 2, 1)]), 'mist', 4, 1.2); B.add('tint', (np.array([f(*(v + e_*.6)) for v in (vs[1], vs[2], vs[3], vs[1]*.55 + vs[0]*.45)]), [(0, 1, 2, 3)]), 'mist', 2, 1.2)
    tn = random.Random(21); st = 21 if not chibi else 30; a0 = g('hyaw', -50) - yaw
    for i, d in enumerate(range(-112, 113, st)):
        far = min(1, abs(d - a0)/75); h = lerp(.17, .44, far**1.5) + tn.uniform(-.03, .05); tooth(at, d, -.42, h, .080 if not chibi else .110, .15 + .08*tn.random(), tn.uniform(-.04, .04)); d2 = d + st/2; far = min(1, abs(d2 - a0)/75); tooth(up, d2, .385, -(lerp(.13, .36, far**1.5) + tn.uniform(-.02, .06)), .078 if not chibi else .108, .13 + .07*tn.random(), tn.uniform(-.04, .04))
    # legs: lamp irons bent the wrong way
    side = abs(yaw) > 1
    F = ((1.30, .34), (.98, -.44), (-.88, .40), (-1.34, -.30)) if not chibi else ((.88, .30), (.80, -.42), (-.80, .34), (-.88, -.40)) if side else ((.40, .92), (.40, -.92), (-.42, .88), (-.42, -.88))
    for i, (fx, fy) in enumerate(F):
        o = p.get(f'f{i+1}', (0, 0, 0)); ft = V(c[0]*.35 + (fx + o[0])*k, (fy + o[1])*k, (.02 + o[2])*k); t = atan2(fy, fx); hp_ = c + V(cos(t)*.44, sin(t)*.40, -.56)*k; dr = unit(V(fx, fy, 0))
        kn = lerp(hp_, ft, .52) + dr*.17*k + V(0, 0, (.90 - .14*(i % 2)) + g('knee'))*k*(1 if not chibi else .60); mid = lerp(kn, ft, .50) + dr*.12*k
        B.add(f'leg{i}', tube(curve([hp_, lerp(hp_, kn, .5) + V(0, 0, .10)*k, kn], 8), [lerp(.070, .058, j/7)*k for j in range(8)], 10), 'umbra', None, 1.2)
        B.add(f'leg{i}', tube(curve([kn, mid, lerp(mid, ft, .55) + dr*.02*k, ft], 12), [x*k for x in (.060, .062, .060, .056, .054, .052, .050, .046, .042, .034, .022, .005)], 10), 'umbra', None, 1.25)
        B.add(f'knee{i}', ellipsoid(kn, (.092*k, .080*k, .092*k), nu=12, nv=8), 'brass', None, 1.4); B.add(f'spur{i}', tube([kn, kn + dr*.10*k + V(0, 0, .16)*k], [.040*k, .004], 8), 'umbra', None, 1.4)
        a_ = lerp(kn, ft, .80) + dr*.045*k
        for s in (-1, 1): B.add(f'leg{i}', tube(curve([a_, a_ + dr*s*.10*k + V(0, 0, -.03)*k, a_ + dr*s*.15*k + V(0, 0, -.16)*k], 5), [.030*k, .030*k, .025*k, .017*k, .004], 7), 'umbra', None, 1.25)
        for f_ in (.28, .62): r = lerp(kn, ft, f_) + dr*.10*k*(1 - abs(f_ - .45)); B.add(f'band{i}', ellipsoid(r, (.066*k, .062*k, .030*k), nu=10, nv=6), 'rust', None, 1.3)
    # chains, and the lamps it has already put out
    HG = ((118, .70, .26, .80), (-104, .71, .40, .92), (-150, .70, .18, .74), (170, .70, .50, .70), (-74, .70, .16, .66)) if not chibi else ((100, .70, .20, 1.05), (-100, .70, .26, 1.05))
    for i, (d, r, l, s_) in enumerate(HG): t = radians(d); a = up(cos(t)*r, sin(t)*r, .36); sx = (sw*.55 + .05*sin(ph + i*1.7)); b = a + V(-sx*l, 0, -l)*k; links(B, a, b, k); lantern(B, b, degrees(sx)*.8, k*s_, f'dead{i}', lit=False)
    for i, (d, r, l, s_) in enumerate(((-60, .50, .22, .80), (30, .48, .12, .66), (-150, .50, .30, .72)) if not chibi else ((-80, .46, .10, .80),)): t = radians(d); a = at(cos(t)*r, sin(t)*r, -.56); sx = (sw*.4 + .05*sin(ph + 2 + i*1.9)); b = a + V(-sx*l, 0, -l)*k; links(B, a, b, k); lantern(B, b, degrees(sx)*.8, k*s_, f'low{i}', lit=False)
    b_ = g('breath')
    if b_:      # black light: a hole in the air with a burning edge
        M = c + H @ (V(.50, 0, g('bz', -.24))*k); L = g('reach', 1.3)*b_; an = radians(g('ba', -4)); D, N = V(cos(an), 0, sin(an)), V(-sin(an), 0, cos(an)); w1 = g('bw', .50)
        for j, (lvl, w, l) in enumerate(((2, 1, 1), (3, .90, .95), (4, .80, .90), (2, .68, .85), (1, .58, .81), (0, .50, .77))):
            def plume(u, v):      # a throat, then tongues
                y = (v - .5)*2; tn_ = .80 + .20*abs(cos(pi*(y*1.75 + .18*sin(ph))))**.7 - .10*y*y; x = u*tn_*l; hw = (.10 + (w1 - .10)*u**.62*(1 - .22*max(0, u - .6)/.4))*w + .035*sin(u*11 - ph*2)*u
                return M + D*L*x + N*y*hw + N*.05*sin(u*6 - ph)*u + V(0, -.62 - .02*j, 0)
            B.add('fx', sheet(plume, 40, 44), 'blackfire', lvl)
    if g('motes'):
        mn = random.Random(int(g('motes')*10)); M = c + H @ (V(.55, 0, 0)*k)
        for i in range(16): a = mn.uniform(-1.3, 1.3); r = mn.uniform(.25, 1.0)*g('mr', 1); B.add('mote', ellipsoid(M + V(cos(a)*r, -.5, sin(a)*r*.9), (mn.choice((.016, .022, .030)),)*3, nu=6, nv=4), 'blackfire', mn.choice((3, 4, 2)), 1.5)
    return B, None

FIGURES = {'grafter': grafter, 'aye': lambda p, chibi=False: twin(p, chibi, True), 'nay': lambda p, chibi=False: twin(p, chibi, False), 'gloamoth': gloamoth, 'patient': patient, 'vesk': vesk, 'marl': marl, 'hollow': hollow}
