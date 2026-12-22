"""Terrain, far peaks, fallen leaves and the placement list of the Black Wind Mountain scene (x east, y north, metres)."""
from arch import *
from gen_temple import out, lathe, U
import json
R = np.random.default_rng(21)
HALL = (0, 34); BUD = np.array([-78.0, 128.0]); BUDZ = 31.0


def sm(a, b, t): t = np.clip((t - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def height(x, y):
    """ground level; the courtyard and the hall stand on a cut terrace"""
    x = np.asarray(x, float); y = np.asarray(y, float)
    d = np.maximum(np.maximum(np.abs(x) - 27, y - 52), -27 - y); f = sm(0, 26, d)
    h = 2.6 * fbm2(x * .022, y * .022, 3) * f + .55 * fbm2(x * .09, y * .09, 4) * f
    h = h + sm(30, 120, np.abs(x)) * 13 + sm(50, 150, y) * 15 - sm(28, 90, -y) * (1 - sm(12, 70, np.abs(x))) * 11 + sm(60, 200, -y) * 10       # slopes: valley to the south
    r = np.hypot(x, y - 20); h = h + sm(170, 420, r) * 40 * (.55 + .8 * fbm2(x * .006, y * .006, 8))
    p = np.abs(x) - 3.0 - 1.2 * noise2(y * .1, 0, 3); h = h - .25 * (1 - sm(0, 2.5, p)) * sm(28, 34, -y)
    return h + (.05 * fbm2(x * .7, y * .7, 5) - .05) * sm(-9, 3, d) - .10 * (1 - sm(0, 3, d + 6))
def grid(m, x0, y0, x1, y1, st, hole=None, slot='Ground', skirt=0):
    nx = int((x1 - x0) / st); ny = int((y1 - y0) / st); X, Y = np.meshgrid(np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1)); Z = height(X, Y); e = .5; dx = (height(X + e, Y) - height(X - e, Y)); dy = (height(X, Y + e) - height(X, Y - e)); n = np.stack([-dx, -dy, np.full_like(dx, 2 * e)], -1); n /= np.linalg.norm(n, axis=2, keepdims=True)
    i, j = np.meshgrid(np.arange(nx), np.arange(ny)); p = (j * (nx + 1) + i).ravel(); T = np.r_[np.c_[p, p + 1, p + nx + 2], np.c_[p, p + nx + 2, p + nx + 1]]; V = np.stack([X, Y, Z - skirt], -1).reshape(-1, 3)
    if hole: c = V[T].mean(1); T = T[~((c[:, 0] > hole[0]) & (c[:, 0] < hole[2]) & (c[:, 1] > hole[1]) & (c[:, 1] < hole[3]))]
    slope = 1 - n[..., 2]; rock = np.clip(slope * 5 - .55 + .5 * fbm2(X * .1, Y * .1, 2), 0, 1); d = np.maximum(np.maximum(np.abs(X) - 27, Y - 52), -27 - Y); path = (1 - sm(1.5, 4.5, np.abs(X) + 1.2 * noise2(Y * .12, X * .12, 5))) * sm(25, 29, -Y); moss = np.clip(.35 + .9 * fbm2(X * .07, Y * .07, 6), 0, 1); C = np.stack([np.clip(1 - rock, 0, 1), moss, rock, np.clip(path + (d < 0) * .55, 0, 1)], -1).reshape(-1, 4)
    m.add(V, T, slot, n=n.reshape(-1, 3), uv=V[:, :2], c=C)
def terrain():
    m = Mesh(); grid(m, -70, -70, 70, 90, .25); out(m, 'GroundNear', 'world')
    m = Mesh(); grid(m, -260, -260, 260, 300, 1.0, (-69.5, -69.5, 69.5, 89.5), skirt=.03); out(m, 'GroundMid', 'world')
def peaks():
    """steep far mountains, layered so that the mist can separate them"""
    m = Mesh()
    for k in range(34):
        a = U(0, 6.28); r = U(420, 1500); w = U(70, 170) * (r / 700) ** .5; h = U(150, 420) * (r / 900) ** .6; cx, cy = r * math.cos(a), r * math.sin(a) + 40
        if cy < -200 and abs(cx) < 200: continue
        n, q = 120, 70; A, Q = np.meshgrid(np.linspace(0, 2 * np.pi, n + 1), np.linspace(0, 1, q + 1)); nz = lambda f, s: fbm2(np.cos(A) * f + s + Q * 1.5, np.sin(A) * f + Q * f * 1.6, k % 13, 5); rr = w * ((1 - Q) ** .62 * (1 + .42 * nz(1.7, 3)) + .10 * nz(5, 7) * (1 - Q)); Z = h * Q ** .92 * (1 + .1 * nz(2, 1)) - 30; V = np.stack([cx + rr * np.cos(A), cy + rr * np.sin(A), Z], -1); V[:, -1] = V[:, 0]
        nn = np.cross(np.gradient(V, axis=1), np.gradient(V, axis=0)); nn /= np.linalg.norm(nn, axis=2, keepdims=True) + 1e-9; i, j = np.meshgrid(np.arange(n), np.arange(q)); p = (j * (n + 1) + i).ravel(); m.add(V.reshape(-1, 3), np.r_[np.c_[p, p + 1, p + n + 2], np.c_[p, p + n + 2, p + n + 1]], 'Peak', n=nn.reshape(-1, 3), uv=V.reshape(-1, 3)[:, :2] * .05)
    out(m, 'Peaks', 'world')
def leaves():
    """patches of individual curled leaves"""
    for s, cnt, rad in (('A', 90, 1.5), ('B', 45, 1.2), ('C', 170, 1.3)):
        m = Mesh(); u = np.linspace(-1, 1, 7); v = np.linspace(-1, 1, 5); Uu, Vv = np.meshgrid(u, v); w = np.clip(1 - np.abs(Uu) ** 2.2, 0, 1) ** .8
        for k in range(cnt):
            L = U(.035, .075); cu = U(.1, .9); cv = U(-.5, .7); tw = U(-.5, .5); X = Uu * L; Y = Vv * w * L * U(.38, .55); Z = L * (cu * (Uu ** 2) * .45 + cv * (Vv * w) ** 2 * .35 + tw * Uu * Vv * w * .4); P = np.stack([X, Y, Z], -1).reshape(-1, 3); a = U(0, 6.28); t = U(-.35, .35) if U(0, 1) < .8 else U(-1.2, 1.2); M = tumb(a, t); r = rad * math.sqrt(U(0, 1)) * (1 if s != 'C' else U(.3, 1)); b = U(0, 6.28)
            P = P @ M.T; P = P - [0, 0, P[:, 2].min()] + [r * math.cos(b), r * math.sin(b), .004 + (.05 * U(0, 1) if s == 'C' else 0)]; i, j = np.meshgrid(np.arange(6), np.arange(4)); p = (j * 7 + i).ravel(); T = np.r_[np.c_[p, p + 1, p + 8], np.c_[p, p + 8, p + 7]]; g = U(0, 1); col = np.c_[np.zeros(35), np.full(35, g), np.full(35, U(.55, 1)), np.ones(35)]; e1 = P[T[:, 1]] - P[T[:, 0]]; e2 = P[T[:, 2]] - P[T[:, 0]]; fn = np.cross(e1, e2).sum(0); fn = fn / np.linalg.norm(fn); m.add(P, T, 'DryLeaf', n=np.tile(fn, (35, 1)), uv=np.c_[(Uu.ravel() + 1) / 2, (Vv.ravel() + 1) / 2], c=col)
        out(m, 'Leaves' + s, 'world')
def tumb(a, t): c, s = math.cos(a), math.sin(a); d, e = math.cos(t), math.sin(t); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, d, -e], [0, e, d]])


