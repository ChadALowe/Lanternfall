"""Buildings and scenery for the map, modelled as separate stones, planks and shingles."""
import numpy as np, random
from math import sin, cos, pi, radians, atan2, degrees
from geo import *

def _body():
    from figures import Body
    return Body()

def stones(B, r0, r1, h, courses, around, rng, z0=0.0, moss=.10, skip=None):
    """Round wall of individual blocks over a dark mortar core."""
    B.add('mortar', lathe([(r0*.95, z0), (r1*.95, z0 + h)], seg=28), 'stone', 0)
    ch = h / courses
    for c in range(courses):
        z = z0 + (c + .5)*ch; r = r0 + (r1 - r0)*(c + .5)/courses; n = around; off = (c % 2)*.5
        for i in range(n):
            a = 2*pi*(i + off)/n
            if sin(a) > .35 or (skip and skip(a, z)): continue
            hw = pi*r/n - .026; R = rot('z', degrees(a) + rng.uniform(-3, 3)) @ rot('y', rng.uniform(-5, 7))
            m = rng.random() < moss*(1.6 - z/(z0+h))
            B.add(f's{c}', box(V(cos(a)*r, sin(a)*r, z), (.07 + rng.uniform(0, .02), hw, ch/2 - .02), R), 'turf' if m else 'stone')

def cone_roof(B, c, r, h, rows, ramp, rng, curve_=.12):
    n = 16; B.add('roofcore', lathe([(r*.95, 0), (.02, h)], c, seg=24), ramp, 0)
    for j in range(rows):
        t0, t1 = j/rows, (j + 1.25)/rows; r0 = r*(1 - t0) + .02; r1 = max(r*(1 - t1), .01)
        for i in range(n):
            a = 2*pi*(i + .5*(j % 2))/n
            if sin(a) > .5: continue
            w = pi*r0/n*.94; T = V(-sin(a), cos(a), 0); N = V(cos(a), sin(a), 0)
            p0 = c + N*(r0 + .035) + V(0, 0, h*t0 - rng.uniform(0, .03)); p1 = c + N*r1 + V(0, 0, h*min(t1, 1))
            q = max(r1/r0, .1); vs = [p0 - T*w, p0 + T*w, p1 + T*w*q, p1 - T*w*q]; th = V(0, 0, -.05)
            B.add(f'sh{j}{i%2}', (np.array(vs + [v + th for v in vs]), [(0,1,2,3), (0,4,5,1), (0,3,7,4), (1,5,6,2)]), ramp)

def gable(B, c, L, W, H, rows, ramp, rng):
    """Two pitched planes of shingles, ridge along X."""
    cols = int(L*2/.21)
    for s in (-1, 1):
        for j in range(rows):
            for i in range(cols):
                x = -L + (i + .5*(j % 2))*2*L/cols; w = L/cols*.93; t0, t1 = j/rows, (j + 1.3)/rows
                y0, y1 = s*W*(1 - t0), s*W*(1 - min(t1, 1)); z0, z1 = H*t0 + .03 - rng.uniform(0, .025), H*min(t1, 1)
                vs = [c + V(x-w, y0, z0), c + V(x+w, y0, z0), c + V(x+w, y1, z1), c + V(x-w, y1, z1)]; th = V(0, 0, -.05)
                B.add(f'g{j}{i%2}', (np.array(vs + [v + th for v in vs]), [(0,1,2,3), (0,4,5,1), (0,3,7,4), (1,5,6,2)]), ramp)
    B.add('ridge', tube([c + V(-L - .06, 0, H + .02), c + V(L + .04, 0, H + .02)], [.055]*2, 8), 'leather')

def window(B, c, R, w, h, lit=True):
    B.add('frame', box(c, (.03, w + .035, h + .035), R), 'leather')
    B.add('pane', box(c + R @ V(.02, 0, 0), (.025, w, h), R), 'flame', 3 if lit else 0, 1.4)
    B.add('panelow', box(c + R @ V(.03, 0, -h*.55), (.025, w, h*.45), R), 'flame', 2, 1.4)
    B.add('muntin', box(c + R @ V(.06, 0, 0), (.01, .014, h), R), 'leather', 0, 1.8); B.add('muntin', box(c + R @ V(.06, 0, 0), (.01, w, .014), R), 'leather', 0, 1.8)

