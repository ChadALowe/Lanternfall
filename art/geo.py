"""Small mesh toolkit: every shape is (verts Nx3, faces list)."""
import numpy as np
from math import cos, sin, pi, radians

def V(*a): return np.array(a, float)
def unit(v):
    n = np.linalg.norm(v); return v / n if n > 1e-9 else V(0, 0, 1)
def rot(axis, deg):
    a = radians(deg); c, s = cos(a), sin(a)
    if axis == 'x': return np.array([[1,0,0],[0,c,-s],[0,s,c]], float)
    if axis == 'y': return np.array([[c,0,s],[0,1,0],[-s,0,c]], float)
    return np.array([[c,-s,0],[s,c,0],[0,0,1]], float)

def ellipsoid(c, r, R=np.eye(3), nu=20, nv=14, cut=None):
    """cut=(lo,hi) keeps only the latitude band in unit z."""
    lo, hi = cut or (-1, 1)
    vs, fs = [], []
    a0, a1 = np.arcsin(lo), np.arcsin(hi)
    for j in range(nv + 1):
        t = a0 + (a1 - a0) * j / nv
        for i in range(nu):
            p = 2 * pi * i / nu
            vs.append(V(cos(t) * cos(p), cos(t) * sin(p), sin(t)) * V(*r))
    for j in range(nv):
        for i in range(nu):
            k = (i + 1) % nu
            fs.append((j*nu+i, j*nu+k, (j+1)*nu+k, (j+1)*nu+i))
    return np.array(vs) @ R.T + c, fs

def tube(pts, radii, seg=12, flat=None, up=V(0, 1, 0), caps=True):
    """Sweep along pts. radii: float or (a,b) per point; flat=(a,b) scales all."""
    P = [np.array(p, float) for p in pts]; n = len(P)
    vs, fs = [], []
    side = None
    for i in range(n):
        d = unit(P[min(i+1, n-1)] - P[max(i-1, 0)])
        if side is None:
            s = np.cross(d, up)
            side = unit(s) if np.linalg.norm(s) > 1e-3 else V(1, 0, 0)
        side = unit(side - d * np.dot(side, d)); other = np.cross(d, side)
        r = radii[i]; a, b = r if isinstance(r, (tuple, list)) else (r, r)
        if flat: a, b = a * flat[0], b * flat[1]
        for k in range(seg):
            t = 2 * pi * k / seg
            vs.append(P[i] + side * cos(t) * a + other * sin(t) * b)
    for i in range(n - 1):
        for k in range(seg):
            m = (k + 1) % seg
            fs.append((i*seg+k, i*seg+m, (i+1)*seg+m, (i+1)*seg+k))
    if caps:
        fs.append(tuple(range(seg))[::-1]); fs.append(tuple((n-1)*seg + k for k in range(seg)))
    return np.array(vs), fs

def limb(a, b, ra, rb, seg=12):
    """Capsule with rounded ends."""
    a, b = np.array(a, float), np.array(b, float); d = unit(b - a)
    pts, rs = [], []
    for t in (-1, -.7, -.3): pts.append(a + d * ra * t); rs.append(ra * max(.12, (1 - t*t) ** .5))
    pts += [a, a + (b - a) * .5, b]; rs += [ra, (ra + rb) / 2, rb]
    for t in (.3, .7, 1): pts.append(b + d * rb * t); rs.append(rb * max(.12, (1 - t*t) ** .5))
    return tube(pts, rs, seg)

def curve(pts, n=10):
    """Catmull-Rom through pts."""
    P = [np.array(p, float) for p in pts]; P = [2*P[0]-P[1]] + P + [2*P[-1]-P[-2]]
    out = []; segs = len(P) - 3
    for i in range(n):
        u = i / (n - 1) * segs; k = min(int(u), segs - 1); t = u - k
        a, b, c, d = P[k:k+4]
        out.append(.5 * ((2*b) + (c-a)*t + (2*a-5*b+4*c-d)*t*t + (3*b-a-3*c+d)*t**3))
    return out

def sheet(fn, nu, nv, thick=0.0, wrap=False):
    """Surface from fn(u,v) with u,v in 0..1."""
    vs = [fn(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + (0 if wrap else 1))]
    w = nu + (0 if wrap else 1); fs = []
    for j in range(nv):
        for i in range(nu):
            k = (i + 1) % w
            fs.append((j*w+i, j*w+k, (j+1)*w+k, (j+1)*w+i))
    return np.array(vs), fs

def lathe(profile, c=V(0,0,0), R=np.eye(3), seg=20):
    vs, fs = [], []; n = len(profile)
    for r, z in profile:
        for k in range(seg):
            t = 2*pi*k/seg; vs.append(V(r*cos(t), r*sin(t), z))
    for i in range(n-1):
        for k in range(seg):
            m = (k+1) % seg; fs.append((i*seg+k, i*seg+m, (i+1)*seg+m, (i+1)*seg+k))
    return np.array(vs) @ R.T + c, fs

def box(c, r, R=np.eye(3)):
    s = [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]
    return np.array(s, float) * V(*r) @ R.T + c, [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]

def ik(a, target, l1, l2, hint):
    """Two-bone reach. Returns the middle joint and the reachable end."""
    d = target - a; L = np.linalg.norm(d); L2 = min(L, (l1 + l2) * .999); u = unit(d)
    x = (l1*l1 - l2*l2 + L2*L2) / (2*L2); h = max(l1*l1 - x*x, 0) ** .5
    n = unit(hint - u * np.dot(hint, u))
    return a + u*x + n*h, a + u*L2