# ------------------------------------------------------------------------------------------------ placement
class Lay:
    def __init__(s): s.d = {}
    def add(s, mesh, x, y, z=None, yaw=0, sc=1.0, pitch=0, roll=0, sink=0): s.d.setdefault(mesh, []).append([round(float(q), 3) for q in (x, y, (float(height(x, y)) if z is None else z) - sink, yaw, sc, pitch, roll)])
def scatter(n, inside, minr, rmax, seed, center=(0, 10)):
    """dart throwing with a grid"""
    g = np.random.default_rng(seed); P = []; cell = {}; tries = 0
    while len(P) < n and tries < n * 40:
        tries += 1; a = g.uniform(0, 2 * np.pi); r = rmax * math.sqrt(g.uniform(0, 1)); x, y = center[0] + r * math.cos(a), center[1] + r * math.sin(a)
        if not inside(x, y): continue
        k = (int(x // minr), int(y // minr))
        if any((x - q[0]) ** 2 + (y - q[1]) ** 2 < minr ** 2 for i in (-1, 0, 1) for j in (-1, 0, 1) for q in cell.get((k[0] + i, k[1] + j), ())): continue
        cell.setdefault(k, []).append((x, y)); P.append((x, y))
    return P
def box(x, y, x0, y0, x1, y1): return x0 < x < x1 and y0 < y < y1
def layout():
    L = Lay(); T = 'temple/SM_'; W = 'world/SM_'; H = 'ph/SM_'
    for n in ('Hall', 'Terrace'): L.add(T + n, *HALL, 0)
    L.add(T + 'Court', 0, 0, 0); L.add(W + 'GroundNear', 0, 0, 0); L.add(W + 'GroundMid', 0, 0, 0); L.add(W + 'Peaks', 0, 0, 0)
    face = math.degrees(math.atan2(0 - BUD[1], 0 - BUD[0])) + 90; L.add(T + 'Buddha', *BUD, BUDZ, face); L.add(T + 'Gate', 0, -29.5, -.05)
    L.add(T + 'Censer', 0, 12.0, .02)
    for x, y, rl in ((-12.8, 10.5, 0), (12.8, 10.5, 0), (-13.2, -.5, 0), (13.2, -.5, 0), (-12.6, -11.5, 0), (12.9, -11.5, 4), (-6.6, 14.6, 0), (6.6, 14.6, 0), (-4.6, -24.5, 0), (4.6, -24.5, 0), (-4.4, -40, 0), (4.4, -46, 3)): L.add(T + 'Lantern', x, y, None, U(0, 60), 1.0, 0, rl, .05)
    L.add(T + 'Lantern', 15.6, -7.2, .32, 30, 1, 0, 96)                                   # one has fallen
    L.add(T + 'SteleA', -17.5, 5.5, None, -62 + 90, 1.25, 0, 3, .1); L.add(T + 'SteleB', 18.0, 4.5, None, 60 - 90, 1.25, 2, -4, .15); L.add(T + 'SteleA', -9, -35.5, None, 15, 1.1, -3, 2, .1)
    for s in (-1, 1):
        for i, y in enumerate((-24, -16, -8, 0, 8, 16)): k = ('A', 'B', 'A', 'C', 'B', 'A')[i] if s < 0 else ('A', 'A', 'C', 'B', 'A', 'B')[i]; L.add(T + 'Wall' + k, s * 26.5, y, None if k != 'A' else -.02, 90, 1, 0, 0, .08)
        for i, x in enumerate((10.2, 18.2)): k = ('A', 'B')[i] if s < 0 else ('A', 'C')[i]; L.add(T + 'Wall' + k, s * x, -29.0, -.05, 0)
    for x, y in ((-11.5, 23.6), (8.4, 19.2), (22.5, 3), (-22.8, -7.5), (22, -18), (-24, 12), (16, 21)): L.add(T + 'Rubble' + ('A' if x > 0 else 'B'), x, y, None, U(0, 360), U(.8, 1.3), 0, 0, .05)
    for x, y, z in ((-2.6, 14.0, .15), (2.7, 13.8, .15), (-1.7, 10.4, .03), (1.5, 10.2, .03), (-17.0, 4.0, .02), (-16.4, 4.7, .02), (3.2, 19.6, 1.75), (-3.3, 18.4, 1.40), (-5.5, 22.3, 2.3), (5.4, 22.5, 2.3), (-2.1, 27.5, 2.3), (2.0, 27.3, 2.3), (0, 30.5, 2.3), (-.8, 31, 2.3), (1.0, 31.2, 2.3)): L.add(T + 'Candles', x, y, z, U(0, 360), U(1.1, 1.6))
    # old trees that lean over the court
    big = ((H + 'island_tree_01', -20.5, 15.5, 40, 3.7), (H + 'island_tree_02', 21.5, 13.0, 200, 4.0), (H + 'island_tree_02', -22.5, -14, 10, 3.4), (H + 'island_tree_01', 23.5, -21.5, 120, 3.3), (H + 'jacaranda_tree', -47, 22, 20, 1.0), (H + 'jacaranda_tree', 38, 38, 150, 1.25), (H + 'island_tree_01', 8.5, -41, 250, 3.0), (H + 'jacaranda_tree', -17, -50, 90, .95))
    for n, x, y, a, s in big: L.add(n, x, y, None, a, s, 0, 0, .3)
    for x0, y0, z0, x1, y1, z1, k in ((-19.5, 12, 6.2, -11.5, 20.3, 6.0, 'A'), (20.5, 10, 6.5, 12.0, 20.3, 6.3, 'B'), (-21, -12, 6.0, -20, -3, 5.6, 'B'), (-5.2, -28.9, 4.6, -13, -24, 5.0, 'A'), (5.2, -28.9, 4.6, 14.0, -25, 5.2, 'B')): L.add(T + 'Ribbon' + k, (x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2, math.degrees(math.atan2(y1 - y0, x1 - x0)), math.hypot(x1 - x0, y1 - y0) / 9.0)
    busy = lambda x, y, e=0: box(x, y, -27 - e, -30 - e, 27 + e, 50 + e) or (abs(x) < 5.5 + e and y < -25)
    clear = lambda x, y: math.hypot(x - BUD[0] - (y - BUD[1]) * -.45, y - BUD[1]) < 0
    view = lambda x, y: abs(math.atan2(x, y + 22) - math.atan2(BUD[0], BUD[1] + 22)) < .19 and y > 26                          # keep the line of sight to the statue open
    F = scatter(360, lambda x, y: not busy(x, y, 4) and not view(x, y) and math.hypot(x - BUD[0], y - BUD[1]) > 26, 4.6, 150, 1)
    for i, (x, y) in enumerate(F): k = ('a', 'b', 'c', 'b', 'c')[i % 5]; L.add(H + 'fir_tree_01_' + k, x, y, None, U(0, 360), U(1.25, 2.0) * (1.0 if k == 'a' else 1.25), U(-2.5, 2.5), U(-2.5, 2.5), .25)
    for i, (x, y) in enumerate(scatter(110, lambda x, y: not busy(x, y, 2) and not view(x, y), 5.0, 95, 2)): L.add(H + 'fir_sapling_medium_' + 'abc'[i % 3], x, y, None, U(0, 360), U(.5, 1.15), 0, 0, .1)
    for i, (x, y) in enumerate(scatter(170, lambda x, y: not busy(x, y, -1.5), 2.2, 60, 3)): L.add(H + ('fir_sapling_', 'pine_sapling_small_')[i % 2] + 'abc'[i % 3], x, y, None, U(0, 360), U(.9, 1.9))
    edge = lambda x, y: max(abs(x) - 0, 0)
    court = lambda x, y: math.hypot(x / 23.0, (y + 2) / 23.0) + .10 * float(fbm2(x * .16, y * .16, 2)); hallbox = lambda x, y: box(x, y, -19.4, 14.4, 19.4, 48.5) and not (y < 20.3 and abs(x) > 5.6)
    for i, (x, y) in enumerate(scatter(1500, lambda x, y: court(x, y) > 1.02 and not hallbox(x, y) and abs(x) > (2.6 if y < -26 else 0), .75, 52, 4)): k = i % 9; L.add(H + (('fern_02_' + 'abcd'[i % 4]) if k < 5 else 'shrub_02_' + 'abcd'[i % 4] if k < 7 else 'shrub_03_' + 'abcd'[i % 4]), x, y, None, U(0, 360), U(.9, 1.7) if k < 5 else U(.55, 1.1) if k < 7 else U(1.2, 2.2), 0, 0, .02 if k < 5 or k > 6 else -.1)
    g = np.random.default_rng(5); n = 0
    while n < 30000:                                                                     # grass thins out over the paving
        x, y = g.uniform(-58, 58), g.uniform(-62, 56); c = court(x, y)
        if hallbox(x, y) or (y < -26 and abs(x) < 2.2): continue
        if g.uniform() > (sm(.88, 1.12, c) * (.25 + .9 * max(0, float(fbm2(x * .14, y * .14, 9)) + .35)) if math.hypot(x, y) < 40 else .35): continue
        k = int(g.integers(0, 10)); L.add(H + ('grass_medium_02_' + 'bcdee'[k % 5] if k < 6 else 'grass_medium_01_' + ('large_a', 'mid_a', 'large_b', 'tall_a')[k - 6]), x, y, None, g.uniform(0, 360), g.uniform(.9, 1.9) * (1.0 if c > 1 else .7), g.uniform(-8, 8), g.uniform(-8, 8), .01); n += 1
    for i in range(900):                                                                 # tufts in the joints
        x, y = g.uniform(-22, 22), g.uniform(-24, 14)
        if .35 < court(x, y) < .95 and g.uniform() < .55 * court(x, y) ** 2: L.add(H + 'grass_medium_01_' + ('small_a', 'small_b', 'mid_b', 'mid_c')[i % 4], x, y, -.03, g.uniform(0, 360), g.uniform(.7, 1.3))
    for i in range(1100):
        x, y = g.uniform(-30, 30), g.uniform(-42, 20); c = court(x, y); near = min(math.hypot(x - q[1], y - q[2]) for q in big)
        if hallbox(x, y): continue
        if g.uniform() < .22 + .5 * math.exp(-(near / 9) ** 2) + .4 * sm(.75, 1.0, c): L.add(W + 'Leaves' + 'ABC'[(i % 3) if c > .8 or near < 9 else i % 2], x, y, .035 if c < 1 else None, g.uniform(0, 360), g.uniform(.9, 1.5))
    for i in range(120):
        x, y = g.uniform(-18, 18), g.uniform(20.9, 29); L.add(W + 'Leaves' + 'AB'[i % 2], x, y, 2.31, g.uniform(0, 360), g.uniform(.9, 1.4)) if g.uniform() < .5 else None
    rocks = [H + 'rock_moss_set_01_rock0%d' % i for i in range(1, 7)] + [H + 'rock_moss_set_02_rock%s' % i for i in ('07', '08', '09', '10', '11', '12', '13')] + [H + 'boulder_01']
    for i, (x, y) in enumerate(scatter(230, lambda x, y: not box(x, y, -23, -27, 23, 50) and abs(x) > 3.4, 2.6, 85, 6)): L.add(rocks[i % len(rocks)], x, y, None, U(0, 360), U(.35, 1.7) * (1 if math.hypot(x, y) < 45 else 1.7), 0, 0, .15)
    for n, x, y, a, s in (('dead_tree_trunk_02', -19.5, -21, 40, 1.5), ('dead_tree_trunk', 20.5, -9, 100, 1.8), ('tree_stump_01', -23.5, 1, 0, 1.2), ('tree_stump_02', 24, -3, 50, 1.2), ('root_cluster_01', -30, 8, 90, 1.4), ('single_root', -18.2, 13.8, 0, 1.8), ('single_root', 19.0, 12, 180, 1.8), ('tree_stump_02', -7, -44, 0, 1.3), ('dead_tree_trunk_02', 9.5, -52, 160, 1.6), ('pine_roots_a', 4, -36, 80, 1.3), ('pine_roots_b', -3.5, -48, 100, 1.4)): L.add(H + n, x, y, None, a, s, 0, 0, .02)
    for i in range(160): x, y = g.uniform(-50, 50), g.uniform(-60, 55); (L.add(H + 'dry_branches_medium_01_' + 'abc'[i % 3], x, y, None, g.uniform(0, 360), g.uniform(.9, 1.6)) if not hallbox(x, y) and court(x, y) > .8 else None)
    # cliffs: a scanned wall wraps the statue and the back of the valley
    d = -BUD / np.linalg.norm(BUD); s_ = np.array([-d[1], d[0]]); yw = face
    for u, b, z, sc, n, a in ((-40, -18, 14, 4.6, 'mountainside', 14), (42, -19, 12, 4.6, 'mountainside', -16), (-74, -4, 12, 4.4, 'mountainside', 30), (78, -4, 10, 4.4, 'mountainside', -34), (0, -34, 20, 6.4, 'mountainside', 0), (-30, -30, 48, 4.2, 'mountainside', 10), (32, -30, 46, 4.2, 'mountainside', -12), (-24, 6, 4, 4.0, 'rock_face_02', 10), (26, 7, 3, 3.4, 'rock_face_01', -20)): p = BUD + s_ * u + d * b; L.add(H + n, p[0], p[1], z - 6, yw + a, sc)
    for x, y, z, a, s, n in ((20, 150, 12, 180 + 172, 3.4, 'coastal_cliff_04'), (130, 105, 14, 180 + 125, 3.4, 'coastal_cliff_04'), (-170, 40, 12, 80, 3.2, 'coastal_cliff_04'), (40, 172, 44, 180 + 168, 3.2, 'coastal_cliff_01'), (-150, 150, 40, 45, 3.6, 'coastal_cliff_01'), (62, 92, 8, 180 + 150, 2.2, 'coastal_cliff_02'), (-98, 52, 4, 48, 1.7, 'coastal_cliff_02')): L.add(H + n, x, y, z, a, s)
    os.makedirs(ROOT + '/Content/Tianming/Data', exist_ok=True); json.dump({'instances': L.d}, open(ROOT + '/Content/Tianming/Data/layout.json', 'w')); print({k: len(v) for k, v in L.d.items()})


if __name__ == '__main__':
    J = {'terrain': terrain, 'peaks': peaks, 'leaves': leaves, 'layout': layout}
    for n in sys.argv[1:] or J: J[n]()