def door(B, c, R, w, h):
    B.add('jamb', box(c + V(0, 0, h), (.06, w + .06, h + .06), R), 'stone', 1)
    for i in range(3): B.add(f'plank{i}', box(c + R @ V(.05, (i - 1)*w*.66, h), (.03, w*.30, h), R), 'leather')
    for z in (.45, 1.5): B.add('strap', box(c + R @ V(.09, 0, h*z), (.008, w*.95, .022), R), 'ink', 3, 1.4)
    B.add('knob', ellipsoid(c + R @ V(.11, w*.55, h*.95), (.03,)*3, nu=8, nv=6), 'brass', 3, 2)

def tower(p, chibi=False):
    B = _body(); rng = random.Random(4); dn = rot('z', -90)
    stones(B, 1.18, 1.10, .30, 1, 15, rng, moss=.55)
    stones(B, 1.02, .78, 2.35, 9, 14, rng, .28, skip=lambda a, z: abs(a - 1.5*pi) < .30 and z < 1.10)
    door(B, V(0, -.98, .24), dn, .22, .42)
    for s in (-1, 0, 1): B.add(f'step{s}', box(V(0, -1.16 - .12*(1-s), .05 + .06*(s+1)*.8), (.34, .10, .05 + .05*(s+1)*.8)), 'stone')
    window(B, V(0, -.92, 1.72), dn, .11, .17)
    # gallery: brackets, planked deck, railing
    for a in np.linspace(180, 360, 9): t = radians(a); B.add('brk', tube([V(cos(t)*.78, sin(t)*.78, 2.30), V(cos(t)*1.04, sin(t)*1.04, 2.62)], [.045]*2, 6), 'leather')
    B.add('deck', lathe([(.02, 2.72), (1.12, 2.72), (1.12, 2.60), (.7, 2.58)], seg=28), 'leather')
    B.add('deckrim', lathe([(1.125, 2.71), (1.135, 2.61)], seg=28), 'leather', 3)
    # great lantern: glass, bars, cap
    B.add('gbase', lathe([(.62, 2.72), (.66, 2.80), (.56, 2.90)], seg=24), 'brass')
    B.add('glass', lathe([(.50, 2.88), (.56, 3.25), (.50, 3.64)], seg=24), 'flame', 2)
    B.add('gmid', ellipsoid(V(0, -.42, 3.24), (.34, .1, .33)), 'flame', 3); B.add('gcore', ellipsoid(V(0, -.50, 3.20), (.17, .1, .20)), 'flame', 4)
    for a in (190, 226, 262, 298, 334): t = radians(a + 4); B.add(f'bar{a}', tube([V(cos(t)*.56, sin(t)*.56, 2.88), V(cos(t)*.62, sin(t)*.62, 3.25), V(cos(t)*.56, sin(t)*.56, 3.66)], [.030]*3, 6), 'brass', 1, 1.6)
    for a in np.linspace(180, 360, 11): t = radians(a); B.add('rail', tube([V(cos(t)*1.07, sin(t)*1.07, 2.70), V(cos(t)*1.07, sin(t)*1.07, 2.98)], [.022]*2, 6), 'leather', None, 1.3)
    B.add('railtop', tube([V(cos(t)*1.07, sin(t)*1.07, 3.00) for t in np.linspace(pi, 2*pi, 20)], [.032]*20, 6), 'leather', 3, 1.4)
    B.add('collar', lathe([(.60, 3.60), (.66, 3.68), (.60, 3.74)], seg=24), 'brass')
    cone_roof(B, V(0, 0, 3.70), .82, .85, 5, 'roof', rng)
    B.add('finial', lathe([(.05, 4.5), (.09, 4.58), (.03, 4.68), (.05, 4.76), (.001, 4.92)], seg=10), 'brass', None, 1.4)
    return B, None

