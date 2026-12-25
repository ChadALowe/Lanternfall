"""Original Lanternfall figures. Each returns a list of Part(name, verts, faces, ramp, level, key).
level None = lit by the scene; 0-4 = fixed palette step. Figures face +X; camera sits at -Y."""
from collections import namedtuple
import numpy as np
from math import sin, cos, pi, radians
from geo import *

Part = namedtuple('Part', 'name verts faces ramp level weight')
class Body(list):
    def add(self, name, mesh, ramp, level=None, weight=1.0):
        self.append(Part(name, np.array(mesh[0]), mesh[1], ramp, level, weight))

def lantern(B, hand, sway, k=1.0, name='lantern', lit=True):
    R = rot('y', sway); at = lambda z: hand + R @ V(0, 0, z * k)
    B.add(name + '_ring', tube([hand + R @ (V(cos(t)*.045, 0, -.045 + sin(t)*.05) * k) for t in np.linspace(0, 2*pi, 11)], [.012*k]*11, 6), 'brass', 2, 1.6)
    B.add(name + '_cap', lathe([(.001, -.085*k), (.03*k, -.095*k), (.045*k, -.125*k), (.105*k, -.165*k), (.105*k, -.18*k)], hand, R, 12), 'brass', 2)
    B.add(name + '_rim', lathe([(.107*k, -.160*k), (.112*k, -.185*k)], hand, R, 12), 'brass', 1)
    if lit:
        B.add(name + '_glass', lathe([(.075*k, -.175*k), (.09*k, -.26*k), (.075*k, -.345*k)], hand, R, 12), 'flame', 2)
        B.add(name + '_mid', ellipsoid(at(-.262) + V(0, -.055*k, 0), (.068*k, .035*k, .078*k), nu=10, nv=8), 'flame', 3, 1.2)
        B.add(name + '_core', ellipsoid(at(-.265) + V(0, -.07*k, 0), (.036*k, .03*k, .05*k), nu=10, nv=8), 'flame', 4, 1.5)
    else:
        B.add(name + '_glass', lathe([(.075*k, -.175*k), (.09*k, -.26*k), (.075*k, -.345*k)], hand, R, 12), 'cloth')
    B.add(name + '_base', lathe([(.08*k, -.335*k), (.11*k, -.35*k), (.11*k, -.385*k), (.001, -.39*k)], hand, R, 12), 'brass', 2)
    for a in (-125, -55):
        t = radians(a); p = lambda z: hand + R @ (V(cos(t)*.1, sin(t)*.1, z) * k)
        B.add(name + '_bar', tube([p(-.17), p(-.35)], [.012*k]*2, 6), 'brass', 1, 1.3)
    return at(-.265)

def smear(B, c, a0, a1, r0, r1, tilt=0.0, ramp='flame'):
    """Crescent trail in the swing plane; a1 is the leading edge."""
    for i, (lvl, inner, outer, back) in enumerate([(0, 0, 1.0, 0), (1, .22, .97, .12), (2, .42, .95, .26), (3, .6, .93, .42), (4, .76, .92, .6)]):
        s = a0 + (a1 - a0) * back
        def f(u, v):
            a = radians(s + (a1 - s) * u); w = sin(pi * min(u * .5 + .02, 1)) ** .7
            lo = r1 - (r1 - r0) * (1 - inner) * w; hi = r0 + (r1 - r0) * outer
            r = lo + (max(hi, lo) - lo) * v
            return c + V(cos(a) * r, -.1 - .02 * i + tilt * sin(a) * r, sin(a) * r)
        B.add('fx', sheet(f, 26, 3), ramp, lvl)

