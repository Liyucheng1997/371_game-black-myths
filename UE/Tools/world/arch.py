"""Chinese timber architecture as real geometry: chamfered blocks, bracket sets, rafters and individually laid roof tiles."""
from kit import *

rng = np.random.default_rng(7)
def U(a, b): return float(rng.uniform(a, b))
def tint(lo=.82, hi=1.08, warm=.03): k = U(lo, hi); w = U(-warm, warm); return (min(1, k * (1 + w)), min(1, k), min(1, k * (1 - w)))


def noise2(x, y, seed=0):
    """value noise, vectorised, about -1..1"""
    x = np.asarray(x, float); y = np.asarray(y, float); xi = np.floor(x); yi = np.floor(y); f = x - xi; g = y - yi; f = f * f * (3 - 2 * f); g = g * g * (3 - 2 * g)
    h = lambda a, b: np.modf(np.abs(np.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453))[0]
    return ((h(xi, yi) * (1 - f) + h(xi + 1, yi) * f) * (1 - g) + (h(xi, yi + 1) * (1 - f) + h(xi + 1, yi + 1) * f) * g) * 2 - 1
def fbm2(x, y, seed=0, o=4): return sum(noise2(np.asarray(x) * 2 ** i, np.asarray(y) * 2 ** i, seed + i) * .5 ** i for i in range(o)) / 1.8


def frame(o, x, y, z): return np.array([[x[i], y[i], z[i], o[i]] for i in range(3)], float)
def yawM(o, deg, s=1.0): a = math.radians(deg); c, n = math.cos(a) * s, math.sin(a) * s; return np.array([[c, -n, 0, o[0]], [n, c, 0, o[1]], [0, 0, s, o[2]]], float)
def xf(M, P): P = np.asarray(P, float); return P @ M[:3, :3].T + M[:3, 3]