def hut(p, chibi=False):
    B = _body(); rng = random.Random(9); L, W, H = 1.12, .72, 1.16; dn = rot('z', -90)
    B.add('core', box(V(0, 0, H/2), (L - .04, W - .04, H/2)), 'leather', 0)
    n = 13
    for i in range(n):
        x = -L + (i + .5)*2*L/n; B.add(f'w{i%2}', box(V(x, -W, H/2 + .08), (L/n*.9, .03, H/2 - .02), rot('z', rng.uniform(-2, 2))), 'earth')
    for i in range(12):
        x = -L + (i + .5)*2*L/12; B.add(f'f{i%2}', box(V(x, -W - .02, .10), (L/12*.88, .07, .10 + rng.uniform(-.02, .02)), rot('x', rng.uniform(-6, 6))), 'stone')
    for x in (-L, L): B.add('post', box(V(x, -W - .02, H/2), (.05, .05, H/2)), 'leather')
    door(B, V(-.38, -W - .03, .02), dn, .20, .40); window(B, V(.42, -W - .04, .60), dn, .22, .19)
    B.add('box', box(V(.42, -W - .12, .32), (.27, .06, .05)), 'leather', 3)
    for i in range(8): B.add('flower', ellipsoid(V(.20 + i*.064, -W - .13, .40 + .03*(i % 2)), (.04,)*3, nu=8, nv=6), ('leaf', 'coat', 'leaf', 'linen')[i % 4], 3, 1.4)
    gable(B, V(0, 0, H - .06), L + .18, W + .17, .74, 6, 'tile', rng)
    for z in np.arange(1.25, 2.2, .16):
        for i, x in enumerate((.62, .80)): B.add(f'ch{int(z*100)%3}{i}', box(V(x + rng.uniform(-.015, .015), -.20, z), (.085, .13, .068)), 'stone')
    B.add('chtop', box(V(.71, -.20, 2.25), (.21, .17, .045)), 'stone'); B.add('soot', box(V(.71, -.20, 2.30), (.11, .08, .01)), 'ink', 0)
    b = V(1.36, -.62, 0)
    B.add('barrel', lathe([(.15, 0), (.19, .20), (.15, .42), (.001, .42)], b, seg=16), 'leather')
    for z in (.10, .32): B.add('hoop', lathe([(.180, z - .02), (.186, z + .02)], b, seg=16), 'steel', 1, 1.4)
    return B, None

def jetty(p, chibi=False):
    """Plank bridge, two tiles long, running left to right."""
    B = _body(); rng = random.Random(2); n = 15; L = 1.60
    for y in (-.46, .46):
        for x in (-1.35, -.45, .45, 1.35):
            B.add('pile', tube([V(x, y, -.30), V(x, y, .50)], [.062]*2, 8), 'leather'); B.add('cap', ellipsoid(V(x, y, .51), (.068, .068, .025), nu=10, nv=6), 'leather', 4)
        for i in range(3):
            x = -1.35 + i*.9; B.add('rope', tube([V(x + .9*t, y, .42 - .15*sin(pi*t)) for t in np.linspace(0, 1, 9)], [.022]*9, 6), 'linen', 2, 1.4)
    B.add('beam', box(V(0, -.40, .0), (L, .05, .07)), 'leather', 0)
    for i in range(n):
        x = -L + (i + .5)*2*L/n; B.add(f'pl{i%2}', box(V(x, rng.uniform(-.02, .02), .085 + rng.uniform(-.008, .008)), (L/n*.88, .47, .03), rot('z', rng.uniform(-2, 2)) @ rot('y', rng.uniform(-5, 5))), 'earth')
    return B, None