def person(p, K, chibi=False):
    """Shared human rig. K is the character's look: ramps, build, headgear, weapon, off hand."""
    B = Body(); g = lambda k, d=0.0: p.get(k, d)
    hs, ls, as_, ts, girth = (1.72, .60, .72, .74, 1.12) if chibi else (1.0, 1.0, 1.0, 1.0, 1.0)
    wide, tall = K.get('wide', 1), K.get('tall', 1); girth *= wide; ls *= tall; ts *= tall; as_ *= K.get('arm', 1); SK = K.get('skin', 'skin')
    z0 = .87 * ls
    hip = V(g('x'), 0, z0 + g('z') * ls)
    Rz = rot('z', g('yaw', -38)); P = Rz @ rot('y', g('lean', 6) * .5)
    C = rot('z', g('yaw', -38) + g('twist')) @ rot('y', g('lean', 6))
    up = lambda z: hip + C @ V(0, 0, z * ts)
    neck, chest = up(.53), up(.34)
    # legs
    feet = {}
    for s, k in ((-1, 'fr'), (1, 'fl')):
        f = p.get(k, (0, 0, 0)); h0 = hip + P @ V(0, s * .085 * girth, -.02)
        ankle = V(f[0] * ls + g('x') * (1 if g('pin') else 0), s * .09 + f[1], .09 + f[2] * ls)
        knee, ankle = ik(h0, ankle, .42 * ls, .41 * ls, P @ V(1, s * (.15 if chibi else -.12), 0)); feet[s] = (h0, knee, ankle)
        n = 'legR' if s < 0 else 'legL'
        B.add(n, limb(h0, knee, (.085 if chibi else .072) * girth, (.068 if chibi else .060) * girth), K['legs'])
        d = unit(ankle - knee); top = knee + d * .10 * ls
        B.add(n + 'boot', tube([top - d*.02, top, knee + (ankle-knee)*.6, ankle], [.088*girth, .08*girth, .066*girth, .06*girth]), 'leather')
        B.add(n + 'cuff', tube([top - d*.035, top + d*.035], [.096*girth]*2), 'leather', 3)
        yawf = f[3] if len(f) > 3 else 0
        fd = rot('z', g('yaw', -38) * .45) @ rot('y', yawf) @ V(1, 0, 0)
        B.add(n + 'foot', tube([ankle - fd*.055 + V(0,0,-.03), ankle + fd*.02 + V(0,0,-.03), ankle + fd*.13 + V(0,0,-.05), ankle + fd*.185 + V(0,0,-.06)], [.05*girth, .062*girth, .052*girth, .02], flat=(1, .85)), 'leather')
    # torso
    prof = [(-.10, .150, .125), (.02, .132, .108), (.12, .128, .104), (.26, .155, .122), (.40, .172, .125), (.48, .13, .10), (.53, .065, .065)]
    def body(u, v):
        i = min(int(v * (len(prof)-1)), len(prof)-2); t = v * (len(prof)-1) - i
        z, a, b = [prof[i][k] + (prof[i+1][k] - prof[i][k]) * t for k in range(3)]
        return hip + C @ V(cos(2*pi*u) * b * girth, sin(2*pi*u) * a * girth, z * ts)
    B.add('torso', sheet(body, 24, 18, wrap=True), K['body'])
    # placket, buttons, belt
    for z in (.1, .19, .28):
        B.add('button', ellipsoid(hip + C @ V(.133*girth, -.045, z * ts), (.018, .018, .018), nu=8, nv=6), 'brass', 3, 1.5)
    B.add('belt', tube([up(-.02), up(.05)], [(.136*girth, .142*girth)]*2, 20, up=C @ V(1, 0, 0)), 'leather')
    B.add('buckle', box(hip + C @ V(.142*girth, -.01, .015), (.012, .04, .034), C), 'brass', 3, 1.4)
    # coat skirt, open at the front, trailing with sway
    sway, flare, ph = g('sway'), g('flare', .10), g('phase')
    kr, kl = feet[-1][1], feet[1][1]; ar, al = feet[-1][2], feet[1][2]
    drop = K.get('drop', .62) * ls
    def hem(u, v, off=0.0):
        a = 2*pi*(.075 + .85*u) + radians(24); zt = hip[2] - .02 - v * drop * (1 - .10*abs(sway))
        t = min(v * 1.15, 1); lx = (kr[0]*t + hip[0]*(1-t), kl[0]*t + hip[0]*(1-t))
        cx, sp = (lx[0]+lx[1])/2, abs(lx[0]-lx[1])/2
        r = (.148 + flare*v)*girth + off; fold = 1 + .085*v*sin(a*6 + ph)
        q = P @ V(cos(a)*r*fold, sin(a)*r*(1.14 + (0 if chibi else .46)*min(v*3.5, 1))*fold, 0)
        q[0] = q[0]*(1 + sp*.9/max(r, .1)) + (cx - hip[0])*.75
        lift = max(0, -sway*cos(a)) * v*v*.18
        return V(hip[0], 0, 0) + V(q[0] - sway*(v**1.6)*.30, q[1], zt + lift + .012*sin(a*6+ph)*v)
    if K.get('skirt'):
        B.add('skirt', sheet(lambda u, v: hem(u, v), 60, 14), K['skirt'])
        B.add('lining', sheet(lambda u, v: hem(u, v*.97, -.014), 60, 14), K['skirt'], 0)
        B.add('hemline', sheet(lambda u, v: hem(u, .93 + .075*v, .008), 60, 2), K['hem'], None, .8)
    if K.get('apron'):
        B.add('apron', sheet(lambda u, v: hem((.90 + .20*u) % 1.0 if False else (u*.16 if u < .5 else 1 - (1 - u)*.16), v*.86, .020), 40, 10), K['apron'])
    # storm cape
    def cape(u, v):
        a = 2*pi*((.045 if not chibi else .02) + (.91 if not chibi else .96)*u); w = .075 + .205*(v**.55); scal = 1 + .05*v*sin(a*7 + ph)
        q = C @ V(cos(a)*w*.86*scal*girth, sin(a)*w*1.12*scal*girth, (.535 - .05*v - .175*v**3)*ts)
        return hip + q + V(-sway*v*v*.10, 0, max(0, -sway*cos(a))*v*.05)
    if K.get('cape'):
        B.add('cape', sheet(cape, 48, 10), K['cape'])
        B.add('capetrim', sheet(lambda u, v: cape(u, .90 + .11*v) + V(0, -.006, 0), 48, 2), K['trim'], None, .9)
    if K.get('cloak'):      # long back cloak, the mark of a promoted hero
        def cloak(u, v):
            a = radians(96 + 168*u); top = hip + C @ V(cos(a)*.115*girth, sin(a)*.175*girth, (.50 - .02*v)*ts); wd = max(g('wind', .25), abs(sway)*.8); fold = .022*sin(a*9 + ph)*v
            return top + Rz @ V((cos(a)*.13 + fold)*v, sin(a)*(.10 + .05*v)*v, 0) + V(-(.06 + .62*wd)*v**1.5, 0, -(1.16*ls + .06*sin(a*5 + ph)*v)*v*(1 - .30*wd))
        B.add('cloak', sheet(cloak, 40, 16), K['cloak']); B.add('cloakin', sheet(lambda u, v: cloak(u, v*.98) + Rz @ V(.016, 0, 0), 40, 16), K['cloak'], 0)
        B.add('cloakhem', sheet(lambda u, v: cloak(u, .93 + .08*v) + V(-.005, -.006, 0), 40, 2), K.get('cloakhem', 'brass'), None, .9)
    # arms; a two-handed weapon puts the far hand on the haft
    a = radians(g('wr', 60)); W = unit(V(cos(a), g('wy', -.15), sin(a))); E = unit(V(-sin(a), 0, cos(a))) * g('edge', 1)
    if K.get('two'):
        p = dict(p); h0 = V(*p.get('hr', (.2, -.2, -.2))); p['hl'] = tuple(h0 + W * g('spread', .30) + V(0, .05, 0))
    out = {}
    for s, k, d in ((-1, 'hr', (.30, -.18, -.18)), (1, 'hl', (.26, .1, .05))):
        sh = hip + C @ V(0, s*.165*girth, .42*ts); h = p.get(k, d)
        el, hand = ik(sh, chest + V(*h) * as_, .275*as_, .265*as_, V(-.5, s*.55, -.85)); out[s] = (sh, el, hand)
        n = 'armR' if s < 0 else 'armL'
        B.add(n, limb(sh, el, .072*girth, .062*girth), K['sleeve'])
        B.add(n + 'fore', tube([el, el + (hand-el)*.5, el + (hand-el)*.82], [.06*girth, .066*girth, .078*girth]), K['sleeve'])
        B.add(n + 'cuff', tube([el + (hand-el)*.70, el + (hand-el)*.86], [.084*girth]*2), K['cuff'])
        if K.get('pauldron'):
            B.add(n + 'pauldron', ellipsoid(sh + V(0, 0, .035), (.115*girth, .105*girth, .085*girth), C, cut=(-.35, 1)), K['pauldron'])
            B.add(n + 'rim', tube([sh + C @ V(cos(t)*.112*girth, sin(t)*.103*girth, .006) for t in np.linspace(0, 2*pi, 15)], [.013]*15, 6), 'brass', None, 1.2)
        B.add(n + 'hand', ellipsoid(hand, (.052*girth,)*3, nu=12, nv=8), K.get('glove', 'leather'))
    glow = hold(B, p, K, out, W, E, chibi, ph)
    # head
    H = rot('z', g('hyaw', -46)) @ rot('y', g('hp', 4)); hc = neck + V(0, 0, 0) + C @ V(.01, 0, .03) + H @ V(.015, 0, .145 if not chibi else .160) * hs
    q = lambda x, y, z: hc + H @ (V(x, y, z) * hs)
    B.add('neck', limb(neck - C @ V(0,0,.05), hc - H @ V(.02, 0, .06)*hs, .055*wide, .055*wide), SK)
    B.add('head', ellipsoid(q(0, 0, .01), (.128*hs, .117*hs, .142*hs), H), SK)
    B.add('head', ellipsoid(q(.034, 0, -.062), (.088*hs, .080*hs, .088*hs), H), SK)
    B.add('head', ellipsoid(q(.128, 0, -.03), (.026*hs, .016*hs, .022*hs), H, nu=8, nv=6), SK)
    for s in (-1, 1):
        B.add('ear', ellipsoid(q(-.01, s*.118, -.02), (.022*hs, .014*hs, .032*hs), H, nu=8, nv=6), SK)
        ez = .036 if not chibi else .042
        if not g('blink'):
            B.add('eye', ellipsoid(q(.113, s*.052, -.004), (.018*hs, .021*hs, ez*hs), H, nu=8, nv=8), K.get('eye', 'ink'), 3 if K.get('eye') else 0, 2.4)
        else:
            B.add('eye', ellipsoid(q(.113, s*.052, -.016), (.018*hs, .026*hs, .008*hs), H, nu=8, nv=6), 'ink', 0, 2.4)
        if not chibi and K['head'] != 'helm':
            B.add('brow', tube([q(.120, s*.022, .046 - .012*g('fierce', .6)), q(.108, s*.080, .056)], [.009, .008], 6), K.get('brow', 'hair'), 1, 1.2)
    HEAD[K['head']](B, q, H, hs, chibi, g, K)
    if not K.get('scarf'): return finish(B, p, chest, glow)
    sc = neck + C @ V(.012, 0, .005)
    B.add('scarf', tube([sc + C @ (V(cos(t)*.092, sin(t)*.098, .012*sin(t*2)) * (1.05 if chibi else 1)) for t in np.linspace(0, 2*pi, 17)], [(.040, .046)]*17, 10, caps=False), K['scarf'])
    kn = sc + C @ V(-.085, -.045, .0); wind = g('wind', .25)
    for i, (l, o) in enumerate(((.60, -.05), (.44, .03))):
        l *= .75 if chibi else 1
        pts = [kn + V(-(.12 + .88*wind)*l*t, .03 + o*t, -(1-wind)*l*t*.95 + .035*sin(t*5.5 + ph + i*1.4)*(.3 + wind)) for t in np.linspace(0, 1, 11)]
        B.add('scarftail', tube(pts, [(.012, .036 + .026*t) for t in np.linspace(0, 1, 11)], 8, up=V(0, 1, 0)), K['scarf'])
    return finish(B, p, chest, glow)