_CH = {}
def cham(m, M, size, slot, c=.02, col=None, wob=0.0, uvo=None):
    """box with chamfered edges centred on x,y with its base at z=0, in frame M (3x4)"""
    hx, hy, h = size[0] / 2, size[1] / 2, size[2]; c = min(c, hx * .6, hy * .6, h * .4)
    if 'T' not in _CH:
        from scipy.spatial import ConvexHull
        P = []; s = [(a, b, d) for d in (0, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for a, b, d in s: e = 2 * d - 1; P += [(a * .8, b * .8, e), (a, b * .8, e * .8), (a * .8, b, e * .8)]
        P = np.array(P, float); H = ConvexHull(P); T = []
        for t, eq in zip(H.simplices, H.equations): n = np.cross(P[t[1]] - P[t[0]], P[t[2]] - P[t[0]]); T.append(t if n @ eq[:3] > 0 else t[::-1])
        _CH['T'] = np.array(T)
    V = []
    for d in (0, 1):
        for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            z = h * d; q = c * (1 - 2 * d); V += [(a * (hx - c), b * (hy - c), z), (a * hx, b * (hy - c), z + q), (a * (hx - c), b * hy, z + q)]
    V = np.array(V)
    if wob: V = V + rng.normal(size=(8, 3)).repeat(3, 0) * wob
    T = _CH['T']; L = V[T.ravel()]; t = np.arange(len(L)).reshape(-1, 3); n = np.cross(L[t[:, 1]] - L[t[:, 0]], L[t[:, 2]] - L[t[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; n = n.repeat(3, 0)
    a = np.abs(n); o = np.array(uvo if uvo is not None else (U(0, 40), U(0, 40))); longx = hx > h / 2 and hx > hy
    if longx: uv = np.where((a[:, 2:3] > .6), L[:, [1, 0]], np.where(a[:, 0:1] > .6, L[:, [1, 2]], L[:, [2, 0]]))
    else: uv = np.where((a[:, 2:3] > .6), L[:, [0, 1]], np.where(a[:, 0:1] > .6, L[:, [1, 2]], L[:, [0, 2]]))
    m.add(xf(M, L), t, slot, n=n @ M[:3, :3].T / np.linalg.norm(M[:3, 0]), uv=uv + o, c=np.tile([*(col or tint()), 1.0], (len(L), 1)))
def beam(m, p, q, w, h, slot, c=.02, col=None, wob=0.0):
    """rectangular member from p to q (centre of its base line)"""
    p = np.array(p, float); q = np.array(q, float); L = np.linalg.norm(q - p); x = (q - p) / L; y = np.cross([0, 0, 1.0], x); y = y / np.linalg.norm(y) if np.linalg.norm(y) > 1e-6 else np.array([0, 1.0, 0]); z = np.cross(x, y)
    cham(m, frame((p + q) / 2, x, y, z), (L, w, h), slot, c, col, wob)


def stamp(m, tpl, M, slot, cols):
    """copies one template (v,n,uv,t) to N frames M[N,3,4] with N colours"""
    v, n, uv, t = tpl; N = len(M); k = len(v)
    if N == 0: return
    V = np.einsum('nij,kj->nki', M[:, :, :3], v) + M[:, None, :, 3]; Nn = np.einsum('nij,kj->nki', M[:, :, :3], n); Nn /= np.linalg.norm(Nn, axis=2, keepdims=True) + 1e-9
    off = rng.uniform(0, 30, (N, 1, 2)); T = (t[None] + np.arange(N)[:, None, None] * k).reshape(-1, 3)
    m.add(V.reshape(-1, 3), T, slot, n=Nn.reshape(-1, 3), uv=(uv[None] + off).reshape(-1, 2), c=np.repeat(np.c_[cols, np.ones(N)], k, axis=0))


def grid_tpl(f, nu, nv):
    """template from a parametric patch f(u,v)->xyz with u,v in 0..1"""
    u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1)); u = u.ravel(); v = v.ravel(); e = 1e-4
    P = f(u, v); du = f(u + e, v) - f(u - e, v); dv = f(u, np.minimum(v + e, 1)) - f(u, np.maximum(v - e, 0)); n = np.cross(du, dv); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    i, j = np.meshgrid(np.arange(nu), np.arange(nv)); p = (j * (nu + 1) + i).ravel(); return P, n, np.c_[u * .3, v * .4], np.r_[np.c_[p, p + 1, p + nu + 2], np.c_[p, p + nu + 2, p + nu + 1]]
def merge_tpl(*L):
    V, N, Q, T = [], [], [], []; k = 0
    for v, n, q, t in L: V.append(v); N.append(n); Q.append(q); T.append(t + k); k += len(v)
    return np.concatenate(V), np.concatenate(N), np.concatenate(Q), np.concatenate(T)
def facing(t, d):
    """flips a template so that its summed normal points along d"""
    v, n, q, T = t; f = np.cross(v[T[:, 1]] - v[T[:, 0]], v[T[:, 2]] - v[T[:, 0]]).sum(0)
    if f @ np.array(d, float) < 0: T = T[:, ::-1]; n = -n
    return v, n, q, T


TL = .37; TS = .27; RB = .082
def _barrel():
    r = lambda v: RB * (1.0 - .10 * v)
    top = facing(grid_tpl(lambda u, v: np.c_[r(v) * -np.cos(np.pi * u), v * TL * 1.08, r(v) * np.sin(np.pi * u) + .012 + (1 - v) * .016], 8, 1), (0, 0, 1))
    return merge_tpl(top, facing(grid_tpl(lambda u, v: np.c_[(r(0) - v * .018) * -np.cos(np.pi * u), 0 * v, (r(0) - v * .018) * np.sin(np.pi * u) + .028], 8, 1), (0, -1, 0)))
def _pan():
    w = TS * .56; c = lambda u: -.035 * np.cos((u - .5) * np.pi)
    top = facing(grid_tpl(lambda u, v: np.c_[(u - .5) * 2 * w, v * TL * 1.12, c(u) + .010 + (1 - v) * .020], 6, 1), (0, 0, 1))
    return merge_tpl(top, facing(grid_tpl(lambda u, v: np.c_[(u - .5) * 2 * w, 0 * v, c(u) + .030 - v * .022], 6, 1), (0, -1, 0)))
def _disc():
    prof = np.array([(0.002, .030), (.022, .026), (.030, .012), (.058, .012), (.066, .026), (.084, .024), (.088, 0)])
    def f(u, v):
        s = np.clip(v, 0, 1) * (len(prof) - 1); i = np.clip(s.astype(int), 0, len(prof) - 2); w = (s - i)[:, None]; P = prof[i] * (1 - w) + prof[i + 1] * w; a = u * 2 * np.pi; return np.c_[P[:, 0] * np.cos(a), -P[:, 1], P[:, 0] * np.sin(a) + .02]
    return facing(grid_tpl(f, 16, len(prof) - 1), (0, -1, 0))
def _drip():
    w = TS * .5
    return facing(grid_tpl(lambda u, v: np.c_[(u - .5) * 2 * w, -.012 - .01 * v, .012 - v * (.035 + .085 * np.clip(1 - np.abs((u - .5) * 2), 0, 1) ** .7)], 8, 2), (0, -1, 0))
BARREL, PAN, DISC, DRIP = _barrel(), _pan(), _disc(), _drip()


class Slope:
    """One roof face. o = eave mid point (x,y), e = direction along the eave, i = inward direction, half = half eave length,
    run = horizontal depth covered, full = depth over which the curve reaches `rise`, hip = how far the ends follow the 45 degree hip."""
    def __init__(s, o, e, i, half, run, rise, z0, hip, sweep=1.9, lift=.95, out=.45, Lc=5.5, over=0.0, full=None):
        s.o = np.array(o, float); s.e = np.array(e, float); s.i = np.array(i, float); s.half = half; s.run = run; s.full = full or run; s.rise = rise; s.z0 = z0; s.hip = hip; s.sw = sweep; s.lift = lift; s.out = out; s.Lc = Lc; s.over = over
    def width(s, d): d = np.asarray(d, float); return s.half - np.minimum(d, s.hip) + np.where(d >= s.hip, s.over, 0)
    def P(s, u, d):
        u = np.asarray(u, float); d = np.asarray(d, float); t = np.clip(d / s.full, 0, 1.05); z = s.z0 + s.rise * (.50 * t + .50 * t ** s.sw)
        k = np.clip(1 - (s.half - np.abs(u)) / s.Lc, 0, 1.2) ** 2.3 * np.clip(1 - d / (s.hip + .01), 0, 1) ** 1.2 if s.hip > 0 else 0 * u
        q = -k * s.out; uu = u + np.sign(u) * k * s.out; x = s.o[0] + s.e[0] * uu + s.i[0] * (d + q); y = s.o[1] + s.e[1] * uu + s.i[1] * (d + q); return np.stack([x, y, z + k * s.lift], -1)
    def frames(s, u, d, dl):
        a = s.P(u, d); b = s.P(u, d + dl); y = b - a; y /= np.linalg.norm(y, axis=-1, keepdims=True); x = s.P(u + .05, d) - s.P(u - .05, d); x /= np.linalg.norm(x, axis=-1, keepdims=True); z = np.cross(x, y); z *= np.sign(z[:, 2:3]); z /= np.linalg.norm(z, axis=-1, keepdims=True); x = np.cross(y, z); return np.stack([x, y, z, a], -1)
    def tiles(s, m, hole=None, slot='RoofTile', decay=.03):
        nc = int((s.half + s.over) / TS) * 2; us = (np.arange(nc) - (nc - 1) / 2) * TS; nr = int(s.run / TL) + 1; Uu, D = np.meshgrid(us, np.arange(nr) * TL + .02, indexing='ij'); Uu = Uu.ravel(); D = D.ravel()
        for tpl, off, kind in ((BARREL, 0, 0), (PAN, TS / 2, 1)):
            u = Uu + off; ok = (np.abs(u) < s.width(D + TL * .5) - (.02 if kind == 0 else 0)) & (D < s.run); uu, dd = u[ok], D[ok]; a = s.P(uu, dd); sag = fbm2(a[:, 0] * .35, a[:, 1] * .35 + a[:, 2] * .3, 5) * .05
            lost = rng.random(len(uu)) < decay * (.4 if kind else 1) * (1 + 2.2 * np.clip(fbm2(a[:, 0] * .5 + 3, a[:, 1] * .5, 9), 0, 1))
            if hole is not None: lost |= hole(a) > (.0 if kind == 0 else .12)
            uu, dd, sag = uu[~lost], dd[~lost], sag[~lost]; F = s.frames(uu, dd, TL); n = len(uu)
            j = rng.normal(size=(n, 3)) * [.010, .012, .004]; slip = (rng.random(n) < .03) * rng.uniform(.03, .16, n); F[:, :, 3] += F[:, :, 0] * j[:, :1] + F[:, :, 1] * (j[:, 1:2] - slip[:, None]) + F[:, :, 2] * (j[:, 2:3] + sag[:, None] + .05)
            r = rng.normal(size=n) * .035; c, q = np.cos(r)[:, None], np.sin(r)[:, None]; x, y = F[:, :, 0].copy(), F[:, :, 1].copy(); F[:, :, 0] = x * c + y * q; F[:, :, 1] = y * c - x * q
            b = rng.uniform(.62, 1.0, n) * (1 + .22 * fbm2(uu * .4, dd * .4, 3)); w = rng.uniform(-.05, .05, n); C = np.clip(np.c_[b * (1 + w), b, b * (1 - w * .6)], 0, 1); stamp(m, tpl, F, slot, C)
            e = dd < TL * .5; stamp(m, DISC if kind == 0 else DRIP, F[e], slot, C[e])
    def deck(s, m, hole=None, slot='WoodDark', th=.09):
        nu = max(8, int(s.half / .30)); nd = max(4, int(s.run / .30)); u, d = np.meshgrid(np.linspace(-1, 1, nu * 2 + 1), np.linspace(0, 1, nd + 1)); D = d * s.run; P = s.P(u * s.width(D), D)
        i, j = np.meshgrid(np.arange(nu * 2), np.arange(nd)); p = (j * (nu * 2 + 1) + i).ravel(); q = np.c_[p, p + 1, p + nu * 2 + 2, p + nu * 2 + 1]; V = P.reshape(-1, 3)
        if hole is not None: q = q[hole(V[q].mean(1)) < .28]
        T = np.r_[q[:, [0, 1, 2]], q[:, [0, 2, 3]]]; uv = np.c_[(u * s.half).ravel(), D.ravel()]; n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]).sum(0)
        if n[2] < 0: T = T[:, ::-1]
        m.add(V + [0, 0, .015], T, slot, uv=uv, c=np.full((len(V), 4), .8)); m.add(V - [0, 0, th], T[:, ::-1], slot, uv=uv, c=np.full((len(V), 4), .75))
        for a, b in zip(P[0][:-1], P[0][1:]): beam(m, a - [0, 0, th + .05], b - [0, 0, th + .05], .07, th + .06, 'WoodRed', .008, (.8, .8, .8))
    def rafters(s, m, reach, sp=.26):
        """round rafters with square flying rafters above them, seen from below the eave"""
        for u in np.arange(-s.half + .25, s.half - .2, sp):
            lim = min(reach, max(.4, s.half - abs(u) - .1)) if s.hip > 0 else reach
            if lim > .9: n0 = len(m.c); m.tube([s.P(u, .55) - [0, 0, .24], s.P(u, lim) - [0, 0, .24]], .055, 'WoodRed', 8); recolor(m, n0, U(.7, 1))
            beam(m, s.P(u, .10) - [0, 0, .20], s.P(u, min(lim, 1.5)) - [0, 0, .20], .075, .085, 'WoodGreen', .006, (U(.7, 1),) * 3)
    def hipline(s, sg, n=14): d = np.linspace(-.05, s.hip, n); return s.P(sg * (s.half - np.clip(d, 0, None)), d)
def recolor(m, n0, k):
    for i in range(n0, len(m.c)): m.c[i] = np.tile([*(k if hasattr(k, '__len__') else (k, k, k)), 1.0], (len(m.c[i]), 1))


def ridge(m, L, w, h, slot='RoofStone'):
    """ridge built from courses along a polyline"""
    L = np.asarray(L, float)
    for a, b in zip(L[:-1], L[1:]):
        b2 = b + (b - a) / np.linalg.norm(b - a) * .01
        for ww, z0, z1 in ((w * 1.35, 0, h * .16), (w * .82, h * .16, h * .55), (w * 1.12, h * .55, h * .68), (w * .74, h * .68, h * .90)): beam(m, a + [0, 0, z0], b2 + [0, 0, z0], ww, z1 - z0, slot, .012, tint(.75, 1.0))
    n0 = len(m.c); m.tube(L + [0, 0, h * .88], w * .42, slot, 10); recolor(m, n0, .85)


def bracket(m, M, tiers=3, s=1.0):
    """dougong: cap block, projecting arms and cross arms. local +y points outwards, z up"""
    def bx(x, y, z, sz, slot='WoodGreen'): N = M.copy(); N[:3, 3] = xf(M, [(x * s, y * s, z * s)])[0]; cham(m, N, (sz[0] * s, sz[1] * s, sz[2] * s), slot, .012 * s, tint(.7, 1.0))
    def dou(x, y, z, k=1.0): bx(x, y, z, (.17 * k, .17 * k, .05), 'WoodBlue'); bx(x, y, z + .05, (.22 * k, .22 * k, .075), 'WoodBlue')
    bx(0, 0, 0, (.30, .30, .08), 'WoodBlue'); bx(0, 0, .08, (.38, .38, .12), 'WoodBlue'); z = .20
    for t in range(tiers):
        y = .30 * (t + 1); bx(0, y / 2 - .05, z, (.11, y + .30, .17)); bx(0, 0, z, (.72 + .28 * (t % 2), .11, .15)); bx(0, y + .16, z - .03, (.095, .20, .10), 'WoodRed'); dou(0, y, z + .17)
        for q in range(max(0, t - 1), t + 1): yy = .30 * (q + 1); sm = (t - q) % 2 == 0; bx(0, yy, z + .295, (.66 if sm else .92, .10, .14)); [dou(x, yy, z + .435, .8) for x in ((-.27, .27) if sm else (-.40, .40))]
        for x in (-.30, .30): dou(x, 0, z + .15, .8)
        z += .295


def ornament(m, base, dirx, h=1.7, slot='RoofStone'):
    """chiwen: the curling fish dragon that bites the end of the main ridge"""
    d = np.array(dirx, float); y = np.cross([0, 0, 1.0], d); base = np.array(base, float); s = h / 1.7; Z = np.array([0, 0, 1.0]); f = lambda a, b, c=0: base + (d * a + Z * b + y * c) * s
    t = np.linspace(0, 1, 30); th = -.6 + 4.6 * t ** 1.15; R = .62 * (1 - .62 * t); cx = .05 - .30 * (1 - t) + R * np.sin(th) * .75; cz = .55 + .95 * t - R * np.cos(th) * .55; r = .30 * (1 - t) ** .7 + .045
    P = np.array([f(a, b) for a, b in zip(cx, cz)]); m.tube(P, r * s, slot, 14)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); N = np.cross(T, y)
    for k in range(2, 28): beam(m, P[k] + N[k] * r[k] * s * .7, P[k] + N[k] * (r[k] + .13 + .05 * (k % 2)) * s + T[k] * .08 * s, .06 * s, .07 * s, slot, .01)
    cham(m, frame(f(-.36, .0), d, y, Z), (.72 * s, .44 * s, .30 * s), slot, .06 * s); cham(m, frame(f(-.42, .44), d, y, Z), (.78 * s, .40 * s, .20 * s), slot, .07 * s)
    for c in (-1, 1): m.tube([f(-.25, .60, .14 * c), f(-.38, .95, .24 * c), f(-.22, 1.22, .28 * c)], [.06 * s, .04 * s, .012 * s], slot, 8); m.tube([f(-.52, .55, .19 * c), f(-.60, .60, .20 * c)], [.075 * s, .03 * s], slot, 10)
def beast(m, p, d, s, slot='RoofStone'):
    """small seated ridge animal"""
    d = np.array(d, float); d[2] = 0; d /= np.linalg.norm(d); p = np.array(p, float); z = np.array([0, 0, 1.0]); f = lambda a, b: p + (d * a + z * b) * s
    for L, R in (([f(-.06, 0), f(-.03, .14), f(.05, .27), f(.12, .33), f(.17, .31)], [.09, .085, .06, .05, .02]), ([f(.06, 0), f(.05, .2)], [.03, .035]), ([f(.02, .30), f(0, .42)], [.03, .004]), ([f(-.10, 0), f(-.17, .12), f(-.10, .24)], [.03, .03, .006])): m.tube(L, np.array(R) * s, slot, 8)