def ruin(p, chibi=False):
    B = _body(); rng = random.Random(21); hs = [3, 5, 5, 4, 2, 1, 2, 4]
    for i, h in enumerate(hs):
        for c in range(h):
            x = -1.40 + i*.36 + (c % 2)*.17; m = rng.random() < (.45 if c == h - 1 else .10)
            B.add(f'r{c}{i%2}', box(V(x, rng.uniform(-.02, .02), .11 + c*.215), (.166, .15 + rng.uniform(0, .02), .097), rot('z', rng.uniform(-4, 4))), 'turf' if m else 'stone')
    for x, y, r in ((-.2, -.45, .13), (.25, -.55, .10), (.55, -.36, .15), (1.45, -.32, .09)):
        B.add('rubble', box(V(x, y, r*.6), (r, r*.8, r*.62), rot('z', rng.uniform(0, 90)) @ rot('x', 12)), 'stone')
    return B, None

def shrine(p, chibi=False):
    """Bell frame on a stone dais, ringed with dead candles."""
    B = _body(); rng = random.Random(5); stones(B, 1.25, 1.22, .20, 1, 17, rng, moss=.2); B.add('top', lathe([(.001, .20), (1.20, .20)], seg=28), 'stone', 2)
    for s in (-1, 1): B.add('leg', tube([V(s*.78, .10, .2), V(s*.66, .10, 2.10)], [.085, .07], 8), 'leather'); B.add('brace', tube([V(s*.72, .10, 1.45), V(s*.30, .10, 2.0)], [.045]*2, 6), 'leather')
    B.add('beam', tube([V(-.95, .10, 2.08), V(.95, .10, 2.08)], [.09]*2, 8), 'leather'); B.add('yoke', box(V(0, .08, 1.96), (.20, .07, .07)), 'steel', 1)
    B.add('bell', lathe([(.05, 1.90), (.17, 1.84), (.24, 1.66), (.29, 1.36), (.42, 1.08), (.45, 1.02), (.38, 1.02)], V(0, .08, 0), seg=26), 'brass'); B.add('band', lathe([(.302, 1.34), (.335, 1.25)], V(0, .08, 0), seg=26), 'brass', 1); B.add('clap', ellipsoid(V(0, .02, .98), (.08,)*3), 'steel', 1)
    for i in range(13):
        a = pi + pi*(i + .5)/13; h = rng.uniform(.10, .30); c = V(cos(a)*1.02, sin(a)*.98, .2); B.add('cn', tube([c, c + V(0, 0, h)], [.052, .046], 8), 'linen'); B.add('wk', tube([c + V(0, 0, h), c + V(.01, 0, h + .05)], [.012]*2, 6), 'ink', 0, 1.6)
        if i % 4 == 1: B.add('cf', tube([c + V(0, 0, h + .02), c + V(0, 0, h + .09), c + V(0, 0, h + .18)], [.028, .038, .004], 8), 'gloom', 3, 1.5)
    return B, None

def post(p, chibi=False):
    from figures import lantern
    B = _body(); B.add('stone', lathe([(.17, 0), (.18, .12), (.11, .17), (.001, .17)], seg=12), 'stone')
    B.add('mast', tube([V(0, 0, .1), V(0, 0, 1.55)], [.048, .040], 8), 'leather'); B.add('arm', tube([V(-.05, 0, 1.46), V(.34, 0, 1.52)], [.034, .028], 8), 'leather')
    B.add('strut', tube([V(0, 0, 1.20), V(.22, 0, 1.48)], [.022]*2, 6), 'leather'); B.add('top', ellipsoid(V(0, 0, 1.58), (.06,)*3, nu=8, nv=6), 'brass')
    lantern(B, V(.30, -.02, 1.52), 0, 1.35, lit=not p.get('off')); return B, None