def finish(B, p, chest, glow):
    ramp = 'flame' if p.get('lit') else 'gust'
    if 'smear' in p: a0, a1, r0, r1 = p['smear']; smear(B, chest + V(.05, -.05, 0), a0, a1, r0, r1, ramp=ramp)
    if 'thrust' in p:
        x0, x1, z, w = p['thrust']
        for i, (l, k, o) in enumerate(((1, 1, 0), (2, .7, .1), (4, .36, .25))):
            f = lambda u, v: V(x0 + (x1 - x0)*(o + (1 - o)*u), -.32 - .01*i, z + (v - .5)*w*k*sin(pi*min(u**1.7*.97 + .03, 1)))
            B.add('fx', sheet(f, 18, 2), ramp, l)
    return B, glow

def locks(B, H, q, hs, hw, R_):
    def lock(a, b, c, r, lvl=None, ramp=None):
        w = V(-hw*.05, 0, abs(hw)*.012) * hs; pts = curve([q(*a), q(*b) + w*.4, q(*c) + w], 7)
        B.add('hair', tube(pts, [r*hs*x for x in (.75, 1, 1, .85, .62, .35, .05)], 8, flat=(1, .7)), ramp or R_, lvl)
    return lock
def head_crop(B, q, H, hs, chibi, g, K):
    """Wren: swept, chopped locks."""
    R_ = 'hair'
    B.add('hair', ellipsoid(q(-.018, 0, .036), (.140*hs, .132*hs, .142*hs), H @ rot('y', -28), cut=(-.18, 1)), R_)
    B.add('hair', ellipsoid(q(-.055, 0, -.01), (.105*hs, .122*hs, .125*hs), H), R_)
    hw = g('hw', g('sway'))
    def lock(a, b, c, r, rampl=None):
        w = V(-hw*.05, 0, abs(hw)*.012) * hs
        pts = curve([q(*a), q(*b) + w*.4, q(*c) + w], 7)
        B.add('hair', tube(pts, [r*hs*x for x in (.75, 1, 1, .85, .62, .35, .05)], 8, flat=(1, .7)), R_, rampl)
    for y, dx in ((-.085, .0), (-.045, .012), (.0, .016), (.05, .008), (.09, -.004)):      # fringe, parted to one side
        lock((.02, y*.5 + .02, .170), (.125 + dx, y, .125), (.142 + dx, y*1.15 - .028, (.040 if not chibi else .068) + abs(y)*.10), .034)
    for s in (-1, 1):
        lock((.02, s*.09, .13), (.055, s*.135, .04), (.070, s*.120, -.085), .032)
        lock((-.03, s*.10, .11), (-.03, s*.148, .0), (-.02, s*.128, -.125), .040)
        lock((-.08, s*.07, .10), (-.115, s*.11, -.02), (-.12, s*.09, -.150), .044)
    lock((-.08, 0, .10), (-.165, 0, .0), (-.155, .0, -.150), .050)
    if not chibi:      # cowlick
        lock((-.06, -.03, .15), (-.15, -.03, .165), (-.225, -.03, .115), .034)
        lock((-.02, .03, .165), (-.10, .04, .205), (-.17, .04, .185), .028)
    else:
        lock((.0, -.04, .165), (-.02, .03, .205), (-.03, .10, .175), .030)

def head_cap(B, q, H, hs, chibi, g, K):
    """Bramwell: knitted cap, heavy beard."""
    lock = locks(B, H, q, hs, g('sway')*.4, 'stone')
    B.add('cap', ellipsoid(q(-.012, 0, .040), (.144*hs, .134*hs, .140*hs), H @ rot('y', -10), cut=(.02, 1)), K.get('capramp', 'tile'))
    B.add('capbrim', tube([q(-.012 + cos(t)*.142, sin(t)*.132, .055 + cos(t)*.024) for t in np.linspace(0, 2*pi, 19)], [.030*hs]*19, 8), K.get('brim', 'tile'), None, 1.1)
    B.add('bob', ellipsoid(q(-.04, 0, .195), (.034*hs,)*3, nu=10, nv=8), K.get('brim', 'linen'))
    B.add('beard', ellipsoid(q(.040, 0, -.105), (.094*hs, .098*hs, .092*hs), H), 'stone', 3 if chibi else None)
    for y, d in ((-.075, -.17), (-.04, -.215), (0, -.235), (.04, -.215), (.075, -.17)): lock((.045, y, -.06), (.095, y, -.13), (.085, y*.6, d), .036)
    for s in (-1, 1):
        lock((-.03, s*.105, .03), (.0, s*.125, -.05), (.03, s*.10, -.13), .034); lock((.125, s*.008, -.050), (.128, s*.045, -.062), (.105, s*.082, -.098), .021, 4)
def head_hood(B, q, H, hs, chibi, g, K):
    """Isk: deep hood, pale braid."""
    def shell(u, v):
        a = radians(40) + radians(280)*u; t = v*pi*.5; k = 1 + .10*v
        return q(-.022 + cos(a)*.158*cos(t)**.8 - .05*v*v, sin(a)*.150*cos(t)**.8, -.13 + .335*sin(t)*k)
    hd = K.get('hood', 'moss'); B.add('hood', sheet(shell, 36, 12), hd); B.add('hoodin', sheet(lambda u, v: q(0, 0, .0) + (shell(u, v) - q(0, 0, 0))*.93, 36, 12), hd, 0)
    rim = [shell(0, v) for v in np.linspace(0, 1, 9)] + [shell(1, v) for v in np.linspace(1, 0, 9)]
    B.add('hoodrim', tube(rim, [.022*hs]*18, 8), K.get('rim', 'amber'), 3, 1.2)
    lock = locks(B, H, q, hs, g('sway'), 'straw'); lock((-.13, 0, .19), (-.19, 0, .16), (-.25, 0, .07), .040, None, hd)
    if K.get('bald'): return
    for y, z in ((-.07, .035), (-.03, .055), (.02, .06), (.07, .03)): lock((.04, y*.4, .150), (.122, y, .11), (.132, y*1.2 - .015, z), .030)
    for i in range(5): B.add('braid', ellipsoid(q(.090 - .006*i, -.112, -.075 - .046*i), ((.030 - .003*i)*hs, (.027 - .003*i)*hs, .030*hs), H, nu=8, nv=6), 'straw')
    B.add('tie', ellipsoid(q(.062, -.112, -.300), (.020*hs, .020*hs, .016*hs), H, nu=8, nv=6), 'scarf', 3)
def head_wrap(B, q, H, hs, chibi, g, K):
    """Oda: wrapped headscarf, silver at the temples."""
    lock = locks(B, H, q, hs, g('sway')*.5, 'cloth')
    B.add('wrap', ellipsoid(q(-.022, 0, .045), (.150*hs, .138*hs, .148*hs), H @ rot('y', -22), cut=(-.05, 1)), 'linen')
    for k, o in ((0, 0), (1, .038)): B.add('fold', tube([q(-.02 + cos(t)*(.150 - o*.4), sin(t)*(.138 - o*.3), .045 + o + cos(t)*.052) for t in np.linspace(0, 2*pi, 19)], [.021*hs]*19, 8), 'coat' if k else 'linen', None, 1.1)
    B.add('knot', ellipsoid(q(-.158, 0, .0), (.045*hs, .05*hs, .045*hs), H, nu=10, nv=8), 'linen')
    for y in (-.03, .03): lock((-.15, y, .0), (-.185, y*1.6, -.08), (-.19, y*2.2, -.17), .034, None, 'linen')
    for s in (-1, 1): lock((.06, s*.10, .08), (.062, s*.122, .01), (.045, s*.116, -.07), .024, 4); B.add('ring', ellipsoid(q(-.008, s*.132, -.066), (.016*hs,)*3, nu=8, nv=6), 'brass', 3, 1.8)
