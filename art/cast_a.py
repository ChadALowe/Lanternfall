"""Set A of the chapters 3 to 8 cast: Pell, Dollop, and the things that borrow faces or come up with the tide.
Same rules as figures.py: figures face +X, the camera sits at -Y, level None = lit by the scene."""
from figures import *
from figures import Body, person, lantern, smear, HEAD, locks

UP = V(0, 0, 1)
def flat(mesh):
    """Own corners for every face, so iron and glass shade as planes."""
    v, f = np.array(mesh[0]), mesh[1]; vs, fs = [], []
    for q in f: fs.append(tuple(range(len(vs), len(vs) + len(q)))); vs += [v[i] for i in q]
    return np.array(vs), fs
def loop(c, X, Y, r, w, n=17, seg=6, a0=0, a1=2*pi):
    return tube([c + X*cos(t)*r + Y*sin(t)*r for t in np.linspace(a0, a1, n)], [w]*n, seg, caps=a1 - a0 < 6.2)
def zig(a, b, L, ts=(.27, .53, .79), sg=(1, -1, 1), hint=V(-1, 0, .2)):
    """A limb with too many joints: bones keep their length, the joints fold in and out like a carpenter's rule."""
    a, b = np.array(a, float), np.array(b, float); d = b - a; D = np.linalg.norm(d)
    if D > L*.995: b = a + d*(L*.995/D); d = b - a
    u = unit(d); n = unit(hint - u*np.dot(hint, u)); lo, hi = 0.0, L
    path = lambda m: [a] + [a + d*t + n*s*m for t, s in zip(ts, sg)] + [b]
    for _ in range(26):
        m = (lo + hi)/2; P = path(m); l = sum(np.linalg.norm(P[i+1] - P[i]) for i in range(len(P) - 1))
        if l > L: hi = m
        else: lo = m
    return path(lo)
def bones(B, n, P, r0, r1, ramp, joint, jr=1.5, jramp='steel', level=None):
    """Thin shafts with a knob at every joint."""
    m = len(P) - 1
    for i in range(m):
        a, b = r0 + (r1 - r0)*i/m, r0 + (r1 - r0)*(i + 1)/m
        B.add(f'{n}{i%2}', tube([P[i], (P[i] + P[i+1])/2, P[i+1]], [a, (a + b)/2*.86, b], 8), ramp, level, 1.3)
        if i: B.add(f'{n}j', ellipsoid(P[i], (a*jr*joint,)*3, nu=10, nv=8), jramp, None, 1.5)
def claws(B, n, w, d, L, k, side=None, num=4, fan=34, curl=18, ramp='mist', r=.017, palm='steel', floor=.012):
    """Long glass fingers fanned out from the wrist: one bend outward, one back in."""
    d = unit(d); side = V(-d[2], 0, d[0]) if side is None else unit(side - d*np.dot(side, d))
    B.add(n + 'palm', ellipsoid(w, (.046*k,)*3, nu=10, nv=8), palm, None, 1.5); aim = lambda a: d*cos(radians(a)) + side*sin(radians(a))
    for i in range(num):
        t = (i/(num - 1) - .5)*2; l = L*(1 - .14*abs(t) + (.06 if i % 2 else 0)); m = w + aim(t*fan*1.35)*l*.46*k; e = m + aim(t*fan*.62 + curl)*l*.60*k
        for q in (m, e): q[2] = max(q[2], floor)
        B.add(f'{n}f{i}', tube([w, m, m + (e - m)*.6, e], [r*k*.9, r*k*1.15, r*k*.85, .004], 6), ramp, 3, 1.9)
        B.add(f'{n}f{i}', ellipsoid(m, (r*k*1.35,)*3, nu=6, nv=5), ramp, 4, 2)
def chain(B, pts, k, ramp='steel', n='chain', step=.062, w=1.5):
    """Links along a path, alternately face on and edge on."""
    P = [np.array(q, float) for q in pts]; D = [0]
    for i in range(1, len(P)): D.append(D[-1] + np.linalg.norm(P[i] - P[i-1]))
    m = max(2, int(D[-1]/(step*k)))
    for i in range(m):
        s = (i + .5)/m*D[-1]; j = min(max(np.searchsorted(D, s) - 1, 0), len(P) - 2); t = (s - D[j])/max(D[j+1] - D[j], 1e-6); c = P[j] + (P[j+1] - P[j])*t
        B.add(n, ellipsoid(c, ((.030 if i % 2 else .020)*k, .02*k, (.030 if i % 2 else .036)*k), nu=8, nv=6), ramp, 3 if i % 2 else 1, w)

# ---------------------------------------------------------------- lanterns with somebody in them
def face(B, n, c, F, k, mood, ramp='ash', mini=False):
    """A pale face flattened against glass. F: columns are out, side, up. mood = sleep, stare, scream."""
    q = lambda x, y, z: c + F @ (V(x, y, z)*k); el = lambda nm, x, y, z, a, b_, c_, r, l, w: B.add(n + nm, ellipsoid(q(x, y, z), (a*k, b_*k, c_*k), F, nu=16, nv=12), r, l, w)
    el('face', 0, 0, .022, .040, .128, .132, ramp, 3, 1.5); el('face', .002, 0, -.082, .040, .088, .092, ramp, 3, 1.5)
    if mini:
        for s in (-1, 1):
            if mood == 'sleep': el('eye', .050, s*.060, .010, .02, .036, .017, 'ink', 0, 3)
            else: el('eye', .050, s*.062, .022, .02, .034, .040, 'ink', 0, 3)
        el('mouth', .050, 0, -.105, .02, .022 if mood == 'sleep' else .036, .016 if mood == 'sleep' else .044, 'shroud' if mood == 'sleep' else 'ink', 1 if mood == 'sleep' else 0, 2.6); return
    el('face', .012, .050, .000, .034, .076, .122, ramp, 2, 1.5); el('face', .020, .034, -.004, .034, .076, .118, ramp, 3, 1.5); el('face', .034, -.030, .096, .012, .062, .030, ramp, 4, 1.5)      # the side away from us falls into shade
    el('nose', .050, .004, .000, .014, .012, .044, ramp, 4, 1.8); el('nose', .050, .016, -.040, .012, .026, .012, ramp, 1, 1.9)
    for s in (-1, 1):
        if mood == 'sleep':
            el('lid', .040, s*.060, .034, .014, .038, .022, ramp, 4 if s < 0 else 3, 1.6); B.add(n + 'lash', tube([q(.060, s*.060 + x, .014 + 7*x*x) for x in np.linspace(-.038, .038, 7)], [.0125*k]*7, 6), 'ink', 0, 3); el('bag', .044, s*.060, -.012, .012, .028, .010, ramp, 2, 1.8)
        else:
            el('sock', .036, s*.060, .024, .020, .048, .048, 'shroud', 1, 2); el('eye', .050, s*.060, .018, .018, .037, .032, 'white', 4, 2.4); el('pup', .066, s*.056, .018, .010, .015, .019, 'ink', 0, 4.4)
            B.add(n + 'browf', tube([q(.054, s*.024, .092), q(.052, s*.100, .074)], [.011*k, .009*k], 6), ramp, 1, 2)
    if mood == 'sleep': B.add(n + 'mouth', tube([q(.058, y, -.112 - 3*y*y) for y in np.linspace(-.036, .036, 5)], [.012*k]*5, 6), 'shroud', 1, 2.4); el('lip', .046, 0, -.136, .012, .022, .010, ramp, 2, 1.8)
    else:
        o = 1.0 if mood == 'scream' else .60; el('lip', .036, 0, -.104 - .014*o, .020, .042 + .010*o, .058*o + .012, ramp, 1, 1.9); el('mouth', .046, 0, -.104 - .014*o, .020, .030 + .010*o, .054*o, 'ink', 0, 2.8)
        if mood == 'scream': el('teeth', .060, 0, -.084, .012, .024, .009, 'white', 3, 3.2)

