"""The great hall, its terrace, the courtyard floor, gate, walls and small stone furniture."""
from arch import *
import shapely
FONT = 'C:/Windows/Fonts/simkai.ttf'; PLAQUE = next((f for f in ('C:/Windows/Fonts/STXINGKA.TTF', 'C:/Windows/Fonts/STKAITI.TTF') if os.path.exists(f)), FONT)
def out(m, name, folder='temple'):
    p = os.path.join(ROOT, 'Art', 'mesh', folder); os.makedirs(p, exist_ok=True); m.save(os.path.join(p, 'SM_' + name + '.mbin')); print(name, sum(len(t) for t in m.t), flush=True)
def lathe(m, o, prof, slot, seg=28, col=(1, 1, 1), lobes=0, amp=0):
    prof = np.array(prof, float); a = np.linspace(0, 2 * np.pi, seg + 1); R = prof[:, 0][:, None] * (1 + (amp * np.abs(np.cos(a * lobes / 2)) if lobes else 0) * np.ones(seg + 1)); V = np.stack([o[0] + R * np.cos(a), o[1] + R * np.sin(a), o[2] + np.repeat(prof[:, 1][:, None], seg + 1, 1)], -1); k = seg + 1
    du = np.gradient(V, axis=1); du[:, 0] = du[:, -1] = V[:, 1] - V[:, -2]; dv = np.gradient(V, axis=0); n = np.cross(du, dv); l = np.linalg.norm(n, axis=2, keepdims=True); n = np.where(l > 1e-9, n / (l + 1e-12), [0, 0, 1.0])
    i, j = np.meshgrid(np.arange(len(prof) - 1), np.arange(seg), indexing='ij'); p = (i * k + j).ravel(); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(prof, axis=0), axis=1))]; uv = np.stack([np.tile(a * prof[:, 0].max(), (len(prof), 1)), np.repeat(s[:, None], k, 1)], -1)
    m.add(V.reshape(-1, 3), np.r_[np.c_[p, p + 1, p + k + 1], np.c_[p, p + k + 1, p + k]], slot, n=n.reshape(-1, 3), uv=uv.reshape(-1, 2), c=np.tile([*col, 1.0], (V.size // 3, 1)))
def glyphs(m, txt, font, h, place, facing, slot):
    """flat lettering; place(x, z) -> world point"""
    for p in shapely.get_parts(text_polys(txt, font, h)):
        for t in shapely.get_parts(shapely.constrained_delaunay_triangles(p)):
            V = np.array([place(x, z) for x, z in np.array(t.exterior.coords)[:3]]); n = np.cross(V[1] - V[0], V[2] - V[0]); m.add(V if n @ np.array(facing, float) > 0 else V[::-1], [[0, 1, 2]], slot)


# ------------------------------------------------------------------------------------------------ hall
PZ = 2.3                       # terrace height
def column(m, x, y, z0, h, r=.34, slot='WoodRed'):
    lathe(m, (x, y, z0), [(r * 1.75, 0), (r * 1.75, .10), (r * 1.55, .16), (r * 1.62, .22), (r * 1.45, .34), (r * 1.12, .40)], 'Stone', 36, (.9, .9, .9), 12, .05)
    H = np.linspace(.38, h, 14); q = (H - .38) / h; k = 1 + .05 * np.sin(q * np.pi) - .10 * q ** 2; lathe(m, (x, y, z0), [(r * a, b) for a, b in zip(k, H)], slot, 28, tint(.8, 1.0))
def lattice(m, p, q, z0, h, open_=0, broken=False):
    """door leaves between two points"""
    p = np.array(p, float); q = np.array(q, float); L = np.linalg.norm(q - p); e = (q - p) / L; w = L / 4
    for i in range(4):
        if broken and i in (1, 2): continue
        ang = open_ * U(.6, 1.2) * (1 if i % 2 else -1); a = p + e * w * i; piv = a if i % 2 == 0 else a + e * w; d = e if i % 2 == 0 else -e; c, s = math.cos(ang), math.sin(ang); dv = np.array([d[0] * c - d[1] * s, d[0] * s + d[1] * c, 0]); nn = np.array([-dv[1], dv[0], 0])
        F = frame((*(piv + dv[:2] * w / 2), z0), dv, nn, (0, 0, 1)); f = lambda cx, cz, sx, sz, sy=.07, col=None: cham(m, np.c_[F[:, :3], xf(F, [(cx, 0, cz)])[0]], (sx, sy, sz), 'WoodRed', .008, col); t = .09
        f(-w / 2 + t / 2 + .01, 0, t, h); f(w / 2 - t / 2 - .01, 0, t, h)
        for z in (0, h * .30, h * .36, h - t): f(0, z, w - .04, t)
        f(0, .08, w - .2, h * .23, .035, (.75, .75, .75)); za, zb = h * .36 + t, h - t; W = w - 2 * t - .02; N = 4; g = W / N; nr = int((zb - za) / g)
        for k in range(1, N): f(-W / 2 + k * g, za, .022, zb - za, .03)
        for k in range(1, nr + 1): f(0, za + k * g, W, .022, .03)
        for a_ in range(N):
            for b_ in range(nr):
                if rng.random() > .8: continue
                r = math.radians(45 if (a_ + b_) % 2 else -45); cc = xf(F, [(-W / 2 + (a_ + .5) * g, 0, za + (b_ + .5) * g)])[0]; x = dv * math.cos(r) + np.array([0, 0, 1]) * math.sin(r); zz = np.cross(x, nn); cham(m, frame(cc - zz * .009, x, nn, zz), (g * 1.25, .024, .018), 'WoodRed', .003)


def hipridge(m, s, sg, w, h, k0, big, end):
    L = s.hipline(sg) + [0, 0, .10]; ridge(m, L, w, h); d = L[0] - L[3]
    for k in range(4): beast(m, L[0] + (L[5] - L[0]) * (k * .19 + .12) + [0, 0, h - .03], d, k0)
    beast(m, L[end] + [0, 0, h], d, big)
def roofs(m, hole):
    A, Bk, z, run = 16.2, 11.6, PZ + 6.55, 4.1
    faces = lambda A, Bk: (((0, -Bk), (1, 0), (0, 1), A), ((0, Bk), (-1, 0), (0, -1), A), ((A, 0), (0, 1), (-1, 0), Bk), ((-A, 0), (0, -1), (1, 0), Bk))
    for o, e, i, h in faces(A, Bk):      # lower skirt roof
        s = Slope(o, e, i, h, run, 2.35, z, run, lift=1.15, out=.55); s.tiles(m, hole); s.deck(m, hole); s.rafters(m, 2.6); hipridge(m, s, 1, .22, .42, .95, 1.8, 6)
    A, Bk, z, rise, hip = 13.4, 8.9, PZ + 11.0, 6.1, 3.4; run = Bk; S = []
    for k, (o, e, i, h) in enumerate(faces(A, Bk)):
        s = Slope(o, e, i, h, run if k < 2 else hip + .8, rise, z, hip if k < 2 else hip + .8, lift=1.25, out=.6, over=.55 if k < 2 else 0, full=run); s.tiles(m, hole); s.deck(m, hole); s.rafters(m, 2.4); S.append(s)
    for s in S[:2]:
        for sg in (1, -1): hipridge(m, s, sg, .24, .46, 1.0, 1.9, 7); q = np.linspace(hip, run - .1, 14); G = s.P(np.full(14, sg * (s.half - hip + .30)), q) + [0, 0, .08]; ridge(m, G, .24, .50); beast(m, G[0] + [0, 0, .5], G[0] - G[2], 2.0)
    zt = z + rise + .05; X = A - hip + .5; ridge(m, [(x, 0, zt + .14 * (abs(x) / X) ** 2) for x in np.linspace(-X, X, 16)], .42, 1.05)
    for sg in (1, -1): ornament(m, (sg * (X - .25), 0, zt + .2), (sg, 0, 0), 2.5)
    for sg in (1, -1):   # gable walls with barge boards
        x = sg * (A - hip - .15); q = np.linspace(hip, run, 16); Q = S[0].P(np.zeros(16), q); zz = Q[:, 2] - .15; yy = Q[:, 1]
        V = [(x, 0, zz[0])] + [(x, a, b) for a, b in zip(yy, zz)] + [(x, -a, b) for a, b in zip(yy[::-1], zz[::-1])]; m.add(V, [[0, i + 1, i + 2] if sg < 0 else [0, i + 2, i + 1] for i in range(len(V) - 2)], 'PlasterRed', uv=[(v[1], v[2]) for v in V], n=np.tile([sg, 0, 0.0], (len(V), 1)))
        for w in (1, -1): [beam(m, (x + sg * .52, a * w, b - .42), (x + sg * .52, c_ * w, d - .42), .07, .46, 'WoodRed', .01) for a, b, c_, d in zip(yy[:-1], zz[:-1], yy[1:], zz[1:])]


def hall():
    m = Mesh()
    H1 = lambda p: 1 - np.sqrt(((p[:, 0] - 7.2) / 2.5) ** 2 + ((p[:, 1] + 4.6) / 2.3) ** 2) * (1 + .35 * fbm2(p[:, 0] * 1.1, p[:, 1] * 1.1, 4))      # collapsed patch of the upper roof
    H2 = lambda p: 1 - np.sqrt(((p[:, 0] + 12.5) / 2.2) ** 2 + ((p[:, 1] + 9.8) / 1.5) ** 2) * (1 + .4 * fbm2(p[:, 0] * 1.3, p[:, 1] * 1.3, 8))
    roofs(m, lambda p: np.where(p[:, 2] > PZ + 10.2, H1(p), H2(p)))
    X = np.array([-13.2, -9.2, -5.4, -1.9, 1.9, 5.4, 9.2, 13.2]); yF, yB = -8.6, 8.6; h = 5.1; yd = -5.2
    for x in X: column(m, x, yF, PZ, h); column(m, x, yB, PZ, h)
    for y in (-4.6, 0, 4.6): column(m, X[0], y, PZ, h); column(m, X[-1], y, PZ, h)
    for x in X[1:-1]: column(m, x, yd, PZ, 10.0, .38); column(m, x, 5.0, PZ, 10.0, .38)
    for y, s in ((yF, -1), (yB, 1)):          # tie beams and the frieze between column heads
        for a, b in zip(X[:-1], X[1:]):
            beam(m, (a + .3, y, PZ + h - .62), (b - .3, y, PZ + h - .62), .26, .46, 'WoodPaint', .03); beam(m, (a + .3, y, PZ + h - 1.12), (b - .3, y, PZ + h - 1.12), .20, .26, 'WoodPaint', .02)
            for sg, x in ((1, a + .34), (-1, b - .34)): [beam(m, (x + sg * k * .13, y, PZ + h - 1.18 - .09 * (5 - k)), (x + sg * (k * .13 + .15), y, PZ + h - 1.18 - .09 * (5 - k)), .09, .09 * (5 - k) + .06, 'WoodGreen', .015) for k in range(5)]
        beam(m, (X[0] - .5, y, PZ + h - .12), (X[-1] + .5, y, PZ + h - .12), .42, .20, 'WoodPaint')
        for x in np.arange(X[0], X[-1] + .01, 1.32): bracket(m, yawM((x, y, PZ + h + .08), 180 if s < 0 else 0))
        beam(m, (X[0] - 1.3, y + s * .95, PZ + h + 1.20), (X[-1] + 1.3, y + s * .95, PZ + h + 1.20), .22, .24, 'WoodRed'); beam(m, (X[0], y, PZ + h + 1.1), (X[-1], y, PZ + h + 1.1), .20, .60, 'WoodRed')
    for x, s in ((X[0], -1), (X[-1], 1)):
        Y = [yF, -4.6, 0, 4.6, yB]; [beam(m, (x, a + .3, PZ + h - .62), (x, b - .3, PZ + h - .62), .26, .46, 'WoodPaint', .03) for a, b in zip(Y[:-1], Y[1:])]
        beam(m, (x, yF - .5, PZ + h - .12), (x, yB + .5, PZ + h - .12), .42, .20, 'WoodPaint'); [bracket(m, yawM((x, y, PZ + h + .08), -90 if s > 0 else 90)) for y in np.arange(yF + 1.32, yB - .5, 1.32)]; beam(m, (x, yF, PZ + h + 1.1), (x, yB, PZ + h + 1.1), .20, .60, 'WoodRed')
    z = PZ + 8.75; ux, uy = 10.9, 6.4         # upper storey body with its own brackets
    for a, b in (((-ux, -uy), (ux, -uy)), ((ux, -uy), (ux, uy)), ((ux, uy), (-ux, uy)), ((-ux, uy), (-ux, -uy))):
        beam(m, (*a, z), (*b, z), .30, .35, 'WoodPaint'); beam(m, (*a, z + .35), (*b, z + .35), .16, .62, 'WoodRed'); beam(m, (*a, z + .97), (*b, z + .97), .36, .18, 'WoodPaint'); beam(m, (*a, z + 1.9), (*b, z + 1.9), .18, .75, 'WoodRed'); L = math.dist(a, b); d = (np.array(b) - a) / L; yaw = math.degrees(math.atan2(d[1], d[0])) + 180
        for t in np.linspace(0, L, round(L / 1.21) + 1): bracket(m, yawM((*(np.array(a) + d * t), z + 1.15), yaw), 3, .92)
    for i, (a, b) in enumerate(zip(X[1:-2], X[2:-1])):   # doors
        beam(m, (a + .3, yd, PZ), (b - .3, yd, PZ), .22, .22, 'WoodRed'); beam(m, (a + .3, yd, PZ + 4.0), (b - .3, yd, PZ + 4.0), .22, .20, 'WoodRed'); lattice(m, (a + .34, yd), (b - .34, yd), PZ + .22, 3.78, {2: 1.2, 1: .3}.get(i, 0), i == 3)
        for xx in np.arange(a + .5, b - .4, .16): cham(m, yawM((xx, yd, PZ + 4.2), 0), (.03, .05, 1.3), 'WoodRed', .004)
        for q in (.32, .64, .96): beam(m, (a + .3, yd, PZ + 4.2 + q), (b - .3, yd, PZ + 4.2 + q), .05, .03, 'WoodRed', .004)
        beam(m, (a, yd, PZ + 5.5), (b, yd, PZ + 5.5), .24, .5, 'WoodPaint')
    for a, b in (((X[0], yF + 3.4), (X[0], yB)), ((X[-1], yF + 3.4), (X[-1], yB)), ((X[0], yB - .1), (X[-1], yB - .1)), ((X[0], yd), (X[1], yd)), ((X[-2], yd), (X[-1], yd))): beam(m, (*a, PZ + .9), (*b, PZ + .9), .5, h - 1.2, 'PlasterRed', .01, (1, 1, 1)); beam(m, (*a, PZ), (*b, PZ), .62, .9, 'Brick', .03, (.8, .8, .8))
    for x in X[1:-1]:                         # interior frame visible through the holes
        for zc in (8.4, 10.4): beam(m, (x, -6.4, PZ + zc), (x, 6.4, PZ + zc), .34, .42, 'WoodDark', .03)
        beam(m, (x, -4.4, PZ + 12.9), (x, 4.4, PZ + 12.9), .30, .40, 'WoodDark'); cham(m, yawM((x, 0, PZ + 13.3), 0), (.3, .3, 3.0), 'WoodDark')
    for y, zc in ((-4.4, 13.4), (4.4, 13.4), (-2, 15.0), (2, 15.0), (0, 16.4)): m.tube([(-10.5, y, PZ + zc - .5), (10.5, y, PZ + zc - .5)], .17, 'WoodDark', 12)
    for k in range(9): x = 5.3 + k * .45; beam(m, (x, -7.0 + U(-.3, .3), PZ + 12.0), (x + U(-.15, .15), -4.4 + U(-1.6, .3), PZ + 13.0 + U(-1.2, 0)), .10, .12, 'WoodDark', .01, None, .02)
    a = -.28; w = 3.9; F = np.array([[1, 0, 0, 0], [0, math.cos(a), math.sin(a), yF - 1.05], [0, -math.sin(a), math.cos(a), PZ + 5.2]]); F[:3, 2] = [0, math.sin(a), math.cos(a)]; F[:3, 1] = [0, math.cos(a), -math.sin(a)]     # name board leaning forward under the eave
    cham(m, F, (w, .12, 1.35), 'WoodDark', .03, (.5, .5, .5))
    for cx, cz, sx, sz in ((0, -.10, w + .3, .18), (0, 1.27, w + .3, .18), (-w / 2 - .06, 0, .18, 1.35), (w / 2 + .06, 0, .18, 1.35)): cham(m, np.c_[F[:, :3], xf(F, [(cx, 0, cz)])[0]], (sx, .20, sz), 'Gold', .04)
    glyphs(m, '觀音禪院', PLAQUE, .84, lambda x, z: xf(F, [(x, -.066, z + .25)])[0], (0, -1, 0), 'Gold'); return m


def slabs(m, x0, y0, x1, y1, z, sx, sy, slot='Stone', gap=.022, th=.16, rough=.008, keep=None, bond=True, tiltk=1.0):
    """individually cut paving stones with worn, slightly uneven tops"""
    r = 0; y = y0
    while y < y1 - .05:
        h = min(sy * U(.92, 1.08), y1 - y); x = x0 - (sx * .5 if bond and r % 2 else 0) - U(0, .2)
        while x < x1 - .05:
            w = sx * U(.8, 1.25); a, b = max(x, x0), min(x + w, x1); x += w
            if b - a < .12 or (keep is not None and not keep((a + b) / 2, y + h / 2)): continue
            n = max(3, int((b - a) / .13)); k = max(3, int(h / .13)); u, v = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(0, 1, k + 1)); X = a + gap / 2 + u * (b - a - gap); Y = y + gap / 2 + v * (h - gap); e = np.minimum(np.minimum(X - a, b - X), np.minimum(Y - y, y + h - Y)) - gap / 2; edge = np.clip(1 - e / .05, 0, 1) ** 2
            s = int(rng.integers(0, 999)); tl = rng.normal(size=2) * .010 * tiltk; Z = z + rng.normal() * .008 * tiltk + (u - .5) * tl[0] + (v - .5) * tl[1] - edge * .022 + rough * fbm2(X * 2.2, Y * 2.2, s % 17) - .030 * np.clip(fbm2(X * .8 + s, Y * .8, 3) - .38, 0, 1) - .02 * np.clip(fbm2(X * 5, Y * 5, 5) - .45, 0, 1)
            V = np.stack([X, Y, Z], -1); i, j = np.meshgrid(np.arange(n), np.arange(k)); p = (j * (n + 1) + i).ravel(); T = np.r_[np.c_[p, p + 1, p + n + 2], np.c_[p, p + n + 2, p + n + 1]]; nn = np.cross(np.gradient(V, axis=1), np.gradient(V, axis=0)); nn /= np.linalg.norm(nn, axis=2, keepdims=True); c = tint(.72, 1.05, .04)
            C = np.tile([*c, 1.0], ((n + 1) * (k + 1), 1)); C[:, :3] *= (1 - .45 * edge.ravel())[:, None]; P = V.reshape(-1, 3); m.add(P, T, slot, n=nn.reshape(-1, 3), uv=P[:, :2] + [U(0, 9), U(0, 9)], c=C)
            R = np.r_[V[0, :], V[1:, -1], V[-1, -2::-1], V[-2:0:-1, 0]]; q = len(R); D = R.copy(); D[:, 2] = z - th; i = np.arange(q); j = (i + 1) % q; m.add(np.r_[R, D], np.r_[np.c_[i, i + q, j + q], np.c_[i, j + q, j]], slot, c=np.tile([c[0] * .5, c[1] * .5, c[2] * .5, 1.0], (2 * q, 1)))
        y += h; r += 1


def baluster(m, a, b, z, fall=0.0, miss=()):
    """carved stone railing between two points"""
    a = np.array(a, float); b = np.array(b, float); L = np.linalg.norm(b - a); n = max(1, round(L / 1.75)); e = (b - a) / L; yaw = math.degrees(math.atan2(e[1], e[0]))
    for i in range(n + 1):
        p = a + (b - a) * i / n; zz = z + fall * i / n
        if i in miss: cham(m, yawM((*p, zz), yaw + U(-4, 4)), (.22, .22, U(.2, .5)), 'Stone', .02, None, .015); continue
        cham(m, yawM((*p, zz), yaw), (.23, .23, 1.02), 'Stone', .025); lathe(m, (*p, zz + 1.0), [(.09, 0), (.125, .03), (.10, .07), (.13, .13), (.14, .21), (.10, .30), (.05, .37), (0, .40)], 'Stone', 16, tint(), 8, .10)
        if i < n and i + 1 not in miss:
            q = a + (b - a) * (i + 1) / n; dz = fall / n; f = lambda t0, t1, h0, h1, w: beam(m, (*(p + (q - p) * t0), zz + dz * t0 + h0), (*(p + (q - p) * t1), zz + dz * t1 + h0), w, h1 - h0, 'Stone')
            f(.07, .93, .80, .94, .16); f(.07, .93, .10, .56, .10); f(.07, .93, .0, .10, .19); [f(t - .045, t + .045, .56, .80, .11) for t in (.28, .5, .72)]


def terrace():
    m = Mesh(); hx, y0, y1 = 18.4, -13.2, 13.4
    for (ax, ay), (bx, by) in (((-hx, y0), (hx, y0)), ((hx, y0), (hx, y1)), ((hx, y1), (-hx, y1)), ((-hx, y1), (-hx, y0))):   # moulded plinth in blocks
        L = math.dist((ax, ay), (bx, by)); e = np.array([bx - ax, by - ay]) / L; nn = np.array([e[1], -e[0]]); yaw = math.degrees(math.atan2(e[1], e[0]))
        for z0, z1, d in ((-.3, .34, .34), (.34, .52, .22), (.52, .66, .10), (.66, 1.50, .0), (1.50, 1.64, .10), (1.64, 1.82, .22), (1.82, 2.12, .32)):
            t = 0
            while t < L - .01:
                w = min(U(1.0, 1.9), L - t); w = L - t if L - t - w < .4 else w; c = np.array([ax, ay]) + e * (t + w / 2) + nn * (d / 2 - .35); cham(m, yawM((*c, z0 + U(-.004, .004)), yaw), (w - .012, .7 + d, z1 - z0), 'Stone', .025, tint(.72, 1.0), .006); t += w
    slabs(m, -hx - .2, y0 - .2, hx + .2, y1 + .2, PZ, 1.15, .72, th=.2); W = 4.6; n = 13; run = .40
    for k in range(n): z = PZ - PZ / n * (k + 1); y = y0 - .34 - run * k; slabs(m, -W, y - run - .03, W, y, z + PZ / n - .006, 1.5, run + .03, th=PZ / n + .1, bond=False)
    for sg in (-1, 1): beam(m, (sg * (W + .35), y0 - .3, PZ - .25), (sg * (W + .35), y0 - .34 - run * n, -.15), .70, .32, 'Stone', .03); baluster(m, (sg * (W + .35), y0 - .45), (sg * (W + .35), y0 - .2 - run * n), PZ + .05, -PZ, (2,) if sg > 0 else ())
    baluster(m, (-hx + .2, y0 + .05), (-W - .7, y0 + .05), PZ, 0, (3, 4)); baluster(m, (W + .7, y0 + .05), (hx - .2, y0 + .05), PZ, 0, (6,)); baluster(m, (hx - .2, y0 + .2), (hx - .2, y1 - .2), PZ, 0, (4, 5, 9)); baluster(m, (-hx + .2, y0 + .2), (-hx + .2, y1 - .2), PZ, 0, (7,)); return m


def court():
    """courtyard: a processional axis of large slabs with smaller stones on either side; the edges dissolve into the forest floor"""
    m = Mesh(); R = lambda x, y: math.hypot(x / 23.0, (y + 2) / 23.0) + .10 * float(fbm2(x * .16, y * .16, 2)) + .06 * float(noise2(x * .9, y * .9, 6)); ax = 2.6
    slabs(m, -ax, -26, ax, 20.6, .02, 1.72, 1.16, th=.25, keep=lambda x, y: R(x, y) < 1.12)
    for sg in (-1, 1): slabs(m, *((ax, -26, ax + .42, 20.6) if sg > 0 else (-ax - .42, -26, -ax, 20.6)), .05, .42, 1.5, th=.25, bond=False, keep=lambda x, y: R(x, y) < 1.1)
    for a, b in ((ax + .42, 25), (-25, -ax - .42)): slabs(m, a, -26, b, 20.6, .0, .92, .60, th=.25, keep=lambda x, y: R(x, y) < 1.0, tiltk=2.0, rough=.014)
    return m


# ------------------------------------------------------------------------------------------------ small things
def lantern():
    m = Mesh(); S = 'Stone'; lathe(m, (0, 0, 0), [(.52, -.2), (.52, .16), (.46, .22), (.40, .24), (.42, .34), (.30, .44), (.20, .50)], S, 48, (1, 1, 1), 8, .10); lathe(m, (0, 0, .5), [(.19, 0), (.165, .10), (.15, .5), (.165, .9), (.20, 1.0)], S, 32); lathe(m, (0, 0, 1.44), [(.16, 0), (.22, .05), (.34, .16), (.40, .26), (.40, .32), (.01, .32)], S, 48, (1, 1, 1), 8, .12)
    for k in range(6): a = math.radians(k * 60 + 30); cham(m, yawM((.27 * math.cos(a), .27 * math.sin(a), 1.76), k * 60 + 30), (.09, .09, .50), S, .015); a = math.radians(k * 60); [cham(m, yawM((.265 * math.cos(a), .265 * math.sin(a), z), k * 60 + 90), (.22, .05, .06), S, .01) for z in (1.76, 2.20)]
    lathe(m, (0, 0, 1.78), [(.07, 0), (.10, .10), (.09, .22), (.03, .30), (.0, .31)], 'Ember', 16); lathe(m, (0, 0, 0), [(.01, 2.26), (.36, 2.26), (.62, 2.30), (.63, 2.35), (.44, 2.46), (.26, 2.62), (.14, 2.76), (.10, 2.80)], S, 48, (1, 1, 1), 6, .10); lathe(m, (0, 0, 2.78), [(.10, 0), (.14, .04), (.10, .09), (.15, .17), (.13, .27), (.05, .36), (0, .42)], S, 24); return m
def censer():
    m = Mesh(); Z = 'Bronze'
    for k in range(3): a = math.radians(k * 120 + 90); d = np.array([math.cos(a), math.sin(a), 0]); m.tube([d * .92, d * .86 + [0, 0, .25], d * .74 + [0, 0, .5], d * .66 + [0, 0, .85]], [.17, .12, .13, .20], Z, 16)
    lathe(m, (0, 0, .62), [(.02, 0), (.45, .02), (.78, .16), (.96, .42), (1.0, .66), (.94, .86), (.84, .96), (.86, 1.02), (1.04, 1.08), (1.06, 1.18), (.94, 1.18), (.86, 1.06), (.80, .98), (.01, .95)], Z, 64); [lathe(m, (0, 0, .62 + z), [(.98, 0), (1.03, .02), (1.03, .05), (.98, .07)], Z, 64) for z in (.44, .74)]
    for k in range(16): a = k * math.pi / 8; m.tube([(.98 * math.cos(a), .98 * math.sin(a), 1.17), (1.035 * math.cos(a), 1.035 * math.sin(a), 1.20)], [.065, .03], Z, 10)
    for sg in (-1, 1): m.tube([(sg * .98, -.18, 1.76), (sg * 1.10, -.20, 2.05), (sg * 1.18, -.17, 2.32), (sg * 1.20, 0, 2.38), (sg * 1.18, .17, 2.32), (sg * 1.10, .20, 2.05), (sg * .98, .18, 1.76)], .055, Z, 12)
    for k in range(26): r, a = .55 * math.sqrt(U(0, 1)), U(0, 6.28); x, y = r * math.cos(a), r * math.sin(a); h = U(.12, .55); q = (x + U(-.03, .03), y + U(-.03, .03)); m.tube([(x, y, 1.55), (*q, 1.58 + h)], .008, 'IncenseRed', 6); m.tube([(*q, 1.58 + h), (*q, 1.60 + h)], .009, 'Ember', 6)
    slabs(m, -1.5, -1.5, 1.5, 1.5, .20, 1.5, .75, th=.3); return m
def stele(brk):
    m = Mesh(); cham(m, yawM((0, 0, -.1), 0), (1.6, .8, .6), 'Stone', .05, None, .01); h = 2.7; w = .56; d = .13
    P = [(-w, .5), (w, .5)] + ([(w, .5 + h * .55), (w * .4, .5 + h * .66), (-.1, .5 + h * .60), (-w, .5 + h * .78)] if brk else [(w, .5 + h)] + [(w * math.cos(t), .5 + h + w * .75 * math.sin(t)) for t in np.linspace(.1, math.pi - .1, 12)] + [(-w, .5 + h)]); F = np.array(P); c = F.mean(0); I = c + (F - c) * .96; k = len(F)
    f = lambda q, y: np.c_[q[:, 0], np.full(len(q), y), q[:, 1]]; N = [(i + 1) % k for i in range(k)]; quad = lambda n: [t for i in range(k) for t in ([i, i + k, N[i] + k], [i, N[i] + k, N[i]])]
    m.add(np.r_[[(c[0], -d, c[1])], f(I, -d)], [[0, i + 1, N[i] + 1] for i in range(k)], 'Stone'); m.add(np.r_[[(c[0], d, c[1])], f(I, d)], [[0, N[i] + 1, i + 1] for i in range(k)], 'Stone')
    for a, b in ((f(F, -d + .03), f(I, -d)), (f(F, d - .03), f(F, -d + .03)), (f(I, d), f(F, d - .03))): m.add(np.r_[a, b], quad(0), 'Stone')
    for i, ch in enumerate('佛' if brk else '黑風山'): zc = 1.3 if brk else .55 + h * .86 - .70 * i - .25; glyphs(m, ch, FONT, .62 if brk else .5, lambda x, z: (x, -d - .004, z + zc), (0, -1, 0), 'Cinnabar')
    return m
def wallrun(L, ruin):
    """courtyard wall with a tiled coping; ruin lowers it with a ragged top"""
    m = Mesh(); H = 2.7; bw, bh, t = .42, .13, .46; top = lambda x: H if not ruin else H * float(np.clip(.62 + .55 * fbm2(x * .35 + ruin, ruin, ruin), .12, 1))
    for r in range(-2, int(H / bh)):
        x = -L / 2 - (bw / 2 if r % 2 else 0)
        while x < L / 2:
            a, b = max(x, -L / 2), min(x + bw, L / 2); x += bw
            if b - a > .06 and (r + 1) * bh < top((a + b) / 2): cham(m, yawM(((a + b) / 2, U(-.008, .008), r * bh), U(-.6, .6)), (b - a - .01, t + U(-.015, .01), bh - .008), 'Brick', .012, tint(.6, 1.0, .05))
    if not ruin:
        beam(m, (-L / 2, 0, .75), (L / 2, 0, .75), t + .05, H - .95, 'PlasterRed', .01, (1, 1, 1))
        for sg in (-1, 1): s = Slope((0, sg * .72), (-1, 0) if sg > 0 else (1, 0), (0, -sg), L / 2, .72, .36, H - .02, 0); s.tiles(m, None, decay=.08); s.deck(m)
        ridge(m, [(-L / 2, 0, H + .34), (0, 0, H + .32), (L / 2, 0, H + .34)], .2, .3)
    else:
        for k in range(int(L * 5)): cham(m, yawM((U(-L / 2, L / 2), rng.normal() * .8, U(-.05, .05)), U(0, 360)), (bw * U(.4, 1), .2 * U(.8, 1.2), bh), 'Brick', .015, tint(.6, 1.0, .05), .012)
    return m
def gate():
    """mountain gate: four stone pillars, three bays, stacked beams and tiled caps"""
    m = Mesh(); X = [-5.2, -2.3, 2.3, 5.2]
    for x, h in zip(X, (5.2, 7.2, 7.2, 5.2)):
        cham(m, yawM((x, 0, -.3), 0), (.62, .62, h + .3), 'Stone', .05, tint(.8, 1), .004)
        for sg in (-1, 1): cham(m, yawM((x, sg * .62, -.3), 0), (.42, .7, 1.8), 'Stone', .08); lathe(m, (x, sg * .62, 1.45), [(.2, 0), (.24, .08), (.2, .2), (.0, .3)], 'Stone', 20)
    for a, b, z in ((0, 1, 3.9), (2, 3, 3.9), (1, 2, 5.6)):
        beam(m, (X[a], 0, z), (X[b], 0, z), .42, .5, 'Stone', .04); beam(m, (X[a] + .3, 0, z + .5), (X[b] - .3, 0, z + .5), .2, .55, 'Stone', .02, (.8, .8, .8)); beam(m, (X[a] - .1, 0, z + 1.05), (X[b] + .1, 0, z + 1.05), .46, .36, 'Stone', .04); c = (X[a] + X[b]) / 2; half = (X[b] - X[a]) / 2 + .75; zz = z + 1.4
        for t in np.arange(-half + .8, half - .7, .74): [bracket(m, yawM((c + t, sg * .05, zz), 0 if sg > 0 else 180), 2, .55) for sg in (-1, 1)]
        for sg in (-1, 1): s = Slope((c, sg * 1.35), (-1, 0) if sg > 0 else (1, 0), (0, -sg), half, 1.35, .85, zz + .55, .9, lift=.55, out=.25, Lc=1.7, over=.2); s.tiles(m, None, decay=.07); s.deck(m)
        ridge(m, [(c + x, 0, zz + 1.40 + .10 * (x / half) ** 2) for x in np.linspace(-half + .8, half - .8, 6)], .24, .5); [ornament(m, (c + sg * (half - .9), 0, zz + 1.42), (sg, 0, 0), 1.0) for sg in (-1, 1)]
    for sg in (-1, 1): glyphs(m, '黑風山', FONT, .42, lambda x, z: (-x * sg, sg * .105, z + 6.16), (0, sg, 0), 'Gold')
    return m
def tumbled(o, yaw, t): F = yawM(o, yaw); F[:3, :3] = F[:3, :3] @ np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]]); return F
def rubble():
    m = Mesh()
    for k in range(46): r = abs(rng.normal()); a = U(0, 6.28); s = U(.08, .42); cham(m, tumbled((r * math.cos(a), r * math.sin(a), max(0, .42 - r * .3) * U(0, 1)), U(0, 360), U(-.5, .5)), (s * U(.8, 1.8), s, s * U(.5, 1)), 'Stone' if k % 3 else 'Brick', .02, None, s * .06)
    M = np.array([tumbled((*(rng.normal(size=2) * 1.1), U(.02, .22)), U(0, 360), U(-1, 1)) for _ in range(60)]); stamp(m, BARREL, M, 'RoofTile', rng.uniform(.6, 1, (60, 3))); return m