def head_tail(B, q, H, hs, chibi, g, K):
    """Corvin: black hair tied back, stubble."""
    lock = locks(B, H, q, hs, g('sway'), 'raven')
    B.add('hair', ellipsoid(q(-.022, 0, .038), (.138*hs, .128*hs, .138*hs), H @ rot('y', -34), cut=(-.12, 1)), 'raven'); B.add('hair', ellipsoid(q(-.055, 0, .0), (.098*hs, .114*hs, .112*hs), H), 'raven')
    B.add('stubble', ellipsoid(q(.036, 0, -.078), (.089*hs, .081*hs, .076*hs), H), K['skin'], 1)
    for y in (-.09, -.05, 0, .05, .09): lock((.085, y, .115), (.02, y*1.15, .178), (-.11, y*.8, .10), .030)
    lock((.07, -.03, .14), (.140, -.052, .085), (.128, -.075, -.02), .020); lock((.07, .04, .14), (.140, .060, .09), (.126, .085, .02), .018)
    B.add('tie', ellipsoid(q(-.150, 0, .035), (.028*hs, .034*hs, .034*hs), H, nu=8, nv=6), 'coat', 3)
    lock((-.14, 0, .035), (-.205, 0, .0), (-.215, 0, -.17), .046); lock((-.14, .02, .035), (-.19, .035, -.03), (-.18, .04, -.20), .036)
def head_helm(B, q, H, hs, chibi, g, K):
    """Sexton: a dented bucket helm with a candle burned onto the crown."""
    B.add('helm', lathe([(r*hs, z*hs) for r, z in ((.158, -.16), (.166, -.12), (.160, .02), (.150, .12), (.118, .170), (.001, .182))], q(0, 0, 0), H, 22), 'steel')
    B.add('helmrim', lathe([(r*hs, z*hs) for r, z in ((.168, -.165), (.180, -.145), (.168, -.120))], q(0, 0, 0), H, 22), 'brass'); B.add('helmband', lathe([(r*hs, z*hs) for r, z in ((.163, .045), (.171, .062), (.160, .082))], q(0, 0, 0), H, 22), 'steel', 1)
    B.add('slit', box(q(.150, 0, .002), (.022*hs, .110*hs, .026*hs), H), 'ink', 0, 2); B.add('nasal', box(q(.168, 0, -.05), (.014*hs, .016*hs, .095*hs), H), 'brass', 3, 1.4)
    for s in (-1, 1): B.add('spark', ellipsoid(q(.176, s*.055, .002), (.014*hs, .024*hs, .018*hs), H, nu=8, nv=6), 'gloom', 4 if g('hurt') else 3, 3)
    c = q(-.01, 0, .17); u = H @ V(0, 0, 1)*hs; B.add('wax', ellipsoid(c + u*.01, (.070*hs, .070*hs, .030*hs), nu=12, nv=8), 'linen'); B.add('stub', tube([c, c + u*.13], [.040*hs, .036*hs], 10), 'linen'); B.add('glow_', tube([c + u*.13, c + u*.18, c + u*.27], [.026*hs, .036*hs, .004], 8), 'gloom', 3, 1.6)
HEAD = {'helm': head_helm, 'crop': head_crop, 'cap': head_cap, 'hood': head_hood, 'wrap': head_wrap, 'tail': head_tail}

def sabre(B, p, K, h, W, E, chibi, ph):
    g = lambda k, d=0.0: p.get(k, d)
    L = .66 * (1.0 if not chibi else .78); pt = lambda t, o=0: h + W*(L*t) - E*(.10*L*(t**2)) + V(0, o, 0)
    B.add('grip', tube([h - W*.09, h + W*.05], [.022, .022], 8), 'leather', None, 1.5); B.add('pommel', ellipsoid(h - W*.105, (.03,)*3, nu=8, nv=6), 'brass', None, 1.5)
    B.add('guard', tube(curve([h + W*.05 - E*.085, h + W*.062, h + W*.05 + E*.085, h - W*.03 + E*.10], 8), [.018]*8, 8), 'brass', None, 1.6)
    ts_ = np.linspace(.09, 1, 14); wdt = [.036*(1 - .25*t) * min(1, (1.02-t)*7) + .004 for t in ts_]; lit = g('lit')
    if lit:
        fl = lambda t: 1 + .35*sin(t*17 + ph*2)
        B.add('fx', tube([pt(t*1.10, .035) for t in ts_], [((w*2.5*fl(t))*lit + .004, .01) for w, t in zip(wdt, ts_)], 8, up=V(0,1,0)), 'flame', 1)
        B.add('fx', tube([pt(t*1.05, .015) for t in ts_], [((w*1.75*fl(t+.2))*lit + .004, .01) for w, t in zip(wdt, ts_)], 8), 'flame', 2)
        B.add('fx', tube([pt(t, -.01) for t in ts_], [(w*1.05 + .004, .01) for w in wdt], 8), 'flame', 4, 1.6)
    else:
        B.add('blade', tube([pt(t) for t in ts_], [(w, .007) for w in wdt], 8), 'steel', 3, 1.5)
        B.add('bladeback', tube([pt(t) - E*.017 + V(0, -.009, 0) for t in ts_[:-2]], [(w*.42, .004) for w in wdt[:-2]], 8), 'steel', 1, 1.3)