def chest(p, chibi=False):
    B = _body(); op = p.get('open'); L, W, H = .36, .24, .22
    B.add('core', box(V(0, 0, H*.9), (L - .02, W - .02, H*.9)), 'leather', 0)
    for i in range(3): B.add(f'pl{i%2}', box(V(0, -W, .07 + i*.13), (L, .03, .058)), 'leather')
    for x in (-L, 0, L): B.add('band', box(V(x, -W - .035, .20), (.045, .012, .21)), 'brass')
    B.add('foot', box(V(0, -W - .02, .02), (L + .03, .05, .03)), 'leather', 1)
    if op:
        B.add('lid', sheet(lambda u, v: V(-L + 2*L*u, W*.9 + .10*sin(pi*v), .42 + .40*v), 6, 8), 'leather', 1); B.add('lidrim', box(V(0, W*.85, .84), (L + .02, .03, .035)), 'brass')
        B.add('dark', box(V(0, 0, .415), (L - .05, W - .05, .01)), 'ink', 0); B.add('glint', ellipsoid(V(-.10, -.06, .43), (.10, .06, .03), nu=8, nv=6), 'brass', 3); B.add('glint', ellipsoid(V(.12, .02, .43), (.07, .05, .02), nu=8, nv=6), 'brass', 4)
    else:
        lid = lambda k, o=0.0: (lambda u, v: V(-L*k + 2*L*k*u, -cos(pi*v)*(W + .03 + o), .40 + sin(pi*v)*(.21 + o)))
        B.add('lid', sheet(lid(1.03), 8, 14), 'leather')
        for x in (-L, 0, L): B.add('lband', sheet(lambda u, v, x=x: V(x - .05 + .10*u, -cos(pi*v)*(W + .048), .40 + sin(pi*v)*.228), 2, 14), 'brass')
        B.add('lock', box(V(0, -W - .07, .38), (.070, .03, .080)), 'brass', 3, 1.6); B.add('key', box(V(0, -W - .11, .37), (.014, .01, .032)), 'ink', 0, 2)
    return B, None

def brazier(p, chibi=False):
    B = _body(); off = p.get('off'); B.add('base', lathe([(.20, 0), (.20, .08), (.10, .13), (.06, .20)], seg=14), 'steel'); B.add('stem', tube([V(0, 0, .15), V(0, 0, .95)], [.050, .045], 10), 'steel'); B.add('knop', ellipsoid(V(0, 0, .55), (.085, .085, .06), nu=12, nv=8), 'brass')
    B.add('bowl', lathe([(.05, .90), (.18, .97), (.29, 1.12), (.32, 1.22), (.27, 1.22)], seg=18), 'brass'); B.add('rim', lathe([(.325, 1.19), (.345, 1.24), (.30, 1.25)], seg=18), 'brass', 3); B.add('coal', ellipsoid(V(0, 0, 1.20), (.27, .27, .06), nu=14, nv=8), 'ink' if off else 'flame', 1 if off else 1)
    for a in (200, 270, 340): t = radians(a); B.add('claw', tube([V(cos(t)*.12, sin(t)*.12, .86), V(cos(t)*.30, sin(t)*.30, 1.10)], [.024]*2, 6), 'steel', 1)
    if not off:
        for x, y, h, r in ((0, -.02, .62, .19), (-.14, -.06, .38, .11), (.14, -.05, .44, .12)):
            for l, k in ((1, 1), (2, .78), (3, .54), (4, .30)): B.add('fire', tube([V(x, y - .09*l, 1.18 + .05*l), V(x, y - .09*l, 1.18 + .05*l + h*.32*k), V(x + .02, y - .09*l, 1.18 + .05*l + h*.72*k), V(x + .05, y - .09*l, 1.18 + .05*l + h*k)], [r*.7*k, r*k, r*.55*k, .006], 10), 'flame', l, 1 + .1*l)
    else: B.add('smoke', ellipsoid(V(.02, 0, 1.36), (.05,)*3, nu=8, nv=6), 'robe', 3); B.add('smoke', ellipsoid(V(-.03, 0, 1.52), (.035,)*3, nu=8, nv=6), 'robe', 2)
    return B, None

def pillar(p, chibi=False):
    B = _body(); rng = random.Random(6); B.add('plinth', box(V(0, 0, .07), (.36, .36, .07)), 'stone'); B.add('torus', lathe([(.32, .14), (.35, .20), (.30, .27)], seg=20), 'stone', 3)
    stones(B, .27, .25, 1.35, 6, 8, rng, .26, .12); B.add('neck', lathe([(.26, 1.60), (.30, 1.66), (.25, 1.70)], seg=20), 'stone', 3); B.add('cap', lathe([(.25, 1.70), (.40, 1.92)], seg=20), 'stone'); B.add('abacus', box(V(0, 0, 1.97), (.38, .38, .06)), 'stone'); return B, None