def candles():
    m = Mesh()
    for k in range(15): r, a = .32 * math.sqrt(U(0, 1)), U(0, 6.28); x, y = r * math.cos(a), r * math.sin(a) * .7; h = U(.05, .26); w = U(.018, .034); lathe(m, (x, y, 0), [(w * 1.7, 0), (w * 1.3, .015), (w, .03), (w * .98, h), (w * .6, h + .004), (.001, h - .004)], 'Wax', 14); m.tube([(x, y, h), (x, y, h + .012)], .002, 'WoodDark', 4); lathe(m, (x, y, h + .012), [(0.001, 0), (.0075, .010), (.008, .018), (.004, .036), (0, .052)], 'Flame', 10)
    return m
def ribbon():
    """red prayer cloths tied to a rope. vertex colour: R = distance from the knot, G = random"""
    m = Mesh(); L = 9.0; t = np.linspace(0, 1, 40); m.tube(np.c_[(t - .5) * L, 0 * t, -5.2 * t * (1 - t)], .014, 'Rope', 6); recolor(m, 0, (0, .5, 1))
    for k in range(26):
        q = (k + U(.1, .9)) / 26; p = np.array([(q - .5) * L, 0, -5.2 * q * (1 - q)]); w = U(.05, .11); h = U(.5, 1.5); r = 12; v = np.linspace(0, 1, r + 1); an = U(-.6, .6); ax = np.array([math.cos(an), math.sin(an), 0]); C = p + np.c_[U(-.2, .2) * v ** 2, .06 * np.sin(v * 7 + U(0, 6)) * v, -v * h]
        V = np.r_[C - ax * w, C + ax * w]; T = [z for i in range(r) for z in ([i, i + 1, i + r + 2], [i, i + r + 2, i + r + 1])]; m.add(V, T, 'Cloth', n=np.tile(np.cross(ax, [0, 0, 1]), (len(V), 1)), uv=np.c_[np.r_[0 * v, 0 * v + 1], np.tile(v, 2)], c=np.c_[np.tile(v ** 1.2, 2), np.full(2 * r + 2, U(0, 1)), np.full(2 * r + 2, U(.5, 1)), np.ones(2 * r + 2)])
    return m


if __name__ == '__main__':
    J = {'Hall': hall, 'Terrace': terrace, 'Court': court, 'Lantern': lantern, 'Censer': censer, 'SteleA': lambda: stele(False), 'SteleB': lambda: stele(True), 'WallA': lambda: wallrun(8, 0), 'WallB': lambda: wallrun(8, 3), 'WallC': lambda: wallrun(8, 11), 'Gate': gate, 'RubbleA': rubble, 'RubbleB': rubble, 'Candles': candles, 'RibbonA': ribbon, 'RibbonB': ribbon}
    for n in sys.argv[1:] or J: out(J[n](), n)