def hold(B, p, K, out, W, E, chibi, ph):
    """Whatever is in the hands. Returns the lantern position, if one is carried."""
    g = lambda k, d=0.0: p.get(k, d); h, hl = out[-1][2], out[1][2]; z = .80 if chibi else 1.0; w = K.get('weapon')
    if w == 'sabre': sabre(B, p, K, h, W, E, chibi, ph)
    if w == 'spear':
        B.add('shaft', tube([h - W*.62*z, h + W*.86*z], [.021]*2, 8), 'leather', 3, 1.5); t = h + W*.86*z
        B.add('collar', tube([t - W*.03, t + W*.04], [.034]*2, 8), 'brass', None, 1.5)
        B.add('head_', tube([t + W*k*z for k in (.03, .10, .20, .31)], [(.022, .012), (.058, .014), (.040, .012), (.003, .003)], 8), 'steel', 3, 1.6)
        B.add('headr', tube([t + W*k*z - E*.016 + V(0, -.012, 0) for k in (.06, .12, .24)], [(.008, .004), (.020, .004), (.004, .003)], 6), 'steel', 1, 1.2)
        B.add('butt', ellipsoid(h - W*.63*z, (.03,)*3, nu=8, nv=6), 'steel', None, 1.5)
    if w == 'axe':
        B.add('shaft', tube([h - W*.24*z, h + W*.78*z], [.024]*2, 8), 'leather', 2, 1.5); t = h + W*.66*z
        for k in (.30, .36, .42): B.add('wrap_', tube([h + W*(k - .015)*z, h + W*(k + .015)*z], [.030]*2, 8), 'linen', 2, 1.4)
        def bit(u, v): a_ = (u - .5)*2.1; r_ = .055 + .20*v; return t + (E*(-cos(a_ * v)*r_*1.0) + W*sin(a_*v)*r_*1.05)*z + V(0, -.012, 0)
        B.add('bit', sheet(bit, 16, 8), 'steel', 2, 1.5); B.add('bitedge', sheet(lambda u, v: bit(u, .84 + .17*v) + V(0, -.008, 0), 16, 2), 'steel', 4, 1.5)
        B.add('poll', box(t + E*.05*z, (.035*z, .03, .035*z), np.stack([W, V(0, 1, 0), E], 1)), 'steel', 1, 1.4); B.add('cap_', tube([t + W*.06*z, t + W*.13*z], [.030, .012], 8), 'steel', 3, 1.4)
    if w == 'spade':
        t = h + W*.74*z; B.add('shaft', tube([h - W*.40*z, t], [.024]*2, 8), 'leather', 3, 1.5); B.add('tee', tube([h - W*.40*z - E*.10*z, h - W*.40*z + E*.10*z], [.024]*2, 8), 'leather', 2, 1.5)
        def pan(u, v): s_ = (u - .5)*2; wd_ = .135*(1 - .55*max(0, v - .55)/.45)*z; return t + W*(.02 + .34*v - .05*s_*s_*v)*z + E*s_*wd_ + V(0, -.03*(1 - s_*s_), 0)
        B.add('pan', sheet(pan, 12, 8), 'steel', None, 1.5); B.add('panedge', sheet(lambda u, v: pan(u, .88 + .12*v) + V(0, -.01, 0), 12, 2), 'steel', 4, 1.5); B.add('panrib', tube([t, t + W*.18*z], [.030*z, .012*z], 8), 'steel', 1, 1.4)
    if w == 'crook':
        B.add('shaft', tube([h - W*.60*z, h + W*.66*z], [.022]*2, 8), 'leather', 3, 1.5); t = h + W*.66*z
        F = unit(V(W[2], 0, -W[0])); arc = curve([t, t + W*.13*z + F*.02, t + W*.20*z + F*.12, t + W*.12*z + F*.21, t + W*.03*z + F*.17], 10)
        B.add('hook', tube(arc, [.024]*10, 8), 'leather', 3, 1.5); k = arc[-1]
        B.add('chain', tube([k, k - V(0, 0, .07*z)], [.009]*2, 6), 'brass', None, 1.5)
        B.add('kettle', ellipsoid(k - V(0, 0, .14*z), (.082*z, .082*z, .068*z), nu=14, nv=10), 'brass'); B.add('kettlerim', tube([k + V(cos(t_)*.078*z, sin(t_)*.078*z, -.105*z) for t_ in np.linspace(0, 2*pi, 13)], [.014]*13, 6), 'brass', 3, 1.4)
        for i in range(3): B.add('steam', ellipsoid(k + V(.03*sin(ph + i*2), -.02, (-.03 + i*.075)*z), ((.028 - .006*i),)*3, nu=8, nv=6), 'mist', 3 - i, 1.2)
    if w == 'bow':
        U = E * 1.0; b = lambda s_: hl + U*(.52*s_*z) - W*((.20*s_*s_ + .10*max(0, abs(s_) - .75)*-3)*z)
        B.add('bow', tube([b(s_) for s_ in np.linspace(-1, 1, 17)], [.012 + .018*(1 - abs(s_)) for s_ in np.linspace(-1, 1, 17)], 8), 'leather', 3, 1.6); B.add('bowgrip', tube([b(-.12), b(.12)], [.034]*2, 8), 'coat', 2, 1.4)
        mid = h if g('drawn') else (b(-1) + b(1))/2
        for e in (-1, 1): B.add('string', tube([b(e*.98), mid], [.0075]*2, 6), 'linen', 3, 1.5)
        if g('nock'):
            d = unit(hl - mid) if g('drawn') else W; B.add('arrow', tube([mid, mid + d*.62*z], [.010]*2, 6), 'linen', 4, 1.8); B.add('tip', tube([mid + d*.61*z, mid + d*.69*z], [.024, .003], 6), 'steel', 4, 1.8); B.add('fletch', tube([mid, mid + d*.09*z], [.028, .012], 6), 'coat', 3, 1.6)
        q_ = out[-1][0] + V(-.16, .10, -.05); B.add('quiver', tube([q_ + V(-.10, 0, .14)*z, q_ + V(.06, 0, -.26)*z], [.055*z, .045*z], 10), 'leather', None, .9)
        for i in range(3): B.add('fl', tube([q_ + V(-.10 + i*.02, -.02 + i*.02, .14)*z, q_ + V(-.135 + i*.025, -.02 + i*.02, .235)*z], [.012, .022], 6), ('linen', 'coat', 'linen')[i], 3, 1.2)
    o = K.get('off')
    if o == 'door':
        R = rot('z', g('dy', -62)) @ rot('y', g('da', 0)); c = hl + R @ V(.05, 0, -.02); hw, hh = .235*z, .40*z
        for i in range(4): B.add(f'dp{i%2}', box(c + R @ V(0, (i - 1.5)*hw*.5, .0), (.026, hw*.235, hh*(1 - .03*(i % 2))), R), K.get('door', 'leather'))
        for zz in (-.6, .62): B.add('dstrap', box(c + R @ V(.032, 0, hh*zz), (.012, hw*1.03, .034), R), K.get('strap', 'steel'), None, 1.4)
        for zz in (-.6, .62):
            for y in (-.8, 0, .8): B.add('drivet', ellipsoid(c + R @ V(.05, hw*y, hh*zz), (.016,)*3, nu=8, nv=6), 'steel', 4, 1.6)
        B.add('dplate', box(c + R @ V(.03, 0, .0), (.014, .052, .062), R), 'brass', None, 1.4); B.add('dkey', box(c + R @ V(.048, 0, -.005), (.004, .010, .024), R), 'ink', 0, 2)
        B.add('dwin', box(c + R @ V(.030, 0, hh*.33), (.010, .058, .050), R), 'flame', 2, 1.3)
    if o == 'lantern' and not g('nolantern'): return lantern(B, hl + V(0, 0, -.03), g('ls'), .92 if not chibi else .95)
    return None

LOOKS = {
 'wren': dict(legs='cloth', body='coat', skirt='coat', hem='linen', cape='linen', trim='coat', sleeve='coat', cuff='linen', scarf='scarf', head='crop', weapon='sabre', off='lantern'),
 'bramwell': dict(wide=1.26, tall=.96, legs='cloth', body='scarf', skirt='scarf', hem='brass', drop=.40, sleeve='scarf', cuff='leather', pauldron='steel', head='cap', brow='stone', weapon='spear', off='door'),
 'isk': dict(wide=.92, tall=1.0, skin='tan', legs='leather', body='leather', skirt='moss', hem='amber', drop=.30, cape='moss', trim='amber', sleeve='linen', cuff='leather', head='hood', brow='straw', weapon='bow'),
 'oda': dict(wide=1.14, tall=.93, skin='umber', legs='cloth', body='marsh', skirt='marsh', hem='linen', drop=.72, apron='linen', sleeve='marsh', cuff='linen', glove='umber', scarf='coat', head='wrap', brow='cloth', weapon='crook'),
 'corvin': dict(wide=1.13, tall=1.07, skin='tan', legs='leather', body='steel', skirt='shroud', hem='shroud', drop=.46, sleeve='cloth', cuff='leather', pauldron='steel', scarf='shroud', head='tail', brow='raven', weapon='axe', two=1),
 # promoted
 'wren2': dict(legs='cloth', body='linen', skirt='linen', hem='brass', cape='coat', trim='brass', sleeve='linen', cuff='brass', pauldron='brass', scarf='scarf', head='crop', weapon='sabre', off='lantern', cloak='coat'),
 'bramwell2': dict(wide=1.32, tall=.98, legs='cloth', body='steel', skirt='scarf', hem='brass', drop=.56, sleeve='steel', cuff='brass', pauldron='brass', head='cap', capramp='steel', brim='brass', brow='stone', weapon='spear', off='door', door='steel', strap='brass', cloak='scarf'),
 'isk2': dict(wide=.94, tall=1.02, skin='tan', legs='leather', body='moss', skirt='marsh', hem='amber', drop=.36, cape='marsh', trim='brass', sleeve='linen', cuff='amber', pauldron='leather', head='hood', hood='marsh', brow='straw', weapon='bow', cloak='marsh', cloakhem='amber'),
 'oda2': dict(wide=1.14, tall=.95, skin='umber', legs='cloth', body='coat', skirt='coat', hem='brass', drop=.76, apron='amber', sleeve='linen', cuff='brass', glove='umber', scarf='amber', head='wrap', brow='cloth', weapon='crook', cloak='linen'),
 'corvin2': dict(wide=1.18, tall=1.08, skin='tan', legs='cloth', body='steel', skirt='coat', hem='brass', drop=.50, sleeve='steel', cuff='brass', pauldron='steel', scarf='coat', head='tail', brow='raven', weapon='axe', two=1, cloak='raven', cloakhem='coat'),
 # foes of the drowned chapel
 'sexton': dict(wide=1.26, tall=1.0, skin='tallow', legs='robe', body='steel', skirt='shroud', hem='brass', drop=.62, sleeve='robe', cuff='steel', glove='tallow', pauldron='steel', head='helm', weapon='spade', two=1),
 'wickshot': dict(wide=.90, tall=1.0, skin='tallow', legs='robe', body='shroud', skirt='shroud', hem='tallow', drop=.44, cape='shroud', trim='tallow', sleeve='tallow', cuff='shroud', glove='tallow', head='hood', hood='shroud', rim='shroud', bald=1, eye='gloom', brow='shroud', weapon='bow'),
}
def hero(name): return lambda p, chibi=False: person(p, LOOKS[name], chibi)