def pew(p, chibi=False):
    B = _body(); 
    for z, y in ((.34, -.10), (.78, .16), (.60, .16)): B.add(f'pl{int(z*10)%2}', box(V(0, y, z), (.94, .16 if y < 0 else .03, .035 if y < 0 else .085)), 'leather')
    for x in (-.94, .94): B.add('end', box(V(x, .02, .42), (.045, .24, .42)), 'leather'); B.add('fin', ellipsoid(V(x, .02, .88), (.06, .10, .07), nu=10, nv=8), 'leather', 3)
    B.add('kneel', box(V(0, -.34, .08), (.84, .08, .04)), 'coat'); return B, None

def organ(p, chibi=False):
    """The drowned organ, with the bell hung in the middle of its pipes."""
    B = _body(); B.add('case', box(V(0, 0, .45), (1.55, .30, .45)), 'leather', 1)
    for i in range(6): B.add(f'pn{i%2}', box(V(-1.27 + i*.51, -.32, .46), (.22, .03, .33)), 'leather')
    B.add('cornice', box(V(0, -.05, .95), (1.62, .34, .05)), 'brass'); B.add('plinth', box(V(0, -.10, .05), (1.66, .36, .06)), 'stone')
    for i in range(15):
        x = -1.40 + i*.20
        if abs(x) < .46: continue
        h = 1.0 + .95*abs(x)/1.4 if abs(x) < 1.1 else 1.95 - (abs(x) - 1.1)*1.6; B.add(f'pipe{i%2}', tube([V(x, -.12, 1.0), V(x, -.12, 1.0 + h)], [.082, .086], 12), 'brass'); B.add('mouth', box(V(x, -.205, 1.22), (.045, .01, .03)), 'ink', 0, 1.6); B.add('lip', tube([V(x, -.12, .98 + h), V(x, -.12, 1.03 + h)], [.098]*2, 12), 'brass', 3)
    for s in (-1, 1): B.add('post', box(V(s*.52, -.10, 1.75), (.06, .08, .80)), 'leather')
    B.add('arch', tube(curve([V(-.56, -.12, 2.45), V(-.30, -.12, 2.78), V(0, -.12, 2.92), V(.30, -.12, 2.78), V(.56, -.12, 2.45)], 13), [.085]*13, 8), 'leather', 3); B.add('fin', lathe([(.06, 2.92), (.10, 3.02), (.03, 3.12), (.001, 3.30)], V(0, -.12, 0), seg=10), 'brass')
    B.add('bell', lathe([(.05, 2.62), (.15, 2.56), (.21, 2.38), (.25, 2.08), (.37, 1.80), (.40, 1.72), (.33, 1.72)], V(0, -.16, 0), seg=24), 'brass'); B.add('bband', lathe([(.262, 2.06), (.292, 1.97)], V(0, -.16, 0), seg=24), 'brass', 1); B.add('clap', ellipsoid(V(0, -.22, 1.66), (.075,)*3), 'steel', 1); B.add('keys', box(V(0, -.40, .92), (.44, .10, .03)), 'linen', 4); B.add('desk', box(V(0, -.40, .85), (.50, .13, .05)), 'leather')
    for i in range(9):
        x = -1.45 + i*.36
        if abs(x) < .4: continue
        c = V(x, -.33, 1.0); h = .10 + (i*7 % 4)*.05; B.add('cn', tube([c, c + V(0, 0, h)], [.040, .036], 8), 'linen'); B.add('cf', tube([c + V(0, 0, h), c + V(0, 0, h + .06), c + V(0, 0, h + .15)], [.024, .034, .004], 8), 'gloom', 3, 1.5)
    return B, None
PROPS = {'chest': chest, 'brazier': brazier, 'pillar': pillar, 'pew': pew, 'organ': organ, 'tower': tower, 'hut': hut, 'jetty': jetty, 'ruin': ruin, 'post': post, 'shrine': shrine}