def cage(B, n, c, R, k, mood='sleep', lit=1.0, iron='robe', trim='steel', back=False, door=None, ramp='ash', cap=True, mini=False):
    """Street lantern, wider at the top. c = middle of the glass, R's x axis = its front pane."""
    b, t, h = .135, .195, .215; at = lambda x, y, z: c + R @ (V(x, y, z)*k); w = lambda z: b + (t - b)*(z + h)/(2*h)
    def tub(z0, z1, s, n0=1): return flat(([at(x*w(z)*s, y*w(z)*s, z) for z in (z0, z1) for x, y in ((-1,-1),(1,-1),(1,1),(-1,1))], [(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(3,2,1,0)]))
    if lit > 0:
        B.add(n + 'glow', tub(-h, h, .93), 'flame', 1 if lit < .7 else 2)
        if lit >= .7: B.add(n + 'glow', tub(-h*.62, h*.78, 1.0), 'flame', 2 if lit < 1 else 3, .9)
    else: B.add(n + 'dark', tub(-h, h, .93), 'ink', 0)
    for x, y in ((-1,-1),(1,-1),(1,1),(-1,1)):
        B.add(n + 'bar', tube([at(x*b, y*b, -h), at(x*t, y*t, h)], [.019*k]*2, 6), iron, None, 2.0 if y < 0 or x > 0 else 1)
    for z, r in ((-h, .024), (h, .026)):
        P = [at(x*w(z), y*w(z), z) for x, y in ((-1,-1),(1,-1),(1,1),(-1,1),(-1,-1))]
        for i in range(4): B.add(n + 'rail', limb(P[i], P[i+1], r*k, r*k, 6), iron, None, 1.8)
    ang = np.arctan2(t - b, 2*h); F = R @ rot('y', np.degrees(ang))
    for s in ((1, -1) if back else (1,)):
        if mood:
            G = F if s > 0 else R @ rot('z', 180) @ rot('y', np.degrees(ang)); fc = at(s*(w(.0) - .006), 0, .0)
            if lit > 0: B.add(n + 'halo', ellipsoid(fc + G @ V(-.02, 0, 0)*k, (.030*k, .166*k, .196*k), G, nu=14, nv=10), 'flame', 4 if lit >= 1 else 3)
            face(B, n, fc, G, k*(1.06 if mini else 1.10), mood, ramp, mini)
    B.add(n + 'glint', tube([at(w(.13) + .055, -.150, .12), at(w(.05) + .055, -.115, .175)], [.010*k]*2, 5), 'mist', 4, 1.4) if mood and not mini else None
    if cap:
        e = t*(1.06 if mini else 1.24); rh = .085 if mini else .150; rf = [at(x*e, y*e, h + .015) for x, y in ((-1,-1),(1,-1),(1,1),(-1,1))] + [at(x*.075, y*.075, h + rh) for x, y in ((-1,-1),(1,-1),(1,1),(-1,1))]
        B.add(n + 'roof', flat((rf, [(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7),(4,5,6,7),(3,2,1,0)])), iron, None, 1.2)
        for i in range(0 if mini else 4): B.add(n + 'eave', limb(rf[i], rf[(i+1)%4], .016*k, .016*k, 6), trim, None, 1.4)
        B.add(n + 'vent', tube([at(0, 0, h + rh - .01), at(0, 0, h + rh + .05)], [.062*k, .058*k], 8), iron, None, 1.2); B.add(n + 'vcap', lathe([(.085*k, 0), (.080*k, .022*k), (.022*k, .060*k), (.026*k, .085*k), (.001, .115*k)], at(0, 0, h + rh + .045), R, 10), trim, None, 1.4)
    B.add(n + 'pan', lathe([(b*1.05*k, -h*k), (.105*k, -(h + .040)*k), (.045*k, -(h + .085)*k), (.001, -(h + .09)*k)], c, R, 10), iron, None, 1.2)
    if door is not None:      # the front pane, hinged on the far side
        D = R @ rot('z', 0); hy = lambda z: at(w(z), w(z), z); sw = lambda z, s: hy(z) + R @ rot('z', door) @ (V(0, -(1.3 if mini else 2)*w(z)*s, 0)*k); hh = h*(.66 if mini else .94)
        q = [hy(-hh), sw(-hh, 1), sw(hh, 1), hy(hh)]
        for i in range(4): B.add(n + 'door', limb(q[i], q[(i+1)%4], .020*k, .020*k, 6), trim, None, 2)
        B.add(n + 'dpane', flat((q + [v + V(0, .004, 0) for v in q], [(0,1,2,3), (7,6,5,4)])), 'cloth', 2, .9)
        B.add(n + 'dstreak', tube([q[1]*.35 + q[3]*.65 + V(0, -.02, 0), q[1]*.62 + q[3]*.38 + V(0, -.02, 0)], [.010*k]*2, 5), 'cloth', 4, 1.6)
    return at(0, 0, 0)

# ---------------------------------------------------------------- Pell
def head_pell(B, q, H, hs, chibi, g, K):
    """Hair cropped with candle shears: short, pale and uneven."""
    R_ = 'straw'; lock = locks(B, H, q, hs, g('sway')*.4, R_)
    B.add('hair', ellipsoid(q(-.020, 0, .036), (.136*hs, .127*hs, .137*hs), H @ rot('y', -30), cut=(-.10, 1)), R_)
    B.add('hair', ellipsoid(q(-.050, 0, .0), (.098*hs, .117*hs, .112*hs), H), R_, None, .9)
    for y, x, z in ((-.092, .104, .058), (-.048, .134, .082), (.004, .140, .070), (.052, .132, .092), (.094, .106, .062)): lock((.02, y*.7, .150), (.092, y, .132), (x, y*1.05, z), .032)
    for a, b in (((-.02, -.05, .150), (-.045, -.075, .212)), ((.02, .02, .160), (.012, .035, .222)), ((-.07, .03, .140), (-.125, .05, .190)), ((-.10, -.04, .10), (-.170, -.06, .125)), ((.03, -.07, .14), (.045, -.10, .190))): lock(a, tuple((np.array(a) + np.array(b))/2 + np.array([-.006, 0, .012])), b, .030)
    if not chibi:
        for s in (-1, 1): lock((.03, s*.10, .08), (.052, s*.124, .02), (.050, s*.118, -.045), .022)
    B.add('ring', ellipsoid(q(-.008, -.130, -.066), (.016*hs,)*3, nu=8, nv=6), 'brass', 3, 1.8)
    if g('sing'):
        o = g('sing'); B.add('mouth', ellipsoid(q(.108, -.026, -.080 - .006*o), (.022*hs, .030*hs, .032*hs*o), H, nu=10, nv=8), 'coat', 0, 2.6)
        if not chibi: B.add('tongue', ellipsoid(q(.122, -.028, -.096 - .010*o), (.014*hs, .018*hs, .011*hs), H, nu=8, nv=6), 'coat', 3, 3)
    elif not chibi: B.add('mouth', tube([q(.121, -.026, -.084), q(.126, 0, -.090), q(.121, .026, -.084)], [.007]*3, 6), 'skin', 0, 1.5)
HEAD['pell'] = head_pell

PELL = dict(wide=.95, tall=1.0, legs='cloth', body='amber', skirt='amber', hem='leather', drop=.36, sleeve='amber', cuff='linen', glove='leather', head='pell', brow='straw')
PELL2 = dict(wide=1.0, tall=1.0, legs='cloth', body='amber', skirt='amber', hem='brass', drop=.68, sleeve='linen', cuff='brass', glove='leather', head='pell', brow='straw', cloak='linen', cloakhem='brass', cape='amber', trim='brass')
def pell(p, chibi=False, up2=False):
    K = PELL2 if up2 else PELL; B, _ = person(p, K, chibi); g = lambda k, d=0.0: p.get(k, d)
    hs, ls, ts, girth = (1.72, .60, .72, 1.12) if chibi else (1.0, 1.0, 1.0, 1.0); z = .80 if chibi else 1.0; ph, sw, wind = g('phase'), g('sway'), g('wind', .25)
    hip = V(g('x'), 0, .87*ls*K['tall'] + g('z')*ls*K['tall']); C = rot('z', g('yaw', -38) + g('twist')) @ rot('y', g('lean', 6)); neck = hip + C @ V(0, 0, .53*ts*K['tall'])
    # a scarf knitted for somebody much larger
    m = 1.16 if chibi else 1.0; neck = neck - C @ V(0, 0, .040*min(g('sing'), 1.2))
    for i, (r, z_, w, lv) in enumerate(((.138, -.035, (.074, .070), None), (.112, .046, (.064, .062), None))):
        B.add(f'wool{i}', tube([neck + C @ (V(cos(t)*r*1.05 + .012, sin(t)*r*1.08, z_ + .014*sin(t*2 + i))*m) for t in np.linspace(0, 2*pi, 19)], [(w[0]*m, w[1]*m)]*19, 10, caps=False), 'moss', lv)
        if not chibi:
            for t in np.linspace(-2.6, .6, 9): c = neck + C @ V(cos(t)*(r*1.05 + w[0]*.93) + .012, sin(t)*(r*1.08 + w[0]*.93), z_ + .014*sin(t*2 + i)); B.add(f'knit{i}', tube([c - UP*.030, c + UP*.030], [.006]*2, 5), 'moss', 2, .8)
    kn = neck + C @ V(-.10, -.055, -.02)*m
    for i, (l, o) in enumerate(((.74, -.05), (.52, .04))):
        l *= .70 if chibi else 1; ax = np.linspace(0, 1, 12)
        pts = [kn + V(-(.14 + .86*wind)*l*t, -.02 + o*t, -(1 - wind)*l*t*.95 + .04*sin(t*5.2 + ph + i*1.4)*(.3 + wind)) for t in ax]
        B.add(f'tail{i}', tube(pts, [((.046 + .022*t)*m, .030*m) for t in ax], 8, up=V(0, 1, 0)), 'moss')
        B.add(f'tail{i}', tube(pts[8:10], [(.068*m, .036*m)]*2, 8, up=V(0, 1, 0)), 'amber', 3, 1.2)
        d = unit(pts[-1] - pts[-2]); n_ = unit(np.cross(d, V(0, 1, 0)))
        for j in (-1, 0, 1): B.add('fringe', tube([pts[-1] + n_*j*.045*m, pts[-1] + n_*j*.052*m + d*.065*m], [.013*m, .010], 6), 'moss', 3, 1.2)
    # the chime staff
    a = radians(g('wr', 78)); W = unit(V(cos(a), g('wy', -.10), sin(a))); E = unit(V(-W[2], 0, W[0])); hand = next(q for q in B if q.name == 'armRhand').verts.mean(0)
    hr = (.265 if up2 else .245)*(.92 if chibi else 1); bot, top = hand - W*g('lo', .60)*z, hand + W*g('hi', .57)*z; o = top + W*.02; Y = V(0, .92, 0) + W*(.06 if chibi else .36); pt = lambda t, r=hr, u=0.0: o + W*u + E*cos(t)*r + Y*sin(t)*r
    crn = .30*z if up2 else .20*z; B.add('shaft', tube([bot, top + W*(.02 if up2 and not chibi else crn - .02)], [.022]*2, 8), 'leather', 3, 1.5); B.add('butt', ellipsoid(bot, (.032,)*3, nu=8, nv=6), 'brass', None, 1.5)
    B.add('wrap_', tube([hand + W*.10*z, hand + W*.20*z], [.029]*2, 8), 'coat', 3, 1.3); jg = g('jing'); bk = (1.05 if chibi else 1.28)*(1.04 if up2 else 1)
    B.add('hoop', tube([pt(t) for t in np.linspace(0, 2*pi, 25)], [.020*max(z, .9)]*25, 6, caps=False), 'brass', None, 1.8)
    if up2 and not chibi: B.add('hoop2', tube([pt(t, hr*.58, crn) for t in np.linspace(0, 2*pi, 19)], [.018*max(z, .9)]*19, 6, caps=False), 'brass', 3, 1.8)
    if chibi: B.add('cordm', tube([pt(pi, hr), o + W*crn*.8, pt(0, hr)], [.014]*3, 5), 'brass', 1, 1.1)
    if not up2 or chibi: B.add('fin', ellipsoid(o + W*crn*(.8 if up2 else 1), (.032*max(z, .9),)*3, nu=8, nv=6), 'brass', None, 1.8)
    for i in range(5):
        t = radians(-90 + 72*i); m_ = pt(t)
        if not chibi: B.add('cord', tube([m_, pt(t, hr*.58, crn) if up2 else o + W*crn], [.0085]*2, 5), 'brass', 1, 1.0)
        Rb = rot('y', jg*(30 + 11*sin(i*2.1 + ph*2)) + 5*sin(ph + i)); bl = lambda x, zz: m_ + Rb @ V(x, -.02, zz)
        B.add(f'hbell{i}', lathe([(.001, .0), (.017*bk, -.012*bk), (.026*bk, -.040*bk), (.030*bk, -.066*bk), (.048*bk, -.098*bk), (.046*bk, -.108*bk)], bl(0, -.012), Rb, 10), 'brass', None, 1.7)
        B.add('tongue_', ellipsoid(bl(.016*jg, -.128*bk), (.014*bk,)*3, nu=6, nv=5), 'leather', 1, 1.8)
    glow = None
    if up2: flame(B, 'fl', o + W*(.05*z if not chibi else crn), .044 if not chibi else .060, .20*z, ph, g('jing')*.04, small=chibi); B.add('cup', ellipsoid(o + W*(.03*z if not chibi else crn*.9), (.052*z, .052*z, .022*z), nu=8, nv=6), 'brass', None, 1.5); glow = o + W*.1
    if g('ring'):
        r = g('ring'); br = g('bright', 1); o = o + W*(crn*.35 - .02)
        for rr, lv, w in ((r, 1, .012), (r*.985, 3, .012)) if br > .5 else ((r, 2, .010),): B.add('fx', loop(o + V(0, -.03*lv, 0), V(1, 0, 0), UP, rr*z, w, 33), 'flame', lv, 1.3)
        for i in range(8):
            t = i*pi/4 + ph*.35; e = V(cos(t), 0, sin(t)); B.add('ray', tube([o + e*(r + .05)*z + V(0, -.1, 0), o + e*(r + .10 + .07*br*(i % 2))*z + V(0, -.1, 0)], [.014, .006], 5), 'flame', 4 if i % 2 else 3, 1.4)
        glow = o
    return B, glow

# ---------------------------------------------------------------- Dollop
def flame(B, n, c, r, h, ph=0.0, lean=0.0, w=1.4, small=False):
    """Candle fire, three clean bands from orange to white."""
    f = 1 + .13*sin(ph*2.1); L_ = V(lean, 0, 0)
    if small:
        for l, z0, z1, a, b in ((2, .42, 1.0, .80, .10), (3, .16, .56, 1.0, .74), (4, -.04, .24, .95, .95)): B.add(n, tube([c + UP*h*z0*f + L_*z0, c + UP*h*(z0 + z1)/2*f + L_*z1, c + UP*h*z1*f + L_*z1], [r*a, r*(a + b)/2, r*b], 8), 'flame', l, w)
        return
    for i, (l, a, b) in enumerate(((1, 1.22, 1.12), (3, .92, .80), (4, .50, .46))):
        o = V(0, -r*.95*i, 0); B.add(n, tube([c + o, c + o + V(0, 0, h*.20*b) + L_*.1, c + o + V(.012*sin(ph), 0, h*.48*b*f) + L_*.4, c + o + V(.02*sin(ph + 1), 0, h*b*f) + L_*b], [r*a*.70, r*a, r*a*.62, .004], 10), 'flame', l, w)

def dollop(p, chibi=False, up2=False):
    """A tallow giant whose wick someone bothered to light."""
    B = Body(); g = lambda k, d=0.0: p.get(k, d); k = .67 if chibi else 1.0; ph, sw = g('phase'), g('sway'); hk = 1.50 if chibi else 1.0
    W_, D_ = 'linen', 'tallow'
    hip = V(g('x'), 0, (.60 + g('z'))*k); C = rot('z', g('yaw', -34)) @ rot('y', g('lean', 10)); at = lambda x, y, z: hip + C @ (V(x, y, z)*k)
    prof = [(-.20, .33), (-.05, .41), (.14, .425), (.34, .41), (.54, .385), (.70, .31), (.82, .17), (.86, .0)]
    def body(u, v):      # a slumped pear
        a = 2*pi*u; i = min(int(v*7), 6); f = v*7 - i; z = prof[i][0]*(1-f) + prof[i+1][0]*f; r = prof[i][1]*(1-f) + prof[i+1][1]*f
        r *= 1 + .045*sin(a*4 + v*3) + .025*sin(a*9 + v*8); return at(cos(a)*r*.88 + .05*v + .03, sin(a)*r*1.02, z + .030*(1 - v)**2*sin(a*6))
    B.add('torso', sheet(body, 48, 26, wrap=True), W_)
    for i, (a, z, l) in enumerate(((-2.75, .62, .30), (-2.35, .50, .38), (-1.95, .66, .26), (-1.62, .40, .24), (-1.25, .58, .20), (-.80, .36, .26), (-.35, .30, .22), (.15, .34, .28), (.7, .44, .30), (1.4, .60, .34), (2.0, .56, .3), (2.6, .60, .36))):
        r = .405 - .10*max(0, z - .45); X, Y = cos(a)*r*.88 + .04, sin(a)*r*1.02
        B.add(f'drip{i%3}', tube([at(X*.86, Y*.86, z), at(X*1.03, Y*1.03, z - l*.5), at(X*1.02, Y*1.02, z - l)], [.026*k, .032*k, .046*k], 8), W_ if i % 3 else D_, None)
    # stub legs that pool into feet
    for s, n in ((-1, 'fr'), (1, 'fl')):
        f = p.get(n, (-.14, 0, 0) if s < 0 else (.20, 0, 0)); an = V(g('x') + f[0]*k, s*.20*k, (.12 + f[2])*k); h0 = at(.02, s*.18, -.08); kn, an = ik(h0, an, .27*k, .27*k, V(1, s*.3, 0))
        B.add('leg' + n, limb(h0, kn, .175*k, .16*k), W_); B.add('leg' + n, tube([kn, an, an - UP*.11*k], [.155*k, .155*k, .20*k], 14), W_)
        for j, (x, y, r) in enumerate(((.10, -.05, .10), (.02, -.11, .09), (.13, .06, .08))): B.add('toe' + n, ellipsoid(an + V(x, y, -.088)*k, (r*1.25*k, r*k, .042*k), nu=12, nv=8), D_, None)
    # head: large, low and mild
    nk = at(.13, 0, .74); H = rot('z', g('hyaw', -48)*(1.3 if chibi else 1)) @ rot('y', g('hp', 6)) @ rot('x', g('ht', 0)); hd = at(.17, 0, .74) + H @ V(.05, 0, .16)*k*hk; q = lambda x, y, z: hd + H @ (V(x, y, z)*k*hk)
    B.add('head', ellipsoid(q(0, 0, .01), (.200*k*hk, .195*k*hk, .205*k*hk), H), W_); B.add('head', ellipsoid(q(.045, 0, -.085), (.170*k*hk, .170*k*hk, .110*k*hk), H), W_)
    for i, (a, z, l) in enumerate(((-2.5, .10, .20), (-1.75, .12, .17), (-1.22, .15, .11), (.95, .14, .13), (1.7, .12, .2), (2.6, .10, .22), (-.42, .165, .07)) if not chibi else ((-1.8, .12, .2), (1.8, .12, .2), (3.0, .1, .2))):
        r = .195; X, Y = cos(a)*r, sin(a)*r; B.add('hdrip', tube([q(X*.80, Y*.80, z + .03), q(X*1.0, Y*.98, z - l*.5), q(X*1.05, Y*1.03, z - l)], [.028*k*hk, .030*k*hk, .038*k*hk], 8), W_, 4 if a < -1 and i % 2 else None)
    e = g('eye', 1.0); bl = g('blink')
    for s in (-1, 1):
        B.add('socket', ellipsoid(q(.168, s*(.092 if chibi else .078), .012), (.040*k*hk, (.058 if chibi else .050)*k*hk, ((.078 if chibi else .056)*k if not bl else .020*k)*hk), H, nu=12, nv=8), 'umber', 0, 1.9)
        if not bl:
            B.add('spark', ellipsoid(q(.196, s*(.090 if chibi else .077), .034 if chibi else .006), (.022*k*hk, (.034 if chibi else .032)*k*hk, (.044 if chibi else .038)*k*e*hk), H, nu=10, nv=8), 'flame', 3 if chibi else 2, 2.6)
            if chibi: continue
            B.add('spark', ellipsoid(q(.212, s*.076, -.002), (.014*k*hk, .018*k*hk, .023*k*e*hk), H, nu=8, nv=6), 'flame', 4, 3)
        if not chibi: B.add('blush', ellipsoid(q(.176, s*.125, -.062), (.024*k*hk, .030*k*hk, .018*k*hk), H, nu=8, nv=6), 'skin', 2, 1.6)
        b = g('brow'); B.add('lidw', tube([q(.180, s*.036, .078 + b*.03), q(.176, s*.082, .088 - b*.01), q(.150, s*.125, .072 - b*.03)], [.016*k*hk, .021*k*hk, .014*k*hk], 8), W_, 4, 1.5)
    o = g('mouth')
    if o: B.add('mouth', ellipsoid(q(.196, 0, -.092), (.022*k*hk, .056*k*hk, .046*k*o*hk), H, nu=12, nv=8), 'umber', 0, 2.2); B.add('mouth_', ellipsoid(q(.206, 0, -.110), (.016*k*hk, .034*k*hk, .018*k*o*hk), H, nu=10, nv=6), 'flame', 2, 2.4)
    elif not chibi: B.add('mouth', tube([q(.205 - 1.5*y*y, y, -.098 + 5.0*y*y) for y in np.linspace(-.066, .066, 9)], [.0115*k*hk]*9, 6), 'umber', 0, 2.6)
    # candles: one, or a crown of five
    crown = [(0, 0, .19, .062, .150)] if not up2 else [(.02, 0, .185, .058, .20)] + [(cos(t)*.135, sin(t)*.140, .145, .042, .12) for t in (-2.45, -.85, .85, 2.45)]
    top = None
    for i, (x, y, zz, r, l) in enumerate(crown):
        c0 = q(x, y, zz - .03); u = unit(H @ V(x*1.2, y*1.2, 1)*1.0 + UP*.8); c1 = c0 + u*l*k*hk
        B.add(f'cdl{i%2}', tube([c0, c0 + (c1 - c0)*.5, c1], [r*1.25*k*hk, r*k*hk, r*.96*k*hk], 12), 'straw', None, 1.2); B.add(f'cdl{i%2}', ellipsoid(c1, (r*.80*k*hk, r*.80*k*hk, .014*k), nu=10, nv=6), 'straw', 4, 1.3)
        B.add('wax_', tube([c1 + V(-r*.6, -r*.75, 0)*k, c1 + V(-r*.7, -r*.95, -l*.55)*k], [.018*k, .025*k], 6), W_, 4, 1.3)
        flame(B, 'fire', c1 + UP*.025*k, r*(1.02 if i else 1.0)*k*hk*g('blaze', 1), (.20 if i else .27)*k*hk*g('blaze', 1), ph + i*1.3, -sw*.16*k, small=chibi); top = c1 + UP*.1*k if i == 0 else top
    # a long red scarf, knitted by one of the village children
    S = rot('z', g('yaw', -34)) @ rot('y', g('lean', 10) + 12); m = k*(1.05 if chibi else 1)
    for i, (r, zz, w) in enumerate(((.235, -.045, .062), (.205, .030, .055))):
        B.add(f'scarf{i}', tube([nk + S @ (V(cos(t)*r + .02, sin(t)*r*1.02, zz + .012*sin(t*3 + i))*m) for t in np.linspace(0, 2*pi, 23)], [(w*m, w*1.05*m)]*23, 10, caps=False), 'coat')
        if not chibi:
            for t in np.linspace(-2.9, .9, 14): c = nk + S @ (V(cos(t)*(r + w*.9) + .02, sin(t)*(r + w*.9)*1.02, zz + .012*sin(t*3 + i))*m); B.add(f'rib{i}', tube([c - UP*.036, c + UP*.036], [.007]*2, 5), 'coat', 2 if i else 1, .8)
    if up2:      # banner cloth over the near shoulder
        def ban(u, v):
            t = v*1.0; r = .56 - .05*t; a = radians(-160 + 96*u); fold = .018*sin(u*14 + ph)*t
            zz = .86 - .20*min(t*4, 1)**1.5 - .92*max(0, t - .12)**1.1 + .05*abs(sin(u*9))*max(0, t - .85)*6
            return at(cos(a)*(r*.80*min(1, .30 + t*4) + fold) + .03, sin(a)*(r*1.08*min(1, .30 + t*4) + fold), zz) + V(-sw*.18*t*t, 0, 0)
        B.add('banner', sheet(ban, 26, 18), 'scarf', None, 1.1); B.add('bhem', sheet(lambda u, v: ban(u, .90 + .08*v) + V(-.004, -.012, 0), 26, 2), 'brass', None, 1.2)
        for u in (.66,): c = ban(u, .52) + V(0, -.03, 0); F_ = V(1, 0, 0); B.add('sig', tube([c + UP*.10*k, c - UP*.09*k], [(.052*k, .01), (.040*k, .01)], 8), 'brass', 3, 1.5); B.add('sig2', ellipsoid(c - V(0, .012, 0), (.022*k, .01, .042*k), nu=8, nv=6), 'flame', 4, 1.8)
    kn = nk + S @ (V(.12, -.215, -.06)*m)
    for i, (l, dx) in enumerate(((.46, -.03), (.34, .075))):
        ax = np.linspace(0, 1, 9); pts = [kn + V(dx*t - sw*.30*t*t, -.05 - .10*sin(min(t*1.6, 1.5)), -l*t + abs(sw)*.10*t*t)*k + V(.012*sin(t*6 + ph), 0, 0) for t in ax]
        B.add(f'tail{i}', tube(pts, [(.026*k, .060*k) for t in ax], 8, up=V(0, 1, 0)), 'coat', None, 1.2); B.add(f'tail{i}', tube(pts[6:8], [(.034*k, .066*k)]*2, 8, up=V(0, 1, 0)), 'linen', 3, 1.4)
        for j in (-1, 0, 1): B.add('fringe', tube([pts[-1] + V(j*.036, 0, 0)*k, pts[-1] + V(j*.044, 0, -.055)*k], [.013*k, .010*k], 6), 'coat', 3, 1.3)
    # the lamp post it pulled up and kept burning
    big = 1.10 if up2 else 1.0; a = radians(g('wr', 84)); W = unit(V(cos(a), g('wy', -.06), sin(a))); ch = at(0, 0, .44); gr = ch + (V(*p.get('hr', (.58, -.24, .02))) + V(.16 if up2 and not chibi else 0, 0, 0)*max(0, 1 - abs(g('wr', 84) - 86)/26))*k; N = unit(V(W[2], 0, -W[0])); two = g('two')
    lo, hi = gr - W*g('lo', .62)*k*big, gr + W*g('hi', .84)*k*big
    B.add('post', tube([lo, hi], [.050*k*big, .038*k*big], 10), 'leather', None, 1.4)
    for t in (.10, .66, .96): c = lo + (hi - lo)*t; B.add('band', tube([c - W*.022*k, c + W*.022*k], [.062*k*big]*2, 10), 'brass', None, 1.6)
    Q = np.stack([N, V(0, 1, 0), W], 1); B.add('clod', flat(lathe([(.001, -.13*k), (.085*k, -.115*k), (.120*k, -.03*k), (.105*k, .045*k), (.045*k, .075*k)], lo, Q, 7)), 'stone', None, 1.4)
    lamps = []
    for s in ((1, -1) if up2 else (1,)):
        Ns = N*s if s > 0 or not chibi else rot('z', g('yaw', -34)) @ V(-.25, -1, 0); tip = hi + Ns*.24*k*big + W*.015*k; B.add('arm_', tube(curve([hi - W*.16*k, hi - W*.03*k + Ns*.08*k, hi + W*.03*k + Ns*.17*k, tip], 8), [.026*k*big]*8, 8), 'brass', None, 1.6)
        lamps.append(lantern(B, tip, -sw*26*s + 4*sin(ph + s), (1.62 if chibi else 1.10)*k*(1 if up2 else big)))
    B.add('fin', lathe([(.04*k, 0), (.055*k, .03*k), (.02*k, .06*k), (.001, .12*k)], hi, Q, 8), 'brass', 3, 1.5)
    for s, h in ((-1, gr), (1, gr + W*g('spread', .30)*k + V(0, .08, 0)*k if two else ch + V(*p.get('hl', (.34, .16, .02)))*k)):
        sh = at(.05, s*.36, .56); el, hand = ik(sh, h, .36*k, .36*k, V(-.35, s*.8, -.7)); n = 'armR' if s < 0 else 'armL'
        B.add(n, limb(sh, el, .150*k, .118*k), W_); B.add(n + 'f', tube([el, el + (hand - el)*.6, hand], [.118*k, .128*k, .112*k], 14), W_)
        for i in range(3): c = el + (hand - el)*(.15 + .33*i); B.add(f'ad{i%2}', tube([c + V(0, -.09*k, 0), c + V(0, -.105, -.11)*k, c + V(0, -.095, -.17 - .03*(i % 2))*k], [.026*k, .030*k, .038*k], 8), W_ if i % 2 else D_)
        for j in range(3): B.add(f'hnd{n}', ellipsoid(hand + (W*(j - 1)*.072 + N*.055 + V(0, -.05, 0))*k if s < 0 or two else hand + V(.05, -.045, (j - 1)*.066)*k, (.075*k, .066*k, .048*k), nu=10, nv=8), D_, None, 1.2)
        B.add(n + 'h', ellipsoid(hand, (.112*k, .100*k, .115*k), nu=14, nv=10), W_)
    if 'smear' in p: a0, a1, r0, r1 = p['smear']; smear(B, ch, a0, a1, r0, r1, ramp='flame')
    return B, lamps[0]

# ---------------------------------------------------------------- Lampwight
def rake(B, c, a0, a1, r, k, n=4, gap=.085):
    """Four thin scratches in the air, one per finger."""
    for j in range(n):
        rr = r - j*gap*k; pts = [c + V(cos(radians(t))*rr, -.30 - .02*j, sin(radians(t))*rr) for t in np.linspace(a0 + j*3, a1 - j*2, 14)]
        for l, w, o in ((2, .024, 0), (4, .012, 4)): B.add('fx', tube(pts[o:], [w*k*(.15 + .85*i/13) for i in range(14)][o:], 6), 'mist', l)

def lampwight(p, chibi=False):
    """Passes for a street lamp until it unfolds."""
    B = Body(); g = lambda k, d=0.0: p.get(k, d); k = .62 if chibi else .93; hk = 1.50 if chibi else 1.06; t_ = 1.45 if chibi else 1.0; ph = g('phase')
    yw = g('yaw', -30); Rz = rot('z', yw); C = Rz @ rot('y', g('lean', 8)); hip = V(g('x'), 0, (.92 + g('z'))*k); up = lambda x, y, z: hip + C @ (V(x, y, z)*k)
    fold = g('fold')      # 1 = the disguise
    # iron legs, one joint more than there should be
    for s, n in ((-1, 'fr'), (1, 'fl')):
        f = p.get(n, (-.10, 0, 0) if s < 0 else (.16, 0, 0)); an = V(g('x') + f[0]*k, s*.10*k, (.10 + f[2])*k); h0 = up(0, s*.060, -.02)
        P = zig(h0, an, (.86 if chibi else .98 if fold < .5 else .90)*k, ts=(.30, .66), sg=(1, -.85), hint=Rz @ V(1, s*.25, 0)); bones(B, 'leg' + n, P, .036*k*t_, .030*k*t_, 'robe', 1.0, jr=1.5 if not chibi else 1.0, jramp='steel' if not chibi else 'robe')
        B.add('foot' + n, lathe([(.040*k, .03*k), (.052*k, .0), (.066*k, -.045*k), (.115*k, -.070*k), (.125*k, -.10*k), (.001, -.10*k)], P[-1], np.eye(3), 12), 'robe', None, 1.3)
        B.add('footr', lathe([(.119*k, -.066*k), (.126*k, -.080*k)], P[-1], np.eye(3), 12), 'steel', None, 1.3)
    # the post
    sp = curve([up(0, 0, -.06), up(-.055*(1 - fold), 0, .24), up(-.04*(1 - fold), 0, .54), up(.02, 0, .80)], 11)
    B.add('spine', tube(sp, [(.052 - .010*i/10)*k*t_ for i in range(11)], 10), 'robe', None, 1.3)
    for i in (0, 3, 8, 10): d = unit(sp[min(i + 1, 10)] - sp[max(i - 1, 0)]); B.add('ring', tube([sp[i] - d*.024*k, sp[i] + d*.024*k], [.070*k*t_]*2, 10), 'steel', None, 1.5)
    for z, r in ((.30, .115), (.41, .140), (.52, .150), (.62, .125)) if not chibi else ((.46, .15),):      # scrollwork that is really ribs
        for s in (-1, 1):
            c = up(-.045*(1 - fold), 0, z); pts = curve([c, c + C @ V(.03, s*r*.95, .015)*k, c + C @ V(.13, s*r, -.02)*k, c + C @ V(.185, s*r*.45, -.055)*k, c + C @ V(.145, s*r*.28, -.025)*k], 11)
            B.add(f'rib{s}', tube(pts, [.0145*k*t_]*11, 6), 'steel', None if s < 0 else 1, 1.7)
    # ladder bar for shoulders
    bar = [up(.0, s*.255, .735) for s in (-1, 1)]; B.add('bar_', tube(bar, [.026*k*t_]*2, 8), 'robe', None, 1.5)
    # arms: four bones each, and then the glass
    for s, key, dflt in ((1, 'hl', (.92, .33)), (-1, 'hr', (.42, .33))):
        sh = bar[0 if s < 0 else 1]; h = p.get(key, dflt); tgt = V(g('x') + h[0]*k, s*(.27 + (h[2] if len(h) > 2 else 0))*k, h[1]*k)
        if chibi: tgt = V(g('x'), 0, 0) + Rz @ V(h[0]*k, s*(.36 + (h[2] if len(h) > 2 else 0))*k, h[1]*k)
        n = 'aR' if s < 0 else 'aL'; P = zig(sh, tgt, g('reach', 2.15 if not chibi else 1.60)*k, ts=(.25, .50, .76), sg=p.get('sg' + n[1], (1.0, -.25, .45)), hint=Rz @ V(*p.get('fold' + n[1], (-1, s*.3, .5) if s < 0 else (1, s*.3, .5))))
        bones(B, n, P, .036*k*t_, .024*k*t_, 'robe', 1.0); B.add(n + 'ball', ellipsoid(sh, (.054*k*t_,)*3, nu=12, nv=8), 'steel', None, 1.5)
        d = p.get('cr' if s < 0 else 'cl', p.get('cr', (.30, -1))); D = V(d[0], 0, d[1]) if not chibi else Rz @ V(d[0], s*.35, d[1])
        claws(B, n, P[-1], D, g('nail', .36), k*(1.25 if chibi else 1), num=4 if not chibi else 3, fan=g('fan', 34 if not chibi else 44), curl=g('curl', 18), side=None if not chibi else unit(Rz @ V(.6, 1, .2)))
    # the lamp
    H = rot('z', g('hyaw', -64)*(1.35 if chibi else 1)) @ rot('y', g('hp', 6)) @ rot('x', g('ht', 0)); nk = sp[-1]; hc = nk + H @ V(.02, 0, .345*hk)*k
    B.add('neck', tube(curve([nk, nk + UP*.05*k, hc - H @ V(0, 0, .28)*k*hk], 5), [.034*k*t_]*5, 8), 'steel', None, 1.3)
    cage(B, 'L', hc, H, k*1.08*hk, 'scream' if g('gape') else 'sleep' if fold else 'stare', g('lit', 1.0), back=chibi, mini=chibi)
    if 'rake' in p: a0, a1, r = p['rake']; rake(B, up(0, 0, .55), a0, a1, r*k, k)
    return B, hc + H @ V(.3, 0, 0)

# ---------------------------------------------------------------- The Borrowed Face
def facewearer(p, chibi=False):
    """A keeper's coat with nobody in it, and four lanterns with the same somebody in each."""
    B = Body(); g = lambda k, d=0.0: p.get(k, d); k = .66 if chibi else 1.0; hk = 1.30 if chibi else 1.0; t_ = 1.3 if chibi else 1.0; ph, sw = g('phase'), g('sway')
    mood = 'stare' if g('wake') else 'sleep'; yw = g('yaw', -34); Rz = rot('z', yw); C = Rz @ rot('y', g('lean', 10)); hip = V(g('x'), 0, (.98 + g('z'))*k); up = lambda x, y, z: hip + C @ (V(x, y, z)*k)
    for s, n in ((-1, 'fr'), (1, 'fl')):
        f = p.get(n, (-.12, 0, 0) if s < 0 else (.20, 0, 0)); an = V(g('x') + f[0]*k, s*.12*k, (.10 + f[2])*k); P = zig(up(0, s*.08, -.05), an, 1.0*k, ts=(.32, .68), sg=(1, -.8), hint=Rz @ V(1, s*.25, 0))
        bones(B, 'leg' + n, P, .040*k*t_, .034*k*t_, 'robe', 1); B.add('foot' + n, lathe([(.042*k, .03*k), (.07*k, -.045*k), (.125*k, -.070*k), (.135*k, -.10*k), (.001, -.10*k)], P[-1], np.eye(3), 12), 'robe', None, 1.3)
    # the coat: the same cut as Wren's, gone the colour of ash
    def skirt(u, v, off=0.0):
        a = 2*pi*(.055 + .89*u) + radians(20); r = (.150 + .235*v**1.15)*k + off; f = 1 + .085*v*sin(a*6 + ph); tear = .085*k*max(0, v - .72)/.28*abs(sin(a*4.3 + .6)); q = Rz @ V(cos(a)*r*f, sin(a)*r*1.12*f, 0)
        return V(hip[0]*(1 - .3*v) + q[0] - sw*v**1.7*.28*k, q[1], hip[2]*(1 - v) + v*(.17*k + tear) + (1 - v)*.05*k + max(0, -sw*cos(a))*v*v*.14*k)
    B.add('skirt', sheet(lambda u, v: skirt(u, v), 60, 16), 'stone'); B.add('lining', sheet(lambda u, v: skirt(u, v*.985, -.014), 60, 16), 'stone', 0)
    B.add('hem', sheet(lambda u, v: skirt(u, .925 + .075*v, .008), 60, 2), 'ash', None, .9)
    B.add('torso', tube([up(0,0,-.05), up(0,0,.13), up(0,0,.38), up(-.01,0,.52), up(0,0,.60)], [(.150*k,.130*k), (.135*k,.115*k), (.205*k,.145*k), (.15*k,.11*k), (.07*k,.07*k)], 20, up=C @ V(1,0,0)), 'stone')
    B.add('belt', tube([up(0,0,-.03), up(0,0,.045)], [(.160*k,.145*k)]*2, 20, up=C @ V(1,0,0)), 'leather'); B.add('buckle', box(up(.145, -.01, .01), (.014*k, .042*k, .036*k), C), 'brass', 3, 1.4)
    for z in (.11, .20, .29): B.add('button', ellipsoid(up(.150, -.045, z), (.019*k,)*3, nu=8, nv=6), 'brass', 3, 1.5)
    def cape(u, v):
        a = 2*pi*(.045 + .91*u); w = (.085 + .235*v**.55)*k; f = 1 + .06*v*sin(a*7 + ph); return hip + C @ V(cos(a)*w*.86*f, sin(a)*w*1.16*f, (.625 - .05*v - .215*v**3)*k) + V(-sw*v*v*.10*k, 0, .035*k*v*abs(sin(a*3.5)))
    B.add('cape', sheet(cape, 48, 10), 'ash'); B.add('capetrim', sheet(lambda u, v: cape(u, .90 + .11*v) + V(0, -.006, 0), 48, 2), 'stone', None, .9)
    nk = up(.02, 0, .60); B.add('scarf', tube([nk + C @ (V(cos(t)*.105, sin(t)*.112, .012*sin(t*2))*k) for t in np.linspace(0, 2*pi, 17)], [(.044*k, .050*k)]*17, 10, caps=False), 'umbra')
    for i, (l, o) in enumerate(((.62, -.06), (.44, .03))):
        ax = np.linspace(0, 1, 10); wd = g('wind', .2); pts = [nk + V(-.10, -.05, 0)*k + V(-(.10 + .85*wd)*l*t, .03 + o*t, -(1 - wd)*l*t*.95 + .035*sin(t*5.5 + ph + i*1.4)*(.3 + wd))*k for t in ax]
        B.add('scarftail', tube(pts, [(.012*k, (.038 + .024*t)*k) for t in ax], 8, up=V(0, 1, 0)), 'umbra')
    # hooked poles in a frame on its back
    lk = (.80 if not chibi else 1.06)*k; Lx = Rz if chibi else np.eye(3)
    poles = p.get('poles') or ([((-.52, .10), 2.36), ((-1.06, -.12), 2.02), ((-1.28, .08), 1.36)] if not chibi else [((-.50, -.66), 1.52), ((-.50, .66), 1.52), ((-.74, .0), 2.02)])
    pk = up(-.16, 0, .30); B.add('pack', box(up(-.165, 0, .36), (.045*k, .15*k, .19*k), C), 'leather', None, 1.1)
    for i, ((x, y), z) in enumerate(poles):
        tip = V(g('x')*k, 0, 0) + Lx @ V(x, y, z)*k + V(sin(radians(g('lean', 10) - 10))*.42*z*k, 0, g('z')*k*.8); s_ = -sw*.14*k + .012*sin(ph + i*2)*k; tip = tip + V(s_, 0, 0)
        out = unit(V(tip[0] - pk[0], tip[1] - pk[1], 0)); el = pk*.42 + tip*.58 + UP*.20*k; pts = curve([pk, el - UP*.02*k, tip - out*.13*k + UP*.12*k, tip - out*.02*k + UP*.10*k, tip + out*.035*k + UP*.02*k, tip], 16)
        B.add(f'pole{i}', tube(pts, [(.026 - .008*j/15)*k*t_ for j in range(16)], 8), 'leather', None, 1.5); B.add('polec', tube([pts[7], pts[8]], [.036*k*t_]*2, 8), 'brass', None, 1.6)
        hang = tip - UP*.06*k; B.add('hook_', loop(tip - UP*.03*k, V(1, 0, 0), UP, .032*k, .012*k*t_, 9), 'brass', 3, 1.7)
        R = rot('y', sw*22 + 5*sin(ph + i*2.2)) @ rot('z', g('hyaw', -50) + (0 if chibi else (-8, -14, -4)[i])) @ rot('y', -11 if chibi else 0) @ rot('x', (7, -6, 9)[i]); c = hang + R @ V(0, 0, -.42)*lk
        cage(B, f'F{i}', c, R, lk, mood, g('lit', 1.0) if not g('flick') else (1.0, .5, .8)[i], trim='brass', back=chibi, mini=chibi)
    # sleeves end at the first elbow; the iron goes on
    glow = None; hands = {}
    for s, key, dflt in ((1, 'hl', (.58, .98)), (-1, 'hr', (-.62, .52))):
        sh = up(0, s*.185, .47); h = p.get(key, dflt); tgt = V(g('x') + h[0]*k, (s*.26 + (h[2] if len(h) > 2 else 0))*k, h[1]*k) if not chibi else V(g('x'), 0, 0) + Rz @ V(h[0]*k, s*(.34 + (h[2] if len(h) > 2 else 0))*k, h[1]*k)
        n = 'aR' if s < 0 else 'aL'; P = zig(sh, tgt, (1.66 if not chibi else 1.25)*k, ts=(.30, .58, .82), sg=(1.0, -.55, .55), hint=Rz @ V(*p.get('fold_' + n, (-1, s*.5, .1)))); hands[s] = P[-1]
        bones(B, n, P, .038*k*t_, .026*k*t_, 'robe', 1); a, b = P[0], P[1]; d = unit(b - a); L = np.linalg.norm(b - a)
        B.add(n + 'slv', tube([a - d*.03*k, a + d*L*.35, a + d*L*.80, a + d*L*1.02], [.080*k, .074*k, .092*k, .104*k], 14), 'stone', None, 1.2); B.add(n + 'cuff', tube([a + d*L*.90, a + d*L*1.05], [.112*k]*2, 14), 'ash', None, 1.3); B.add(n + 'shl', ellipsoid(a, (.088*k,)*3, nu=12, nv=8), 'stone')
        B.add(n + 'cin', ellipsoid(a + d*L*1.05, (.085*k, .085*k, .02*k), np.stack([unit(np.cross(d, V(0, 1, .01))), np.cross(d, unit(np.cross(d, V(0, 1, .01)))), d], 1), nu=12, nv=6), 'ink', 0, 1.1)
        if s < 0 or g('empty'):
            dd = p.get('cr', (.22, -1)); claws(B, n, P[-1], V(dd[0], 0, dd[1]) if not chibi else Rz @ V(dd[0], s*.3, dd[1]), g('nail', .36), k*(1.25 if chibi else 1), num=4 if not chibi else 3, fan=34 if not chibi else 44, side=None if not chibi else unit(Rz @ V(.6, 1, .2)))
        else:
            hd = P[-1]; B.add(n + 'h', ellipsoid(hd, (.046*k,)*3, nu=8, nv=6), 'steel', None, 1.5)
            for j in range(4): B.add(f'{n}g{j%2}', tube([hd + V(-.03 + .02*j, -.04, .03)*k, hd + V(-.02 + .03*j, -.065, -.03)*k, hd + V(-.045 + .03*j, -.05, -.095)*k], [.018*k, .016*k, .006*k], 6), 'mist', 3 if j % 2 else 2, 1.8)
            R = rot('y', g('ls', 0)) @ rot('z', g('lyaw', g('hyaw', -50))) @ rot('y', -11 if chibi else 0); hx = p.get('held', 1.0); c = hd + R @ V(0, 0, -.44)*lk*hx; B.add('hook_', loop(hd - UP*.035*k, V(1, 0, 0), UP, .040*k, .013*k*t_, 11), 'brass', 3, 1.7)
            cage(B, 'H', c, R, lk*hx, p.get('held_mood', 'scream' if g('wake') else 'sleep'), 1.0, trim='brass', back=chibi, mini=chibi); glow = c + V(.25*k, -.2, 0)
            if g('flare'):
                r = g('flare')
                for rr, l, w in ((r, 1, .012), (r*.94, 3, .014)): B.add('fx', loop(c + V(0, .02*l, 0), V(1, 0, 0), UP, rr*k, w, 33), 'flame', l, 1.2)
                for j in range(12): t = j*pi/6 + ph; e = V(cos(t), 0, sin(t)); B.add('ray', tube([c + e*(r + .05)*k, c + e*(r + (.17 if j % 2 else .11))*k], [.016, .005], 5), 'flame', 4 if j % 2 else 2, 1.4)
    # its own head: door open, nobody home
    H = rot('z', g('hyaw', -50)) @ rot('y', g('hp', 14)) @ rot('x', g('ht', -6)); hc = nk + H @ V(.04, 0, .385*hk)*k
    B.add('neck', tube([nk - UP*.05*k, nk + UP*.04*k, hc - H @ V(0, 0, .28)*k*hk], [.040*k*t_]*3, 8), 'steel', None, 1.3); cage(B, 'N', hc, H, k*1.0*hk, None, 0, trim='brass', door=g('door', 118), mini=chibi)
    hq = lambda x, y, z: hc + H @ (V(x, y, z)*k*hk); B.add('wick', tube(curve([hq(.185, .0, -.20), hq(.19, .0, -.13), hq(.19, -.025, -.09)], 5), [.013*k*hk]*5, 6), 'ash', 2, 2.2)
    for i in range(3): B.add('wisp', ellipsoid(hq(.20, -.025 + .022*sin(ph + i*1.9), -.055 + i*.062), ((.018 - .004*i)*k*hk,)*3, nu=8, nv=6), 'gloom', 2 - (i > 1), 2)
    return B, glow

# ---------------------------------------------------------------- Drownling
def weed(B, n, pts, r, ramp='kelp', level=None, w=1.15, up=V(0, 1, 0)):
    """One flat wet ribbon."""
    m = len(pts) - 1; B.add(n, tube(pts, [(r*(1 - .72*(i/m)**2) + .003, .012) for i in range(m + 1)], 6, up=up), ramp, level, w)

def ringmouth(B, c, F, r, k, n=10, gum='plum', turn=0.0):
    """A round lamprey mouth. F: columns out, side, up."""
    q = lambda x, y, z: c + F @ (V(x, y, z)*k); lp = lambda t, rr, x: q(x, cos(t)*rr, sin(t)*rr)
    B.add('gum', tube([lp(t, r, .0) for t in np.linspace(0, 2*pi, 21)], [.032*k]*21, 8, caps=False), gum, None, 1.9)
    B.add('gullet', ellipsoid(q(-.004, 0, 0), (.022*k, r*.96*k, r*.96*k), F, nu=16, nv=10), 'ink', 0, 2.1)
    for i in range(n):
        t = 2*pi*i/n + turn; d = .55*2*pi/n; a, b, e = lp(t - d/2, r*.93, .026), lp(t + d/2, r*.93, .026), lp(t, r*.44, .040)
        B.add('fang', flat(([a, b, e, a + F[:, 0]*.012, b + F[:, 0]*.012], [(0, 1, 2), (3, 4, 2), (2, 1, 0)])), 'bone', 4, 3)

def drownling(p, chibi=False):
    """Drowned, on all fours, with its elbows on the wrong way."""
    B = Body(); g = lambda k, d=0.0: p.get(k, d); k = .70 if chibi else 1.06; t_ = 1.35 if chibi else 1.0; hk = 1.42 if chibi else 1.0; ph, sw = g('phase'), g('sway'); yw = g('yaw', -20)
    Rz = rot('z', yw); C = Rz @ rot('y', g('lean', 6)); ctr = V(g('x'), 0, (.50 + g('z'))*k); at = lambda x, y, z: ctr + C @ (V(x, y, z)*k); ar = g('arch', .10)
    sp = [at(-.50, 0, -.02), at(-.36, 0, .03 + ar*.4), at(-.14, 0, .06 + ar), at(.10, 0, .08 + ar*.7), at(.28, 0, .04), at(.42, 0, -.02 - g('duck')*.5)]; rr = [(.075, .080), (.110, .105), (.100, .078), (.145, .125), (.135, .125), (.070, .070)]
    cs = curve(sp, 16); ri = [tuple((rr[min(int(u), 4)][j]*(1 - (u - min(int(u), 4))) + rr[min(int(u), 4) + 1][j]*(u - min(int(u), 4)))*k*(1.1 if chibi else 1) for j in (0, 1)) for u in np.linspace(0, 5, 16)]
    B.add('body', tube(cs, ri, 16), 'brine')
    for i in range(2, 15, 1 if not chibi else 2):      # a spine you can count
        d = unit(cs[min(i + 1, 15)] - cs[i - 1]); n = unit(np.cross(np.cross(d, UP), d)); B.add('vert', ellipsoid(cs[i] + n*ri[i][0]*.95, ((.026 if i % 2 else .032)*k*t_,)*3, nu=8, nv=6), 'bone', None, 1.4)
    if not chibi:
        for i in (7, 8, 9, 10, 11):      # ribs on the near side
            d = unit(cs[i + 1] - cs[i - 1]); n = unit(np.cross(np.cross(d, UP), d)); s_ = unit(np.cross(d, n)); a_, b_ = ri[i]
            for s in (-1, 1): B.add(f'rib{s}', tube([cs[i] + n*cos(t)*a_*1.03 + s_*s*sin(t)*b_*1.03 - d*.05*t*k for t in np.linspace(.7, 2.5, 8)], [.010*k]*8, 5), 'brine', 4, .95)
    # limbs: joints stand higher than the back
    hands = {}
    for s, key, dflt, root, l1, l2, r in ((1, 'hl', (.62, .30, 0), (.26, .11, .06), .62, .86, .036), (1, 'fl', (-.34, .30, 0), (-.44, .09, .02), .50, .74, .040), (-1, 'fr', (-.66, -.26, 0), (-.44, -.09, .02), .50, .74, .040), (-1, 'hr', (.40, -.30, 0), (.26, -.11, .06), .62, .86, .036)):
        h = p.get(key, dflt); a = at(*root); b = ctr*V(1, 1, 0) + Rz @ (V(h[0], h[1], 0)*k) + UP*(h[2] + .045)*k; arm = key[0] == 'h'
        hint = Rz @ V(*p.get('bend' + key[0], (-.35 if arm else -.2, s*.42, 1))); el, e = ik(a, b, l1*k, l2*k, hint); n = key
        B.add(n, tube([a, a + (el - a)*.35, el], [r*1.35*k*t_, r*1.05*k*t_, r*.80*k*t_], 10), 'brine', None, 1.2); B.add(n + 'l', tube([el, el + (e - el)*.30, e], [r*.78*k*t_, r*.95*k*t_, r*.62*k*t_], 10), 'brine', None, 1.2)
        B.add(n + 'k', ellipsoid(el, (r*1.15*k*t_,)*3, nu=10, nv=8), 'bone', None, 1.5); hands[key] = e
        lift = min(1, max(0, e[2]/k - .06)*4); fw = p.get('reach' + key[1], None); d0 = unit(Rz @ V(1, 0, 0)*(1 - .4*lift) - UP*(.25 + .5*lift)) if fw is None else unit(Rz @ V(fw[0], 0, fw[1]))
        sd = unit(np.cross(UP + V(0, -.3, 0), d0))
        for i in range(4 if not chibi else 3):
            t = (i/(3 if not chibi else 2) - .5)*2; L = (.24 if arm else .18)*k*(1 - .15*abs(t))*(1.2 if chibi else 1); m = e + (d0 + sd*t*.75)*L*.5 + UP*.018*k; f = e + (d0*1.0 + sd*t*.95)*L*1.0
            m[2] = max(m[2], .02*k); f[2] = max(f[2], .010*k); B.add(f'{n}f{i%2}', tube([e, m, f], [.022*k*t_, .019*k*t_, .005], 6), 'bone', None if not chibi else 3, 1.6)
    # head: a mouth under a mop of wrack
    H = rot('z', g('hyaw', -44)*(1.2 if chibi else 1)) @ rot('y', g('hp', 8)) @ rot('x', g('ht', 12)); hd = at(.52, 0, -.03 - g('duck')) + H @ V(.02, 0, 0)*k; q = lambda x, y, z: hd + H @ (V(x, y, z)*k*hk)
    B.add('neck', limb(sp[-1], hd, .062*k*t_, .060*k*t_), 'brine'); B.add('head', ellipsoid(hd, (.165*k*hk, .150*k*hk, .165*k*hk), H), 'brine', 1 if chibi else None)
    op = g('open', 1.0); r = .112*op; ringmouth(B, q(.150 + .02*(op - 1), 0, -.045), H, r, k*hk, 10 if not chibi else 6, turn=ph*.1)
    import random as _r; rn = _r.Random(11); wind = g('wind', 0.0); back = Rz @ V(-1, 0, 0)
    lay = [(a, l, .034 + .012*(i % 3 == 0), 1.06 + .05*(i % 2)) for i, (a, l) in enumerate(((-180, .40), (155, .46), (-155, .44), (128, .40), (-128, .48), (104, .42), (-104, .40), (82, .46), (-82, .50), (64, .40), (-64, .42), (52, .30), (-52, .33)))]
    for i, (a, l, wd, rad) in enumerate(lay):
        a = radians(a); dr = V(cos(a), sin(a), 0); o = q(-.03, 0, .165); sd_ = q(dr[0]*.150*rad - .01, dr[1]*.168*rad, .055); lw = q(dr[0]*.168*rad, dr[1]*.182*rad, -.07)
        ln = l*(1.0 + .15*sin(i*1.7))*(1.0 if not chibi else .75); tip = lw + (-UP*(1 - wind*.85) + back*wind*1.2 + V(.05*sin(ph + i*1.1), 0, 0))*ln*k*hk*.62; mid = (lw + tip)/2 + V(.022*sin(ph*1.0 + i*2.1), 0, .01)*k
        for q_ in (mid, tip): q_[2] = max(q_[2], .012 + .004*(i % 3))
        up_ = unit(np.cross(H @ dr, UP)); weed(B, f'weed{i%4}', curve([o, sd_, lw, mid, tip], 12), wd*k*hk, 'kelp', None, 1.2, up=unit(H @ dr))
        if i % 3 == 1 and not chibi: B.add('bladder', ellipsoid(mid + H @ dr*.012, (.022*k, .022*k, .030*k), nu=8, nv=6), 'kelp', 4, 1.6)
    for y, e, z in ((-.115, -.135, .062), (-.070, -.085, .038), (-.02, -.015, .052), (.035, .045, .034), (.085, .105, .056)):      # fringe down to the lip: no eyes
        weed(B, f'fringe{int(y*200)%2}', curve([q(-.02, y*.3, .172), q(.095, y*.9, .150), q(.168, y, .085 + z*.3), q(.182, e, z + .012 - .10*(op - 1))], 8), .034*k*hk, 'kelp', None, 1.4, up=unit(H @ V(1, 0, .3)))
    B.add('crownw', ellipsoid(q(-.035, 0, .035), (.152*k*hk, .160*k*hk, .146*k*hk), H, cut=(-.2, 1)), 'kelp')
    for i, (x, y, l) in enumerate(((.08, -.12, .26), (-.12, -.09, .30), (-.34, -.09, .22), (-.02, .10, .24))):      # strands snagged along the back
        a = at(x, y*.3, .13 + ar*.8); b = at(x - .02, y*1.25, .07 + ar*.6); weed(B, 'snag', curve([a, b, b - UP*l*.5*k + back*wind*.10, b - UP*l*k*(1 - .6*wind) + back*wind*.28 + V(.02*sin(ph + i), 0, 0)], 8), .030*k, 'kelp', None, 1.2)
    if not chibi and not g('dry'):
        for i, (x, y) in enumerate(((.50, -.16), (.10, -.16), (.62, .04))): t = (ph*.35 + i*.37) % 1.0; c = at(x, y, 0); B.add('drop', ellipsoid(V(c[0], c[1] - .1, max(.03, (.40 - .36*t)*k)), (.011*k, .011*k, .020*k), nu=6, nv=5), 'mist', 3, 2.2)
    if 'rake' in p: a0, a1, r = p['rake']; rake(B, at(.25, 0, .05), a0, a1, r*k, k, 3, .11)
    return B, None

# ---------------------------------------------------------------- Mother Undertow
def anchor(B, c, u, f, k):
    """Rusted anchor. c = its ring, u = down the shank, f = the plane the arms open in."""
    u = unit(u); f = unit(f - u*np.dot(f, u)); n = np.cross(u, f); P = lambda a, b, o=0: c + (u*a + f*b + n*o)*k
    B.add('aring', loop(P(.02, 0), f, u, .046*k, .016*k, 13), 'rust', None, 1.6); B.add('shank', tube([P(.06, 0), P(.30, 0), P(.56, 0)], [.026*k, .030*k, .040*k], 8), 'rust', None, 1.5)
    B.add('stock', tube([P(.12, -.17), P(.12, .17)], [.024*k]*2, 8), 'rust', None, 1.6)
    for s in (-1, 1): B.add('stockb', ellipsoid(P(.12, s*.18), (.032*k,)*3, nu=8, nv=6), 'rust', None, 1.6)
    arc = [P(.60 - .30*(abs(t)**2.0), t*.265) for t in np.linspace(-1, 1, 13)]; B.add('aarm', tube(arc, [(.020 + .026*(1 - abs(t)))*k for t in np.linspace(-1, 1, 13)], 8), 'rust', None, 1.6)
    for s in (-1, 1): B.add('fluke', flat(([P(.20, s*.300), P(.36, s*.185), P(.40, s*.300), P(.20, s*.300, .03), P(.36, s*.185, .03), P(.40, s*.300, .03)], [(0, 1, 2), (5, 4, 3), (0, 2, 5, 3), (0, 3, 4, 1)])), 'rust', 3 if s < 0 else None, 1.7)
    B.add('crownp', ellipsoid(P(.62, 0), (.044*k,)*3, nu=8, nv=6), 'rust', None, 1.5); weed(B, 'aweed', curve([P(.12, .10), P(.12, .10) - UP*.12*k + V(.02, -.04, 0), P(.12, .10) - UP*.26*k + V(-.01, -.04, 0)], 7), .024*k, 'kelp', None, 1.5)

def undertow(p, chibi=False):
    """Something tall that the drowned children carry about under a skirt of nets."""
    B = Body(); g = lambda k, d=0.0: p.get(k, d); k = .72 if chibi else 1.10; t_ = 1.35 if chibi else 1.0; hk = 1.30 if chibi else 1.0; ph, sw = g('phase'), g('sway'); yw = g('yaw', -30); Rz = rot('z', yw); C = Rz @ rot('y', g('lean', 8))
    lift = g('lift', .13); hip = V(g('x'), 0, (1.22 + g('z'))*k); up = lambda x, y, z: hip + C @ (V(x, y, z)*k); wr = (.58 if not chibi else .60)*g('wide', 1)
    pr = [(0, .115), (.10, .165), (.26, .235), (.46, .320), (.66, .420), (.84, .530), (.95, .590), (1.0, wr)]
    def bell(u, v, off=0.0):
        a = 2*pi*u; i = next((j for j in range(len(pr) - 2, -1, -1) if v >= pr[j][0]), 0); t = (v - pr[i][0])/(pr[i+1][0] - pr[i][0]); r = (pr[i][1] + (pr[i+1][1] - pr[i][1])*t)*k + off
        r *= 1 + .030*v*sin(a*5 + ph*.6) + .02*v*sin(a*9 - ph); zb = (lift + .035*sin(a*5 + ph))*k; z = hip[2]*(1 - v) + zb*v
        return V(hip[0]*(1 - .25*v) + cos(a)*r - sw*v**1.6*.26*k, sin(a)*r*.92, z)
    B.add('bell', sheet(bell, 64, 24, wrap=True), 'umbra', None, .9); B.add('inside', sheet(lambda u, v: bell(u, .2 + .79*v, -.02), 40, 10, wrap=True), 'ink', 0)
    N = 9 if chibi else 13; tw = .20
    for fam in (1, -1):      # the net
        for i in range(N):
            pts = [bell((i/N + fam*tw*v + .02*sin(v*5)) % 1.0, .06 + .93*v, .010*k) for v in np.linspace(0, 1, 18)]; B.add(f'net{fam}', tube(pts, [(.0085 if not chibi else .012)]*18, 5), 'kelp', 3 if fam > 0 else 2, .95)
    if not chibi:      # knots, and what the net has caught
        for i, (u, v) in enumerate(((.60, .42), (.72, .58), (.66, .78), (.80, .80), (.55, .66), (.88, .52), (.76, .34), (.94, .74))):
            c = bell(u, v, .022); m = i % 4; nrm = unit(bell(u, v, .1) - bell(u, v))
            if m == 0:
                for j in range(5): a = radians(-60 + 30*j); B.add('shell', tube([c, c + (V(sin(a), 0, -cos(a)))*.070 + nrm*.01], [.008, .017], 6), 'bone', 4 if j % 2 else 3, 1.6)
            elif m == 1: B.add('conch', tube(curve([c, c + V(.035, -.01, -.03), c + V(.05, -.01, -.085)], 6), [.034, .036, .030, .022, .012, .004], 8), 'coat', None, 1.6)
            elif m == 2: B.add('float', ellipsoid(c + nrm*.02, (.040,)*3, nu=10, nv=8), 'amber', None, 1.6)
            else: B.add('mussel', ellipsoid(c + nrm*.01, (.024, .02, .042), rot('y', 25), nu=10, nv=8), 'umbra', None, 1.6)
    B.add('rope', tube([bell(u, .985, .006) for u in np.linspace(0, 1, 49)], [.022*k*t_]*49, 6, caps=False), 'straw', 2, 1.2)
    # small hands, from the inside
    for i, a in enumerate((-166, -134, -101, -70, -38, -6, 40, 110) if not chibi else (-150, -112, -74, -36, 0, 40, 90, 140, 180)):
        u = (a/360) % 1.0; e = bell(u, .99, .0); c = bell(u, .90, .030*k); nrm = unit((e - V(hip[0]*.75, 0, 0))*V(1, 1, 0)); sd = V(-nrm[1], nrm[0], 0); j_ = .012*sin(ph*1.0 + i*2.4)*k; hz = (1.0 + .18*sin(i*1.9))*k*(1.25 if chibi else 1)
        if chibi:
            B.add(f'kid{i%2}', limb(e + nrm*.012 - UP*.03, c + nrm*.010 + UP*.01, .034, .030, 6), 'bone', 3, 1.9)
        else:
            B.add(f'kid{i%2}p', ellipsoid(bell(u, .945, .008*k) + UP*.004, (.012, .112*hz, .064*hz), np.stack([nrm, sd, UP], 1), nu=14, nv=8), 'umbra', 0, 1.3)
            for j in range(4): w = (j - 1.5)*.052*hz; tilt = (j - 1.5)*.010*hz; B.add(f'kid{i%2}f', tube([e + sd*w - nrm*.02 - UP*.012, e + sd*w + nrm*.036 - UP*.006*k, e + sd*(w + tilt) + nrm*.030 + UP*(.064 + .012*(j in (1, 2)))*hz + UP*j_, e + sd*(w + tilt) + nrm*.012 + UP*(.112 + .024*(j in (1, 2)))*hz + UP*j_], [.015*hz, .0165*hz, .0155*hz, .011*hz], 6), 'bone', 4 if j in (1, 2) else 3, 2.4)
        B.add(f'arm_{i%2}', limb(e - nrm*.04*k - UP*.01, V(e[0]*.80 + hip[0]*.2, e[1]*.80, .02*k), .026*k*t_, .030*k*t_, 8), 'bone', 1 if i % 2 else 2, 1.4)
        if i % 2 == 0: ft = V(e[0]*.86 + hip[0]*.14, e[1]*.86, .025*k); B.add('toes', ellipsoid(ft + nrm*.03*k, (.055*k, .045*k, .025*k), nu=8, nv=6), 'bone', 3, 1.5)
    # a gaunt body
    B.add('torso', tube([up(0,0,-.08), up(-.01,0,.06), up(-.01,0,.24), up(.0,0,.40), up(.02,0,.50)], [(.125*k,.105*k), (.095*k,.085*k), (.140*k,.115*k), (.150*k,.095*k), (.055*k,.055*k)], 18, up=C @ V(1,0,0)), 'brine')
    for i in range(3): B.add('shawl', tube([up(cos(t)*(.145 + .03*i), sin(t)*(.185 + .035*i), .40 - .085*i + .02*sin(t*4 + i)) for t in np.linspace(0, 2*pi, 21)], [.012*k*t_]*21, 5, caps=False), 'kelp', 3 if i % 2 else 2, 1.2)
    B.add('waist', tube([up(cos(t)*.125, sin(t)*.140, -.06 + .012*sin(t*3)) for t in np.linspace(0, 2*pi, 19)], [.030*k]*19, 8, caps=False), 'straw', 2, 1.1)
    # arms, much too long
    ch = up(0, 0, .32); hands = {}
    for s, key, dflt in ((1, 'hl', (-.42, .24, -.26)), (-1, 'hr', (.62, -.22, -.10))):
        sh = up(0, s*.165, .40); h = p.get(key, dflt); b = ch + (V(*h) if not chibi else Rz @ V(*h))*k; el, hd = ik(sh, b, .44*k, .46*k, V(-.6, s*.7, -.55) if not chibi else Rz @ V(-.6, s*.8, -.5)); hands[s] = hd; n = 'armR' if s < 0 else 'armL'
        B.add(n, tube([sh, sh + (el - sh)*.4, el], [.056*k*t_, .046*k*t_, .036*k*t_], 10), 'brine', None, 1.2); B.add(n + 'f', tube([el, el + (hd - el)*.35, hd], [.036*k*t_, .044*k*t_, .028*k*t_], 10), 'brine', None, 1.2); B.add(n + 'e', ellipsoid(el, (.044*k*t_,)*3, nu=8, nv=6), 'bone', None, 1.3)
        grab = s < 0 or g('both'); d = unit(hd - el); sd = unit(np.cross(d, V(0, 1, 0)))
        B.add(n + 'h', ellipsoid(hd, (.048*k*t_,)*3, nu=10, nv=8), 'brine', None, 1.4)
        for j in range(4):
            if grab: B.add(f'{n}g{j%2}', tube([hd + (d*.02 + sd*(j - 1.5)*.028)*k, hd + (d*.075 + sd*(j - 1.5)*.030 + V(0, -.05, 0))*k, hd + (d*.03 + sd*(j - 1.5)*.028 + V(0, -.075, 0))*k], [.018*k*t_, .017*k*t_, .010*k], 6), 'bone', 3 if j % 2 else None, 1.6)
            else: t = (j - 1.5)/1.5; m = hd + (d*.10 + sd*t*.072)*k; e = m + (d*.05 - UP*.14 + V(.055*t, 0, 0))*k; B.add(f'{n}g{j%2}', tube([hd, m, e], [.018*k*t_, .016*k*t_, .005], 6), 'bone', 3 if j % 2 else None, 1.6)
    # head: hair, one white eye
    H = rot('z', g('hyaw', -46)) @ rot('y', g('hp', 14)) @ rot('x', g('ht', -6)); nk = up(.02, 0, .50); hc = nk + H @ V(.035, 0, .155)*k*hk; q = lambda x, y, z: hc + H @ (V(x, y, z)*k*hk)
    B.add('neck', limb(nk - C @ V(0, 0, .04)*k, hc - H @ V(.02, 0, .06)*k, .046*k*t_, .046*k*t_), 'brine'); B.add('head', ellipsoid(hc, (.118*k*hk, .108*k*hk, .148*k*hk), H), 'brine', None if not chibi else 3)
    B.add('eye', ellipsoid(q(.112, -.034, -.012), (.016*k*hk, (.030 if not chibi else .042)*k*hk, (.026 if not chibi else .036)*k*hk), H, nu=10, nv=8), 'white', 4, 3); B.add('pup', ellipsoid(q(.126, -.032, -.012), (.010*k*hk, .010*k*hk, .012*k*hk), H, nu=8, nv=6), 'brine', 2, 3.6 if not chibi else .1)
    B.add('gape', ellipsoid(q(.100, -.004, -.092), (.020*k*hk, .026*k*hk, (.024 + .030*g('gape'))*k*hk), H, nu=10, nv=8), 'ink', 0, 2.6)
    B.add('scalp', ellipsoid(q(-.025, 0, .030), (.128*k*hk, .128*k*hk, .142*k*hk), H, cut=(-.25, 1)), 'raven')
    wind = g('wind', 0.0); back = V(-1, 0, 0) if not chibi else Rz @ V(-1, 0, 0)
    strands = [(-168, .86, .046), (165, .90, .046), (-142, .92, .044), (140, .84, .044), (-118, .82, .042), (116, .78, .042), (-96, .74, .040), (92, .70, .040), (-74, .72, .038), (70, .64, .038), (-52, .60, .032), (46, .66, .036), (24, .62, .036), (2, .50, .028)]
    for i, (a, l, wd) in enumerate(strands):
        a = radians(a); dr = V(cos(a), sin(a), 0); o = q(-.02, .010*sin(i), .172); s1 = q(dr[0]*.122, dr[1]*.130, .085); s2 = q(dr[0]*.150, dr[1]*.150, -.05); l = l*(.62 if chibi else 1)
        tip = s2 + (-UP*(1 - .8*wind) + back*wind*1.05)*l*k + V(.030*sin(ph + i*1.3), 0, 0)*k + (H @ dr)*.05*k; mid = s2*.5 + tip*.5 + (H @ dr)*.045*k + V(.02*sin(ph*1.1 + i*2), 0, .02*wind)*k
        weed(B, f'hair{i%4}', curve([o, s1, s2, mid, tip], 14), wd*k*hk*(1.15 if chibi else 1), 'kelp' if i in (3, 6, 11) else 'raven', None, 1.25, up=unit(H @ dr))
    if not chibi:
        for i, (x, y, z) in enumerate(((.05, -.115, .115), (.02, -.02, .175), (.095, .05, .130))):      # shells tangled in the parting
            c = q(x, y, z)
            for j in range(4): a = radians(-50 + 33*j); B.add('comb', tube([c, c + V(sin(a)*.05, -.03, cos(a)*.05)*k], [.007, .013], 5), 'bone', 4 if j % 2 else 3, 1.8)
    # the anchor and its chain
    hr = hands[-1]; an = p.get('an', (.62, -.30, .72)); A = V(g('x'), 0, 0) + (V(*an) if not chibi else Rz @ V(*an))*k; au = p.get('au', (0, 0, -1)); au = V(*au) if not chibi else Rz @ V(*au); af = V(1, .25, 0) if not chibi else Rz @ V(.25, 1, 0)
    anchor(B, A, au, af + V(.001, 0, .3*abs(au[0])), k*g('big', 1.0)*(1.12 if chibi else 1.0)); sag = g('sag', .02); mid = (hr + A)/2 - UP*sag*k + V(*p.get('bow', (0, 0, 0)))*k
    chain(B, curve([hr, mid, A], 14), k*(1.3 if chibi else 1), 'rust' if chibi else 'steel')
    if not g('both') and not chibi: hl = up(-.02, -.14, -.05); chain(B, curve([hr, hr*.6 + hl*.4 - UP*.20*k, hr*.25 + hl*.75 - UP*.18*k, hl], 14), k, 'steel', 'chain2')
    if g('splash'):
        r = g('splash')
        for i in range(9): t = (i - 4)/4; b_ = V(A[0] + au[0]*.5*k + t*.30*r, -.45, .02); B.add('spray', tube([b_, b_ + V(t*.12, 0, .30*(1 - t*t*.7))*r, b_ + V(t*.26, 0, (.44 - .30*t*t)*r)], [.018, .015, .004], 5), 'mist', 4 if i % 2 else 2, 1.6)
    if 'smear' in p: a0, a1, r0, r1 = p['smear']; smear(B, up(0, 0, .40), a0, a1, r0, r1, ramp='mist')
    return B, None

FIGURES = {'pell': pell, 'pell2': lambda p, chibi=False: pell(p, chibi, True), 'dollop': dollop, 'dollop2': lambda p, chibi=False: dollop(p, chibi, True), 'lampwight': lampwight, 'facewearer': facewearer, 'drownling': drownling, 'undertow': undertow}