def _pole(B, p, g, k, W, pa, bot, top):
    B.add('pole', tube([bot, top], [.021*k]*2, 8), 'leather', None, 1.5)
    for t in (.0, .5, .98): c = bot + (top-bot)*t; B.add('band', tube([c - W*.02*k, c + W*.02*k], [.031*k]*2, 8), 'brass', None, 1.5)
    F = unit(V(sin(pa), 0, -cos(pa))); arm = curve([top, top + W*.10*k + F*.05*k, top + W*.10*k + F*.20*k, top + W*.02*k + F*.26*k], 8)
    B.add('hook', tube(arm, [.02*k]*8, 8), 'brass', None, 1.5)
    ax = unit(-W*.75 + F*.25) if not g('bell') else unit(V(*p['bell'])); X = unit(np.cross(V(0,1,0), ax)); R = np.stack([X, np.cross(ax, X), ax], 1)
    m = arm[-1]
    B.add('bell', lathe([(.012*k, -.02*k), (.045*k, .01*k), (.06*k, .08*k), (.095*k, .18*k), (.155*k, .28*k), (.168*k, .30*k), (.150*k, .30*k)], m, R, 20), 'brass')
    B.add('bellin', lathe([(.150*k, .296*k), (.02*k, .20*k)], m, R, 20), 'ink', 0)
    B.add('bellband', lathe([(.108*k, .185*k), (.118*k, .205*k)], m, R, 20), 'brass', 1)

def snuffer(p, chibi=False, boss=False, sing=False):
    """Hooded bell folk. sing = a chorister with a hymnal in place of the snuffer; both = the Cantor."""
    B = Body(); g = lambda k, d=0.0: p.get(k, d); M_ = ('scarf' if boss else 'linen') if sing else 'tile' if boss else 'shroud'
    k = (.70 if chibi else 1.0) * (1.10 if boss else 1.0); hk = 1.28 if chibi else 1.0; ph, sway = g('phase'), g('sway')
    hip = V(g('x'), 0, (1.02 + g('z')) * k); Rz = rot('z', g('yaw', -34)); C = Rz @ rot('y', g('lean', 10))
    up = lambda x, y, z: hip + C @ (V(x, y, z) * k)
    # robe: narrow waist to a torn, wide hem
    def robe(u, v, off=0.0):
        a = 2*pi*u; r = (.15 + .20*v**1.3)*k + off; f = 1 + .10*v*sin(a*7 + ph)
        tear = .10*k*v*abs(sin(a*4.5 + 1)) ; z = hip[2]*(1 - v) + v*(.015 + tear) + (1-v)*.06*k
        q = Rz @ V(cos(a)*r*f, sin(a)*r*1.1*f, 0)
        return V(hip[0]*(1-v*.35) + q[0] - sway*(v**1.7)*.26*k, q[1], z)
    B.add('robe', sheet(robe, 72, 18, wrap=True), 'robe')
    for i, y in enumerate((-.10, .02, .13)):          # ragged strips over the robe
        def strip(u, v, y=y, i=i):
            r = robe(((-.02 + y) + (u - .5)*.055*(1 - v*.55)) % 1.0, .02 + v*(.62 + .1*i), .016)
            return r
        B.add('strip', sheet(strip, 4, 14), 'shroud')
    B.add('torso', tube([up(0,0,-.04), up(0,0,.14), up(.0,0,.36), up(-.01,0,.50)], [(.15*k,.13*k), (.145*k,.125*k), (.185*k,.14*k), (.09*k,.08*k)], 20, up=C @ V(1,0,0)), 'robe')
    B.add('sash', tube([up(0,0,-.03), up(0,0,.05)], [(.163*k, .15*k)]*2, 20, up=C @ V(1,0,0)), 'leather')
    for y, h in ((-.10, .13), (-.045, .09), (.01, .12)):     # dead candles on the belt
        c = up(.158, y, -.04); B.add('candle', tube([c, c - V(0,0,h*k)], [.021*k]*2, 8), 'linen', None, 1.4)
        B.add('wick', tube([c - V(0,0,h*k), c - V(0,0,(h+.022)*k)], [.007*k]*2, 6), 'ink', 0, 1.6)
    # arms
    sh = {s: hip + C @ (V(0, s*.17, .43)*k) for s in (-1, 1)}; ch = up(0, 0, .34)
    pa = radians(g('wr', 72)); W = unit(V(cos(pa), g('wy', -.06), sin(pa))); grip = ch + V(*p.get('hr', (.34, -.16, -.10)))*k
    second = grip + W * g('spread', .34) * k
    if sing: second = ch + V(*p.get('hl', (.30, .15, -.12)))*k
    for s, h in ((-1, grip), (1, second)):
        el, hand = ik(sh[s], h, .33*k, .33*k, V(-.35, s*.75, -.75)); n = 'armR' if s < 0 else 'armL'
        B.add(n, limb(sh[s], el, .068*k, .060*k), 'robe')
        d = unit(hand - el); L = np.linalg.norm(hand - el)
        B.add(n + 'sleeve', tube([el - d*.03*k, el + d*L*.4, el + d*L*.85], [.062*k, .080*k, .112*k]), 'robe')
        B.add(n + 'drape', tube([el + d*L*.55, el + d*L*.62 - V(0,0,.13*k), el + d*L*.70 - V(sway*.04,0,.25*k)], [(.05*k,.05*k), (.055*k,.03*k), (.008,.008)], 8), 'robe')
        B.add(n + 'hand', ellipsoid(hand, (.044*k,)*3, nu=10, nv=8), 'shroud', None, 1.3)
    if sing:      # open hymnal in the far hand, a cold note gathering in the near one
        bk = second + V(.05, 0, .06)*k; Rb = rot('z', -38) @ rot('y', -28)
        for s in (-1, 1):
            Q = Rb @ rot('x', s*16); c_ = bk + Rb @ V(0, s*.105, 0)*k; B.add('cover', box(c_, (.135*k, .108*k, .016*k), Q), 'coat' if boss else 'leather'); B.add('page', box(c_ + Q @ V(0, 0, .024)*k, (.120*k, .094*k, .012*k), Q), 'linen', 4)
            for j in range(3): B.add('staff', box(c_ + Q @ V(-.07 + j*.065, 0, .040)*k, (.010*k, .070*k, .004*k), Q), 'ink', 3, 1.2)
        orb = g('orb')
        if orb:
            o_ = grip + V(.10, -.03, .10)*k
            for l, r in ((1, .150), (2, .115), (3, .078), (4, .040)): B.add('fx', ellipsoid(o_ + V(0, -.03*l, 0), (r*orb*k,)*3, nu=14, nv=10), 'gloom', l)
            for j in range(3): t_ = ph + j*2.1; B.add('mote', ellipsoid(o_ + V(cos(t_)*.24, -.1, sin(t_)*.22)*k*orb, (.026*k,)*3, nu=8, nv=6), 'gloom', 3, 1.4)
        if boss:      # organ pipes strapped across the back
            for i, h_ in enumerate((.50, .72, .92, 1.02, .88, .66, .46)):
                y = (i - 3)*.115; b0, b1 = up(-.20, y, .10), up(-.24 - .03*abs(i - 3)*.3, y*1.12, .10 + h_); B.add(f'pipe{i%2}', tube([b0, b1], [.050*k, .054*k], 12), 'brass'); B.add('lipp', tube([b1 - (b1 - b0)*.03, b1 + (b1 - b0)*.01], [.062*k]*2, 12), 'brass', 3)
                if i % 2: B.add('cold', tube([b1, b1 + V(0, 0, .06)*k, b1 + V(-sway*.04, 0, .16)*k], [.026*k, .036*k, .003], 8), 'gloom', 3, 1.5)
            for z_ in (.22, .46): B.add('strap_', tube([up(-.27, -.40, z_), up(-.30, 0, z_), up(-.27, .40, z_)], [.022*k]*3, 6), 'leather', 1)
        W = V(0, 0, 0)
    # the great snuffer: iron pole, brass bell mouth on a hooked arm
    bot, top = grip - W*.62*k, grip + W*1.02*k
    if not sing: _pole(B, p, g, k, W, pa, bot, top)
    # mantle and bell-shaped hood
    def mantle(u, v):
        a = 2*pi*u; w = (.07 + .23*v**.7)*k; f = 1 + .07*v*sin(a*8 + ph); tear = .06*k*abs(sin(a*5))*v
        return hip + C @ V(cos(a)*w*.82*f, sin(a)*w*1.08*f, (.56 - .30*v**1.5)*k + tear) + V(-sway*v*.05, 0, 0)
    B.add('mantle', sheet(mantle, 60, 10, wrap=True), M_)
    if boss: B.add('mtrim', sheet(lambda u, v: mantle(u, .88 + .13*v) + V(0, -.006, 0), 60, 2, wrap=True), 'brass')
    H = rot('z', g('hyaw', -48)) @ rot('y', g('hp', 12)); hc = up(.03, 0, .60); h = k*hk
    prof = [(.235, -.13), (.205, -.10), (.182, -.04), (.172, .05), (.165, .13), (.146, .20), (.108, .255), (.055, .285), (.001, .292)]
    B.add('hood', lathe([(r*h, z*h) for r, z in prof], hc, H, 24), M_)
    if boss and not sing:      # crown of cold candles
        for t in np.linspace(0, 2*pi, 9)[:-1]:
            c = hc + H @ (V(cos(t)*.158, sin(t)*.158, .17)*h); u = H @ V(0, 0, 1); B.add('crown', tube([c, c + u*.13*h], [.026*h]*2, 8), 'linen', None, 1.3)
            B.add('cold', tube([c + u*.13*h, c + u*.18*h, c + u*.25*h], [.020*h, .028*h, .003], 8), 'gloom', 3, 1.5)
    B.add('hoodrim', lathe([(.234*h, -.150*h), (.248*h, -.132*h), (.226*h, -.108*h)], hc, H, 24), 'brass', None, 1.2)
    B.add('hoodband', lathe([(.166*h, .135*h), (.174*h, .150*h), (.160*h, .170*h)], hc, H, 24), 'brass', None, 1.2)
    B.add('hoodring', tube([hc + H @ (V(cos(t)*.032, 0, .318 + sin(t)*.034)*h) for t in np.linspace(0, 2*pi, 9)], [.011*h]*9, 6), 'brass', None, 1.5)
    # opening: a dark hollow with two cold sparks
    fc = lambda x, y, z: hc + H @ (V(x, y, z)*h)
    B.add('void', ellipsoid(fc(.108, 0, .000), (.090*h, .104*h, .112*h), H), 'ink', 0)
    B.add('veil', ellipsoid(fc(.03, 0, -.13), (.11*h, .12*h, .10*h), H), 'ink', 1)
    for s in (-1, 1):
        B.add('spark', ellipsoid(fc(.194, s*.042, .012), (.016*h, .021*h, .017*h), H, nu=8, nv=6), 'gloom', 3 if not g('hurt') else 4, 3)
    if boss and not sing:
        m2 = up(-.22, -.20, .02); B.add('bell2', lathe([(.02*k, .0), (.05*k, -.05*k), (.075*k, -.13*k), (.12*k, -.20*k), (.10*k, -.20*k)], m2, rot('y', sway*40), 16), 'brass')
    if 'smear' in p:
        a0, a1, r0, r1 = p['smear']; smear(B, ch, a0, a1, r0, r1, ramp='gloom')
    return B, None

def dripling(p, chibi=False):
    """A runt of candle wax with a dead wick and two shards of lamp glass."""
    B = Body(); g = lambda k, d=0.0: p.get(k, d); k = .92 if chibi else 1.0; ph, sw = g('phase'), g('sway')
    base = V(g('x'), 0, (.30 + g('z'))*k); C = rot('z', g('yaw', -34)) @ rot('y', g('lean', 16)); at = lambda x, y, z: base + C @ (V(x, y, z)*k)
    def skin(u, v):      # one lumpy column from hem to crown
        a = 2*pi*u; prof = [(.0, .27), (.12, .24), (.28, .20), (.42, .215), (.56, .20), (.68, .15), (.76, .08), (.79, .0)]
        i = min(int(v*7), 6); f = v*7 - i; z = prof[i][0]*(1-f) + prof[i+1][0]*f; r = prof[i][1]*(1-f) + prof[i+1][1]*f
        r *= 1 + .07*sin(a*3 + 1) + .06*(1 - v)*sin(a*7 + ph*.4); drop = .10*(1 - v)**2*(sin(a*5 + .7) - .2)
        return at(cos(a)*r - sw*.12*(1 - v), sin(a)*r, z - .12 + drop)
    B.add('wax', sheet(skin, 40, 22, wrap=True), 'linen')
    for a, z, l in ((-1.9, .50, .20), (-1.3, .60, .24), (-.6, .46, .16), (-2.5, .58, .22), (.1, .62, .18)):
        r = .205; B.add('drip', tube([at(cos(a)*r*.8, sin(a)*r*.8, z), at(cos(a)*r*1.05, sin(a)*r*1.05, z - l*.6), at(cos(a)*r*1.10, sin(a)*r*1.10, z - l)], [.022*k, .026*k, .034*k], 8), 'linen', 4 if a < -1.5 else None)
    top = at(0, 0, .66); B.add('wick', tube(curve([top, top + V(-.01, 0, .08)*k, top + V(-.05 - sw*.05, 0, .14)*k], 6), [.016*k]*6, 6), 'ink', 1, 1.6)
    for i in range(3): B.add('smoke', ellipsoid(top + V(-.06 - .03*i - sw*.1*i + .02*sin(ph + i), 0, .18 + .075*i)*k, ((.030 - .006*i)*k,)*3, nu=8, nv=6), 'gloom', 2 - i if i < 2 else 0, 1.1)
    for s in (-1, 1):
        B.add('socket', ellipsoid(at(.165, s*.072, .46), (.040*k, .040*k, .052*k), C, nu=10, nv=8), 'ink', 0, 1.8); B.add('spark', ellipsoid(at(.200, s*.070, .455), (.014*k, .017*k, .020*k), C, nu=8, nv=6), 'gloom', 4 if g('hurt') else 3, 3)
        sh = at(.02, s*.19, .34); h = at(0, 0, .34) + V(*p.get('hr' if s < 0 else 'hl', (.26, -.20, -.10) if s < 0 else (.28, .16, -.04)))*k
        el, hand = ik(sh, h, .22*k, .22*k, V(-.4, s*.7, -.5)); n = 'armR' if s < 0 else 'armL'
        B.add(n, limb(sh, el, .046*k, .036*k), 'linen'); B.add(n, limb(el, hand, .036*k, .046*k), 'linen')
        a = radians(g('wr', 30) if s < 0 else g('wl', 40)); W = V(cos(a), -.12, sin(a)); N = V(-sin(a), 0, cos(a)); L = .40*k
        vs = [hand - N*.035*k, hand + N*.035*k, hand + W*L*.55 + N*.055*k, hand + W*L, hand + W*L*.35 - N*.045*k]
        B.add('shard', (np.array(vs + [v + V(0, .015, 0) for v in vs]), [(0, 1, 2, 3, 4), (9, 8, 7, 6, 5)]), 'mist', 3, 1.7); B.add('glint', (np.array([hand + V(0, -.02, 0), hand + W*L*.55 + N*.05*k + V(0, -.02, 0), hand + W*L*.96 + V(0, -.02, 0)]), [(0, 1, 2)]), 'mist', 4, 1.3)
        f = p.get('fr' if s < 0 else 'fl', (-.08, 0, 0) if s < 0 else (.12, 0, 0)); B.add('foot', ellipsoid(V(g('x') + f[0]*k, s*.12*k, (.05 + f[2])*k), (.105*k, .075*k, .055*k), nu=12, nv=8), 'linen', 2)
    B.add('mouth', box(at(.196, 0, .355), (.012*k, .050*k, .014*k), C), 'ink', 0, 1.8)
    if 'smear' in p: a0, a1, r0, r1 = p['smear']; smear(B, at(0, 0, .30), a0, a1, r0, r1, ramp='gloom')
    return B, None

def hulk(p, chibi=False):
    """Tallow hulk: a slumped giant of melted candles swinging a torn-up lamp post."""
    B = Body(); g = lambda k, d=0.0: p.get(k, d); k = .66 if chibi else 1.0; ph, sw = g('phase'), g('sway')
    hip = V(g('x'), 0, (.62 + g('z'))*k); C = rot('z', g('yaw', -32)) @ rot('y', g('lean', 14)); at = lambda x, y, z: hip + C @ (V(x, y, z)*k)
    prof = [(-.18, .30), (-.02, .36), (.18, .37), (.40, .43), (.60, .46), (.76, .36), (.86, .20), (.90, .0)]
    def body(u, v):
        a = 2*pi*u; i = min(int(v*7), 6); f = v*7 - i; z = prof[i][0]*(1-f) + prof[i+1][0]*f; r = prof[i][1]*(1-f) + prof[i+1][1]*f
        r *= 1 + .05*sin(a*4 + v*3) + .03*sin(a*9 + v*8); return at(cos(a)*r*.80 + .05*v, sin(a)*r*1.04, z)
    B.add('torso', sheet(body, 48, 26, wrap=True), 'tallow')
    import random as _r; rn = _r.Random(3)
    for i in range(17):
        a = -2.9 + i*.19; z = rn.uniform(.25, .78); l = rn.uniform(.14, .38); r = .44; X, Y = cos(a)*r*.80, sin(a)*r*1.04
        B.add(f'drip{i%2}', tube([at(X*.9, Y*.9, z), at(X*1.02, Y*1.02, z - l*.5), at(X*.98, Y*.98, z - l)], [.028*k, .034*k, .046*k], 8), 'linen' if i % 3 == 0 else 'tallow', None)
    for x, y, h in ((-.10, -.36, .20), (-.02, -.27, .13), (-.20, -.24, .26), (-.12, .30, .22), (0, .36, .14)):      # dead candles rooted in the shoulders
        c = at(x, y, .70 if abs(y) > .3 else .78); B.add('candle', tube([c, c + V(-.02, 0, h)*k], [.050*k, .046*k], 10), 'linen', None, 1.2); B.add('wick', tube([c + V(-.02, 0, h)*k, c + V(-.03, 0, h + .05)*k], [.010*k]*2, 6), 'ink', 0, 1.6)
    hd = at(.30, 0, .70); H = rot('z', g('hyaw', -46)) @ rot('y', g('hp', 10)); q = lambda x, y, z: hd + H @ (V(x, y, z)*k)
    B.add('head', ellipsoid(hd, (.17*k, .165*k, .185*k), H), 'tallow'); B.add('brow', ellipsoid(q(.085, 0, .055), (.105*k, .150*k, .050*k), H), 'tallow'); B.add('jaw', ellipsoid(q(.055, 0, -.11), (.125*k, .125*k, .085*k), H), 'linen')
    for s in (-1, 1): B.add('socket', ellipsoid(q(.150, s*.066, -.005), (.034*k, .044*k, .034*k), H, nu=10, nv=8), 'ink', 0, 1.8); B.add('spark', ellipsoid(q(.178, s*.064, -.004), (.014*k, .019*k, .017*k), H, nu=8, nv=6), 'gloom', 4 if g('hurt') else 3, 3)
    B.add('maw', box(q(.172, 0, -.105), (.012*k, .068*k, .016*k), H), 'ink', 0, 1.8)
    for s, n in ((-1, 'fr'), (1, 'fl')):
        f = p.get(n, (-.16, 0, 0) if s < 0 else (.22, 0, 0)); an = V(g('x') + f[0]*k, s*.20*k, (.12 + f[2])*k); kn, an = ik(at(0, s*.19, -.06), an, .30*k, .30*k, V(1, s*.3, 0))
        B.add('leg' + n, limb(at(0, s*.19, -.06), kn, .165*k, .15*k), 'tallow'); B.add('leg' + n, tube([kn, an, an - V(0, 0, .11*k)], [.145*k, .15*k, .19*k], 14), 'tallow'); B.add('toe' + n, ellipsoid(an + V(.08, 0, -.085)*k, (.17*k, .15*k, .065*k), nu=12, nv=8), 'linen', 2)
    a = radians(g('wr', 58)); W = unit(V(cos(a), g('wy', -.10), sin(a))); ch = at(0, 0, .48); gr = ch + V(*p.get('hr', (.40, -.34, -.22)))*k
    for s, h in ((-1, gr), (1, ch + V(*p['hl'])*k if 'hl' in p else gr + W*.34*k)):
        sh = at(.04, s*.42, .60); el, hand = ik(sh, h, .38*k, .38*k, V(-.35, s*.8, -.55)); n = 'armR' if s < 0 else 'armL'
        B.add(n, limb(sh, el, .150*k, .115*k), 'tallow'); B.add(n + 'f', tube([el, el + (hand - el)*.6, hand], [.115*k, .135*k, .125*k], 14), 'tallow'); B.add(n + 'h', ellipsoid(hand, (.125*k, .115*k, .115*k), nu=14, nv=10), 'linen')
        for i in range(2): c = el + (hand - el)*(.3 + .35*i); B.add('ad', tube([c + V(0, -.10*k, 0), c + V(0, -.115, -.12)*k, c + V(0, -.10, -.19)*k], [.026*k, .030*k, .038*k], 8), 'linen')
    B.add('chain', tube([gr + (ik(at(.04, -.42, .60), gr, .38*k, .38*k, V(-.35, -.8, -.55))[0] - gr)*.35 + V(cos(t)*.02, sin(t)*.0, 0) + V(cos(t)*.14, sin(t)*.14, 0)*k for t in np.linspace(0, 2*pi, 13)], [.022*k]*13, 6), 'steel', 1, 1.3)
    lo, hi = gr - W*.34*k, gr + W*1.02*k; B.add('post', tube([lo, hi], [.050*k, .042*k], 10), 'leather', None, 1.4)
    N = unit(V(-W[2], 0, W[0])); B.add('arm_', tube([hi - W*.05*k, hi - W*.02*k - N*.30*k], [.034*k, .028*k], 8), 'leather', None, 1.4); B.add('strut', tube([hi - W*.28*k, hi - W*.04*k - N*.19*k], [.022*k]*2, 6), 'leather', None, 1.3)
    e = hi - W*.02*k - N*.27*k; B.add('dead', lathe([(.03*k, .0), (.09*k, -.05*k), (.075*k, -.07*k), (.085*k, -.19*k), (.095*k, -.21*k), (.001, -.215*k)], e, rot('y', sw*30), 12), 'brass', 1, 1.3); B.add('nail', tube([hi, hi + W*.09*k], [.045*k, .005], 8), 'steel', None, 1.5)
    if 'smear' in p: a0, a1, r0, r1 = p['smear']; smear(B, ch, a0, a1, r0, r1, ramp='gloom')
    return B, None

from props import PROPS
FIGURES = {**{n: hero(n) for n in LOOKS}, 'snuffer': snuffer, 'warden': lambda p, chibi=False: snuffer(p, chibi, True), 'chorister': lambda p, chibi=False: snuffer(p, chibi, False, True), 'cantor': lambda p, chibi=False: snuffer(p, chibi, True, True), 'dripling': dripling, 'hulk': hulk, **PROPS}
import glob as _glob, importlib as _imp, os as _os      # every art/cast_*.py and art/props_*.py adds its own FIGURES
for _f in sorted(_glob.glob(_os.path.dirname(_os.path.abspath(__file__)) + '/cast_*.py') + _glob.glob(_os.path.dirname(_os.path.abspath(__file__)) + '/props_*.py')): FIGURES.update(_imp.import_module(_os.path.basename(_f)[:-3]).FIGURES)
